#!/usr/bin/env python3
"""Shared case validation (D131–D133) — V2.2 hardened gates.

purpose: data | draft | final
Catalogue whitelist is test-only (J3).
"""
from __future__ import annotations

import hashlib
import json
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
    r"(TODO|TBD|FIXME|【待填】|【占位】|\{\{[^{}]+\}\}|占位符|＜待填＞|<待填>|"
    r"请在\s*case\.yaml|在\s*case\.yaml\s*的|按\s*templates\.md\s*填写)",
    re.I,
)

DASH = {"—", "-", "－", ""}
VALID_DELIVERY = {"草稿", "待确认", "已完成", "部分完成"}
VALID_STRENGTH = {"强", "中", "弱", "无", "待核实"}
CERT_TYPES = {"certificate", "cert", "认证书"}
TRANSCRIPT_TYPES = {"transcript", "成绩单"}
FOREIGN_CONTENT_TYPES = {
    "handbook",
    "syllabus",
    "course_outline",
    "user_upload",
    "课描",
    "modulhandbuch",
    "unit_outline",
}
DOMESTIC_PLAN_TYPES = {"domestic_plan", "domestic_course", "培养方案", "培养计划"}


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
        if eid:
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


def mapping_effective_domestics(m: dict) -> list[tuple[str, str]]:
    return [(k, v) for k, v in _domestic_cells(m) if v and v not in DASH]


def compute_target_fingerprint(case: dict) -> str:
    req = case.get("request") or {}
    level = normalize_level(case.get("degree_level", ""))
    payload = {
        "level": level,
        "code": str(req.get("discipline_code") or "").strip(),
        "discipline": str(req.get("discipline") or "").strip(),
        "target": str(req.get("target_major") or "").strip(),
        "degree_type": str(req.get("degree_type") or "").strip(),
        "cross": bool(req.get("cross_faculty") or case.get("cross_faculty")),
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def compute_package_fingerprint(case: dict) -> str:
    domestic = []
    for d in case.get("domestic") or []:
        if not isinstance(d, dict):
            continue
        domestic.append(
            {
                "name": str(d.get("name") or "").strip(),
                "level": normalize_level(d.get("level", "")),
                "plan_code": str(d.get("plan_code") or "").strip(),
                "url": str(d.get("url") or "").strip(),
            }
        )
    maps = []
    for m in case.get("mappings") or []:
        if not isinstance(m, dict):
            continue
        maps.append(
            {
                "code": str(m.get("code") or "").strip(),
                "strength": str(m.get("strength") or "").strip(),
                "cells": sorted(_domestic_cells(m)),
            }
        )
    payload = {
        "domestic": domestic,
        "maps": maps,
        "transfer": str(case.get("transfer_credit_ratio") or case.get("transfer_credit_ratio_value") or ""),
        "short": case.get("short_program") or {},
    }
    # 关键风险标记变更会使确认点 B 失效；缺省不写入以免无故扰动既有指纹
    risk_flags = case.get("risk_flags") or case.get("risks")
    if risk_flags:
        payload["risk_flags"] = risk_flags
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def validate_case(
    case: dict,
    *,
    allowed_codes: Iterable[str] | None = None,
    use_test_catalogue_whitelist: bool = False,
    purpose: str = "data",
) -> list[str]:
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

    delivery = str(case.get("delivery_status") or "").strip()
    if delivery and delivery not in VALID_DELIVERY:
        errs.append(f"delivery_status: 非法值 {delivery!r}（允许：{'/'.join(sorted(VALID_DELIVERY))}）")

    blocked = (case.get("execution") or {}).get("blocked_by") or []
    if purpose == "final" and blocked:
        errs.append(f"blocked: execution.blocked_by 非空，不得正式生成：{blocked}")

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
        # 通用：学硕不应挂 085x 专硕类别码；专硕挂纯学硕一级学科码（081x 且非 085）时告警
        if level == "硕士" and dtype == "学硕" and re.match(r"085\d", plan_code):
            errs.append("degree_type_mix: 学硕诉求却使用专硕方案代码(085x)")
        if level == "硕士" and dtype == "专硕" and re.match(r"08[1-3]\d$", plan_code):
            errs.append("degree_type_mix: 专硕诉求却使用学硕一级学科方案码")

    for m in case.get("mappings") or []:
        if not isinstance(m, dict):
            continue
        strength = (m.get("strength") or "").strip()
        cells = mapping_effective_domestics(m)
        if cells and strength and strength not in VALID_STRENGTH:
            errs.append(f"strength: 非法等级 {strength!r}（课号={m.get('code')!r}）")
        if cells and not strength:
            errs.append(f"strength: 已填国内对应但缺少 strength（课号={m.get('code')!r}）")
        for key, cell in _domestic_cells(m):
            if strength in {"弱", "无", "待核实"} and cell and cell not in DASH:
                errs.append(f"weak_mapping: strength={strength} 但 {key}={cell!r}（应写—）")
        if strength in {"强", "中"} and not cells and purpose in {"final", "data"}:
            # 强/中却无有效国内列：正式口径下不应计 M；final 时直接失败
            if purpose == "final":
                errs.append(
                    f"mapping_empty: strength={strength} 但国内对应均为—（课号={m.get('code')!r}）"
                )
        cat = (m.get("category") or "").strip()
        cell0 = str(m.get("domestic_0") or "").strip()
        if level == "本科" and cat == "通识" and strength in {"强", "中"} and cell0 not in DASH:
            if not m.get("ge_exception_noted"):
                errs.append(f"ge_forced: 通识课不应强行专业核心对应 → {cell0!r}")

    cross = bool(req.get("cross_faculty") or case.get("cross_faculty"))
    if cross and not req.get("cross_faculty_confirmed"):
        if purpose == "final" or delivery == "已完成" or case.get("enforce_cross_faculty_confirm"):
            errs.append("cross_faculty: 跨门类未获用户确认，不得交付终稿/已完成")

    conf = case.get("confirmations") or {}
    # V22-05：程序重算指纹，不信任仅自报当前指纹
    live_target_fp = compute_target_fingerprint(case)
    live_pkg_fp = compute_package_fingerprint(case)
    target_node = conf.get("target") or {}
    pkg_node = conf.get("package_risk") or {}
    if target_node.get("confirmed"):
        bound = str(target_node.get("fingerprint") or "").strip()
        if not bound:
            if purpose == "final" or delivery == "已完成":
                errs.append("confirmations: target 已确认但缺少绑定 fingerprint（须重做确认点 A）")
        elif bound != live_target_fp:
            errs.append("confirmations: target 确认指纹与当前目标不一致（目标已变更，须重做确认点 A）")
    if pkg_node.get("confirmed"):
        bound = str(pkg_node.get("fingerprint") or "").strip()
        if not bound:
            if purpose == "final" or delivery == "已完成":
                errs.append("confirmations: package_risk 已确认但缺少绑定 fingerprint（须重做确认点 B）")
        elif bound != live_pkg_fp:
            errs.append("confirmations: package_risk 确认指纹与当前材料方案不一致（须重做确认点 B）")

    need_gate = purpose == "final" or delivery == "已完成"
    task = str(case.get("task_type") or "full").strip().lower()
    # 单项标签不得豁免完整 Word 正式闸门（V22-01）；仅 purpose=draft 可放宽
    full_final = purpose == "final" or (
        delivery == "已完成" and purpose != "draft"
    )
    if need_gate and full_final:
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
            return any(
                (e.get("type") or "").strip() in types and (e.get("status") or "").strip() == "verified"
                for e in ev_list
            )

        # 不允许自报 require_critical_evidence:false 跳过（V22-01）
        if not _has_verified(CERT_TYPES):
            errs.append("evidence: 缺少 status=verified 的认证书类证据（certificate）")
        if not _has_verified(TRANSCRIPT_TYPES) and not _has_verified(
            {"research_proof", "论文", "研究证明"}
        ):
            errs.append("evidence: 缺少 status=verified 的成绩单类证据（transcript）")

        # 关键 facts 若存在则须有证据；正式生成建议至少有目录相关 fact 或 catalogue_evidence_id
        cat_eid = str(case.get("catalogue_evidence_id") or "").strip()
        if cat_eid and cat_eid not in by_id:
            errs.append(f"evidence_ref: catalogue_evidence_id 不存在 id={cat_eid}")
        elif purpose == "final" and not cat_eid:
            # 允许 facts 中带 catalogue
            has_cat_fact = False
            for fact in case.get("facts") or []:
                if not isinstance(fact, dict):
                    continue
                text = str(fact.get("text") or "")
                eids = [str(x).strip() for x in (fact.get("evidence_ids") or []) if str(x).strip()]
                if not eids:
                    errs.append("evidence_ref: fact 缺少 evidence_ids")
                for eid in eids:
                    if eid not in by_id:
                        errs.append(f"evidence_ref: fact 引用不存在的 evidence id={eid}")
                if "目录" in text or "discipline" in text.lower() or code and code in text:
                    has_cat_fact = bool(eids)
            if not has_cat_fact and case.get("facts"):
                pass  # facts 存在但无目录 fact 时不额外强制
            # 无 catalogue_evidence_id 且无任何 verified handbook/domestic 以外的目录核验标记
            if not case.get("catalogue_checked"):
                # soft structure: require catalogue_source already; Agent semantic check separate
                pass

        for fact in case.get("facts") or []:
            if not isinstance(fact, dict):
                continue
            eids = [str(x).strip() for x in (fact.get("evidence_ids") or []) if str(x).strip()]
            if not eids:
                errs.append("evidence_ref: 关键 fact 缺少 evidence_ids")
            for eid in eids:
                if eid not in by_id:
                    errs.append(f"evidence_ref: fact 引用不存在的 evidence id={eid}")
                elif (by_id[eid].get("status") or "").strip() != "verified":
                    errs.append(f"evidence_ref: fact 引用的 evidence 未 verified id={eid}")

        for m in case.get("mappings") or []:
            if not isinstance(m, dict):
                continue
            strength = (m.get("strength") or "").strip()
            eids = [str(x).strip() for x in (m.get("evidence_ids") or []) if str(x).strip()]
            for eid in eids:
                if eid not in by_id:
                    errs.append(f"evidence_ref: mapping 引用不存在的 evidence id={eid}")
            if strength not in {"强", "中"}:
                continue
            # evidence_note  alone 不足（V22-02）
            if not eids:
                errs.append(
                    f"evidence_ref: 强/中对应缺少 evidence_ids（课号={m.get('code')!r}；evidence_note 不足）"
                )
                continue
            if not any((by_id.get(eid) or {}).get("status") == "verified" for eid in eids):
                errs.append(
                    f"evidence_ref: 强/中对应的 evidence 均未 verified（课号={m.get('code')!r}）"
                )
            types = {(by_id.get(eid) or {}).get("type") or "" for eid in eids}
            types = {t.strip() for t in types}
            if not (types & FOREIGN_CONTENT_TYPES):
                errs.append(
                    f"evidence_ref: 强/中缺少国外课描类证据（handbook/syllabus 等；成绩单不足）课号={m.get('code')!r}"
                )
            # 每所有效国内列需要培养方案类证据
            dom_map = m.get("domestic_evidence_ids") or {}
            for key, cell in mapping_effective_domestics(m):
                idx = key.replace("domestic_", "").replace("domestic[", "").replace("]", "")
                specific = []
                if isinstance(dom_map, dict):
                    specific = [
                        str(x).strip()
                        for x in (dom_map.get(idx) or dom_map.get(int(idx) if idx.isdigit() else idx) or [])
                        if str(x).strip()
                    ]
                covered = False
                for eid in specific or eids:
                    ev = by_id.get(eid) or {}
                    if (ev.get("status") or "").strip() != "verified":
                        continue
                    t = (ev.get("type") or "").strip()
                    covers = ev.get("covers") or []
                    if t in DOMESTIC_PLAN_TYPES and (
                        not specific
                        or eid in specific
                        or key in covers
                        or f"domestic_{idx}" in covers
                    ):
                        covered = True
                        break
                if not covered:
                    errs.append(
                        f"evidence_ref: 强/中对应 {key} 缺少 verified 培养方案类证据（课号={m.get('code')!r}）"
                    )

    # 学分
    cs, cr = case.get("credit_sum"), case.get("credit_required")
    if cs is not None and cr is not None and float(cs) != float(cr):
        if level == "硕士" or case.get("enforce_credits", True):
            errs.append(f"credits: credit_sum={cs} != credit_required={cr}")
    stats = compute_credit_stats(case)
    if stats.get("error"):
        errs.append(f"credits: {stats['error']}")
    if stats.get("sum") is not None and cs is not None and abs(float(cs) - float(stats["sum"])) > 1e-6:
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
        errs.append(f"nm: m_mapped={case['m_mapped']} 与统计 M={m}（有效强/中且国内非—、按课号去重）不一致")

    # 短学制字段（确定性部分）
    sp = case.get("short_program")
    if isinstance(sp, dict) and sp:
        kind = str(sp.get("kind") or "").strip()
        if kind and kind not in {"official_short", "early_completion", "unknown"}:
            errs.append(f"short_program: kind 非法 {kind!r}")
        if purpose == "final" and kind in {"official_short", "early_completion"} and not (
            sp.get("note") or ""
        ).strip():
            errs.append("short_program: 正式生成须注明 short_program.note 依据")

    if level == "博士":
        modules = case.get("modules") or []
        maps = case.get("mappings") or []
        if len(maps) <= 2 and not modules:
            errs.append("phd_shell: 授课很少且无培养环节对照")

    for label in ("personal_statement", "review_reason"):
        text = case.get(label) or ""
        if purpose == "final" and label == "personal_statement" and not str(text).strip():
            errs.append("content: personal_statement 为空，不得正式生成")
        if GRADE_RE.search(text):
            errs.append(f"grades: {label} 含成绩表述")
        if BANNED_RE.search(text):
            errs.append(f"banned_words: {label} 含 templates 禁用表述")

    codes = set(allowed_codes) if allowed_codes is not None else set(case.get("allowed_codes") or [])
    has_course_codes = any((m.get("code") or "").strip() for m in (case.get("mappings") or []))
    if codes:
        errs.extend(validate_transcript_codes(case, codes))
    elif purpose == "final" and has_course_codes:
        # no_course_codes 仅当映射确实无课号；有课号时禁止自报豁免（V22-01）
        errs.append(
            "transcript_setup: 正式生成缺少 allowed_codes/--allowed（课号须来自成绩单/录取原文）"
        )
    elif case.get("require_allowed_codes"):
        errs.append("transcript_setup: 缺少 allowed_codes / --allowed（终稿须提供成绩单课号集合）")

    # V22-07：生成前只检查「前置」类清单项
    if need_gate and full_final:
        for item in case.get("delivery_manifest") or []:
            if not isinstance(item, dict):
                continue
            phase = str(item.get("phase") or "post").strip()
            if phase == "pre" and item.get("required") and not item.get("present"):
                errs.append(
                    f"delivery: 缺少生成前置材料 {item.get('name') or item.get('path') or item}"
                )

    return errs


def compute_credit_stats(case: dict) -> dict:
    rows = case.get("courses")
    if not isinstance(rows, list) or not rows:
        return {}
    # 重修：同一 code 或 repeat_of 组只计一次（顺序无关）
    groups: dict[str, list[dict]] = {}
    for r in rows:
        if not isinstance(r, dict) or r.get("skip_credit"):
            continue
        code = str(r.get("code") or "").strip()
        rep = str(r.get("repeat_of") or "").strip()
        gid = rep or code or f"row_{id(r)}"
        # 若 A repeat_of B 且 B 也出现，归到 B
        if rep:
            gid = rep
        groups.setdefault(gid, []).append(r)

    total = 0.0
    transfer = 0.0
    counted = 0
    for gid, items in groups.items():
        # 取第一条可解析学分；非法则报错
        val = None
        is_transfer = False
        for r in items:
            raw = r.get("credits", r.get("uoc"))
            if raw is None or raw == "":
                continue
            try:
                val = float(raw)
            except (TypeError, ValueError):
                return {"error": f"无法解析学分数值 {raw!r}（code={r.get('code')!r}）"}
            is_transfer = bool(r.get("transfer") or r.get("is_transfer"))
            break
        if val is None:
            return {"error": f"课程组 {gid!r} 缺少可解析学分"}
        total += val
        counted += 1
        if is_transfer:
            transfer += val
    if counted == 0:
        return {}
    ratio = (transfer / total) if total else None
    return {"sum": total, "transfer_sum": transfer, "transfer_ratio": ratio}


def compute_nm(case: dict) -> tuple[int, int]:
    """N=原始课程清单优先；M=有效强/中（国内至少一列非—）按课号去重。"""
    courses = case.get("courses")
    codes_n: set[str] = set()
    anon_n = 0
    if isinstance(courses, list) and courses:
        for i, r in enumerate(courses):
            if not isinstance(r, dict):
                continue
            code = str(r.get("code") or "").strip()
            if code:
                codes_n.add(code)
            else:
                anon_n += 1
        n = len(codes_n) + anon_n
    else:
        maps = case.get("mappings") or []
        for i, m in enumerate(maps):
            if not isinstance(m, dict):
                continue
            code = str(m.get("code") or "").strip()
            if code:
                codes_n.add(code)
            else:
                anon_n += 1
        n = len(codes_n) + anon_n

    codes_m: set[str] = set()
    anon_m = 0
    for i, m in enumerate(case.get("mappings") or []):
        if not isinstance(m, dict):
            continue
        strength = (m.get("strength") or "").strip()
        if strength not in {"强", "中"}:
            continue
        if not mapping_effective_domestics(m):
            continue
        code = str(m.get("code") or "").strip()
        if code:
            codes_m.add(code)
        else:
            anon_m += 1
    return n, len(codes_m) + anon_m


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
        errs.append("postcheck: 生成文本含占位符或 case.yaml 填写提示")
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


def validate_delivery_files(case: dict, *, base_dir=None) -> list[str]:
    """V22-07 post-generation: check required paths exist when phase=post."""
    from pathlib import Path

    errs: list[str] = []
    base = Path(base_dir) if base_dir else Path(".")
    for item in case.get("delivery_manifest") or []:
        if not isinstance(item, dict):
            continue
        phase = str(item.get("phase") or "post").strip()
        if phase != "post" or not item.get("required"):
            continue
        path = item.get("path") or item.get("name")
        if not path:
            errs.append("delivery: required post item missing path")
            continue
        p = Path(path)
        if not p.is_absolute():
            p = base / p
        claimed = bool(item.get("present"))
        exists = p.exists()
        if claimed and not exists:
            errs.append(f"delivery: present=true 但文件不存在 {p}")
        if item.get("required") and not exists:
            errs.append(f"delivery: 必需文件不存在 {p}")
        if exists and str(p).endswith(".docx"):
            try:
                extract_docx_text(p)
            except Exception as e:  # noqa: BLE001
                errs.append(f"delivery: 文件不可读 {p}: {e}")
    return errs
