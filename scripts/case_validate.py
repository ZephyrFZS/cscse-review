#!/usr/bin/env python3
"""Shared case validation for production and tests (D131–D133).

purpose:
  data  — 过程数据检查（默认；不强制确认点）
  final — 完整流程正式生成闸门（确认 A/B、关键证据、课号集合等）
  draft — 允许缺确认；仍拦禁用词/弱映射硬凑等硬伤

Catalogue whitelist is **test-only (J3)**. Never treat it as MoE full catalogue.
"""
from __future__ import annotations

import re
from typing import Iterable

KNOWN_GRAD_CODES = {
    "0812": "计算机科学与技术",
    "0835": "软件工程",
    "0839": "网络空间安全",
    "0854": "电子信息",
    "0202": "应用经济学",
    "0251": "金融",
    "1201": "管理科学与工程",
    "0714": "统计学",
    "0401": "教育学",
}
MASTER_ONLY_STAR = {"0251", "0252", "0253", "0151", "0454", "1054"}
KNOWN_UG_CODES = {
    "080901": "计算机科学与技术",
    "080902": "软件工程",
    "020301K": "金融学",
}

GRADE_RE = re.compile(
    r"(平均成绩|High Distinction|\bHD\b|\bDN\b|\bCR\b|\bPS\b|\d{2,3}\s*分)"
)
BANNED_RE = re.compile(
    r"(高度一致|完全等同|大部分课程均能对应|整体相符|认定成功|保证通过|"
    r"确保能报名|解决报考资格|证书将显示代码|强对应|中对应|弱对应|"
    r"QS\s*排名|QS\s*前|名校背书)"
)
GRADE_LEAK_RE = re.compile(
    r"(强对应|中对应|弱对应|高度一致|完全等同|保证通过|QS\s*前|证书将显示代码)"
)
PLACEHOLDER_RE = re.compile(
    r"(TODO|TBD|FIXME|【待填】|【占位】|\{\{[^{}]+\}\}|占位符|＜待填＞|<待填>)",
    re.I,
)

DASH = {"—", "-", "－", ""}
CERT_TYPES = {"certificate", "cert", "认证书"}
TRANSCRIPT_TYPES = {"transcript", "成绩单"}


def normalize_level(s: str) -> str:
    s = (s or "").strip()
    if s.startswith("本科") or s == "学士":
        return "本科"
    if s.startswith("硕士"):
        return "硕士"
    if s.startswith("博士"):
        return "博士"
    return s


def _evidence_index(case: dict) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for e in case.get("evidence") or []:
        if not isinstance(e, dict):
            continue
        eid = str(e.get("id") or "").strip()
        if not eid:
            continue
        out[eid] = e
    return out


def _domestic_cells(m: dict) -> list[tuple[str, str]]:
    cells = []
    for k, v in m.items():
        if re.fullmatch(r"domestic_\d+", str(k)):
            cells.append((str(k), str(v if v is not None else "").strip()))
    if "domestic" in m and isinstance(m["domestic"], list):
        for i, v in enumerate(m["domestic"]):
            cells.append((f"domestic[{i}]", str(v if v is not None else "").strip()))
    return cells


def validate_case(
    case: dict,
    *,
    allowed_codes: Iterable[str] | None = None,
    use_test_catalogue_whitelist: bool = False,
    purpose: str = "data",
) -> list[str]:
    """Return human-readable error list; empty means pass for this purpose."""
    purpose = (purpose or "data").strip().lower()
    if purpose not in {"data", "final", "draft"}:
        purpose = "data"

    errs: list[str] = []
    level = normalize_level(case.get("degree_level", ""))
    if level not in {"本科", "硕士", "博士"}:
        errs.append("degree_level: missing or invalid")

    if not (case.get("catalogue_source") or "").strip():
        errs.append("catalogue_source: empty (第2步禁止无来源写代码)")

    if case.get("cert_within_12_months") is False:
        errs.append("window_12m: 超过12个月，应先走开通通道，不进入常规生成")

    req = case.get("request") or {}
    code = str(req.get("discipline_code") or "").strip()
    name = str(req.get("discipline") or "").strip()
    if code and use_test_catalogue_whitelist:
        known = KNOWN_UG_CODES if level == "本科" else KNOWN_GRAD_CODES
        if code not in known:
            errs.append(f"catalogue_code: {code} 不在测试白名单/疑似臆造，须对照教育部目录")
        else:
            official = known[code]
            if name and official not in name and name not in official:
                errs.append(
                    f"catalogue_name: 代码 {code} 官方名为「{official}」，当前写「{name}」不一致"
                )

    if level == "博士" and code in MASTER_ONLY_STAR:
        errs.append(f"phd_star_category: {code} 为仅可授硕士的专业学位类别(*)，不可作博士目标")

    for d in case.get("domestic") or []:
        dlev = normalize_level(d.get("level", ""))
        if dlev and dlev != level:
            errs.append(f"level_mismatch: degree_level={level} 但国内方案 level={dlev}")
        plan_code = str(d.get("plan_code") or "").strip()
        dtype = str(req.get("degree_type") or "")
        if level == "硕士" and dtype == "学硕" and plan_code.startswith("085"):
            errs.append("degree_type_mix: 学硕诉求却使用专硕方案代码(085x)")
        if (
            level == "硕士"
            and dtype == "专硕"
            and plan_code
            and plan_code.startswith("081")
            and not plan_code.startswith("085")
            and plan_code == "0812"
        ):
            errs.append("degree_type_mix: 专硕诉求却使用学硕一级学科方案")

    for m in case.get("mappings") or []:
        strength = (m.get("strength") or "").strip()
        for key, cell in _domestic_cells(m):
            if strength in {"弱", "无", "待核实"} and cell and cell not in DASH:
                errs.append(
                    f"weak_mapping: strength={strength} 但 {key}={cell!r}（应写—）"
                )
        cat = (m.get("category") or "").strip()
        cell0 = str(m.get("domestic_0") or "").strip()
        if level == "本科" and cat == "通识" and strength in {"强", "中"} and cell0 not in DASH:
            errs.append(f"ge_forced: 通识课不应强行专业核心对应 → {cell0!r}")

    delivery = str(case.get("delivery_status") or "").strip()
    cross = bool(req.get("cross_faculty") or case.get("cross_faculty"))
    if cross and not req.get("cross_faculty_confirmed"):
        if purpose == "final" or delivery == "已完成" or case.get("enforce_cross_faculty_confirm"):
            errs.append("cross_faculty: 跨门类未获用户确认，不得交付终稿/已完成")

    # 确认失效指纹（R06 轻量）：目标变更后旧确认不可用
    conf = case.get("confirmations") or {}
    target_fp = str((conf.get("target") or {}).get("fingerprint") or "").strip()
    req_fp = str(case.get("target_fingerprint") or "").strip()
    if not req_fp:
        req_fp = "|".join(
            [
                level,
                str(req.get("discipline_code") or ""),
                str(req.get("target_major") or req.get("discipline") or ""),
            ]
        )
    if (conf.get("target") or {}).get("confirmed") and target_fp and target_fp != req_fp:
        errs.append("confirmations: target 确认指纹与当前目标不一致（目标已变更，须重做确认点 A）")
    pkg = conf.get("package_risk") or {}
    pkg_fp = str(pkg.get("fingerprint") or "").strip()
    map_fp = str(case.get("package_fingerprint") or "").strip()
    if pkg.get("confirmed") and pkg_fp and map_fp and pkg_fp != map_fp:
        errs.append("confirmations: package_risk 确认指纹与当前材料方案不一致（须重做确认点 B）")

    need_gate = purpose == "final" or delivery == "已完成"
    task = str(case.get("task_type") or "full").strip().lower()
    is_partial_task = task in {"partial", "单项", "single", "draft_only"}
    if need_gate:
        if not is_partial_task:
            for key in ("target", "package_risk"):
                node = conf.get(key) or {}
                if not node.get("confirmed"):
                    errs.append(
                        f"confirmations: 正式生成/已完成要求 confirmations.{key}.confirmed=true"
                    )

        ev_list = [e for e in (case.get("evidence") or []) if isinstance(e, dict)]
        by_id = _evidence_index(case)
        ids = [str(e.get("id") or "").strip() for e in ev_list]
        if any(not i for i in ids):
            errs.append("evidence: 存在缺少 id 的 evidence 条目")
        dup = {i for i in ids if i and ids.count(i) > 1}
        if dup:
            errs.append(f"evidence: 重复 id {sorted(dup)}")

        def _has_verified(types: set[str]) -> bool:
            for e in ev_list:
                t = (e.get("type") or "").strip()
                st = (e.get("status") or "").strip()
                if t in types and st == "verified":
                    return True
            return False

        if case.get("require_critical_evidence", True) and not is_partial_task:
            if not _has_verified(CERT_TYPES):
                errs.append("evidence: 缺少 status=verified 的认证书类证据（certificate）")
            if not _has_verified(TRANSCRIPT_TYPES):
                if not _has_verified({"research_proof", "论文", "研究证明"}):
                    errs.append("evidence: 缺少 status=verified 的成绩单类证据（transcript）")

        for fact in case.get("facts") or []:
            if not isinstance(fact, dict):
                continue
            for eid in fact.get("evidence_ids") or []:
                eid = str(eid).strip()
                if eid not in by_id:
                    errs.append(f"evidence_ref: fact 引用不存在的 evidence id={eid}")

        for m in case.get("mappings") or []:
            strength = (m.get("strength") or "").strip()
            eids = [str(x).strip() for x in (m.get("evidence_ids") or []) if str(x).strip()]
            for eid in eids:
                if eid not in by_id:
                    errs.append(f"evidence_ref: mapping 引用不存在的 evidence id={eid}")
            if strength in {"强", "中"} and purpose == "final" and not is_partial_task:
                if not eids and not (m.get("evidence_note") or "").strip():
                    errs.append(
                        f"evidence_ref: 强/中对应缺少 evidence_ids 或 evidence_note（课号={m.get('code')!r}）"
                    )
                elif eids and not any(
                    (by_id.get(eid) or {}).get("status") == "verified" for eid in eids
                ):
                    errs.append(
                        f"evidence_ref: 强/中对应的 evidence 均未 verified（课号={m.get('code')!r}）"
                    )
    # 学分：预填一致性 + 可选从 courses[] 重算（R04）
    cs, cr = case.get("credit_sum"), case.get("credit_required")
    if cs is not None and cr is not None and cs != cr:
        if level == "硕士" or case.get("enforce_credits", True):
            errs.append(f"credits: credit_sum={cs} != credit_required={cr}")
    stats = compute_credit_stats(case)
    if stats.get("sum") is not None and cs is not None and int(cs) != int(stats["sum"]):
        errs.append(
            f"credits: credit_sum={cs} 与 courses 明细合计={stats['sum']} 不一致（勿重复计打包/重修）"
        )
    if case.get("transfer_credit_ratio_value") is not None and stats.get("transfer_ratio") is not None:
        reported = float(case["transfer_credit_ratio_value"])
        if abs(reported - float(stats["transfer_ratio"])) > 0.02:
            errs.append(
                f"credits: transfer_credit_ratio_value={reported} 与计算值={stats['transfer_ratio']:.4f} 不一致"
            )
    n, m = compute_nm(case)
    if case.get("n_courses") is not None and int(case["n_courses"]) != n:
        errs.append(f"nm: n_courses={case['n_courses']} 与统计 N={n} 不一致")
    if case.get("m_mapped") is not None and int(case["m_mapped"]) != m:
        errs.append(f"nm: m_mapped={case['m_mapped']} 与统计 M={m}（仅强+中、按课号去重）不一致")

    if level == "博士":
        modules = case.get("modules") or []
        maps = case.get("mappings") or []
        if len(maps) <= 2 and not modules:
            errs.append("phd_shell: 授课很少且无培养环节对照")

    for label in ("personal_statement", "review_reason"):
        text = case.get(label) or ""
        if GRADE_RE.search(text):
            errs.append(f"grades: {label} 含成绩表述")
        if BANNED_RE.search(text):
            errs.append(f"banned_words: {label} 含 templates 禁用表述")

    codes = set(allowed_codes) if allowed_codes is not None else set(case.get("allowed_codes") or [])
    has_course_codes = any((m.get("code") or "").strip() for m in (case.get("mappings") or []))
    if codes:
        errs.extend(validate_transcript_codes(case, codes))
    elif purpose == "final" and has_course_codes:
        # 正式生成且有课号映射时必须提供来源课号集合（可为空清单仅当显式 no_course_codes）
        if not case.get("no_course_codes"):
            errs.append(
                "transcript_setup: 正式生成缺少 allowed_codes/--allowed（课号须来自成绩单/录取原文）"
            )
    elif case.get("require_allowed_codes"):
        errs.append("transcript_setup: 缺少 allowed_codes / --allowed（终稿须提供成绩单课号集合）")

    # R07 轻量：完整流程可声明交付清单；required 且未 present 则不可标完成
    if need_gate and not is_partial_task:
        for item in case.get("delivery_manifest") or []:
            if not isinstance(item, dict):
                continue
            if item.get("required") and not item.get("present"):
                errs.append(
                    f"delivery: 缺少必需交付物 {item.get('name') or item.get('path') or item}"
                )

    return errs


def compute_credit_stats(case: dict) -> dict:
    """From structured courses[]: sum, transfer_sum, transfer_ratio.

    courses item: {code, credits|uoc, transfer?: bool, repeat_of?: code}
    Skips rows marked skip_credit / duplicate of repeat_of already counted.
    """
    rows = case.get("courses")
    if not isinstance(rows, list) or not rows:
        return {}
    seen_repeat: set[str] = set()
    total = 0.0
    transfer = 0.0
    counted = 0
    for r in rows:
        if not isinstance(r, dict) or r.get("skip_credit"):
            continue
        code = str(r.get("code") or "").strip()
        rep = str(r.get("repeat_of") or "").strip()
        if rep:
            if rep in seen_repeat or code in seen_repeat:
                continue
            seen_repeat.add(rep)
            seen_repeat.add(code)
        try:
            c = float(r.get("credits", r.get("uoc")))
        except (TypeError, ValueError):
            continue
        total += c
        counted += 1
        if r.get("transfer") or r.get("is_transfer"):
            transfer += c
    if counted == 0:
        return {}
    ratio = (transfer / total) if total else None
    return {"sum": int(total) if total == int(total) else total, "transfer_sum": transfer, "transfer_ratio": ratio}


def compute_nm(case: dict) -> tuple[int, int]:
    """N=unique course codes in mappings; M=unique codes with strength 强/中（待核实不计）."""
    maps = case.get("mappings") or []
    codes_n: set[str] = set()
    codes_m: set[str] = set()
    anon_n = anon_m = 0
    for i, m in enumerate(maps):
        if not isinstance(m, dict):
            continue
        code = str(m.get("code") or "").strip()
        key = code or f"__anon_{i}"
        if code:
            codes_n.add(code)
        else:
            anon_n += 1
        if (m.get("strength") or "").strip() in {"强", "中"}:
            if code:
                codes_m.add(code)
            else:
                anon_m += 1
    return len(codes_n) + anon_n, len(codes_m) + anon_m


def validate_transcript_codes(case: dict, allowed: Iterable[str]) -> list[str]:
    allowed_set = {str(x).strip() for x in allowed if str(x).strip()}
    errors: list[str] = []
    for m in case.get("mappings") or []:
        code = (m.get("code") or "").strip()
        mode = m.get("mode") or ""
        if not code:
            continue
        if code in allowed_set:
            continue
        if "对照" in mode or "打包" in mode:
            errors.append(
                f"transcript_code: WARN-as-error: {code} not in transcript/offer; mode={mode!r}. "
                f"Use the bundled catalogue code from the transcript/offer as code; "
                f"put specific course对照 only in desc."
            )
        else:
            errors.append(f"transcript_code: MISSING: {code} not found in allowed source codes")
    return errors


def validate_generated_text(text: str) -> list[str]:
    errs: list[str] = []
    if not (text or "").strip():
        errs.append("postcheck: 生成文本为空")
        return errs
    if GRADE_LEAK_RE.search(text) or BANNED_RE.search(text):
        errs.append("postcheck: 生成文本含禁用/分级泄漏表述")
    if PLACEHOLDER_RE.search(text):
        errs.append("postcheck: 生成文本含占位符（TODO/待填 等）")
    if re.search(r"[（(](强|中|弱|待核实)[）)]", text):
        errs.append("postcheck: 终稿疑似含内部对应等级标注")
    return errs


def extract_docx_text(path) -> str:
    from docx import Document

    doc = Document(str(path))
    parts: list[str] = []
    for p in doc.paragraphs:
        parts.append(p.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.append(cell.text)
    return "\n".join(parts)
