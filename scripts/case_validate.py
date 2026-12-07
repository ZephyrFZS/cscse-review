#!/usr/bin/env python3
"""Shared case validation for production and tests (D131–D133).

Stages (D132):
  data   — raw case fields (level, catalogue source, credits, mappings, window…)
  pre    — same as data + transcript codes + confirmation/evidence when 已完成
  post   — generated docx text (placeholders / banned / grade leak)

Catalogue whitelist below is **test-only (J3)**. Production must verify codes
against the latest MoE catalogue; pass use_test_catalogue_whitelist=False.
"""
from __future__ import annotations

import re
from typing import Iterable

# 测试用白名单（J3）：仅测用，非教育部完整目录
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
# 注意：不要用裸 xxxx——会误伤脱敏证号如 12xxxxxxxxxx
PLACEHOLDER_RE = re.compile(
    r"(TODO|TBD|FIXME|【待填】|【占位】|\{\{[^{}]+\}\}|占位符|＜待填＞|<待填>)",
    re.I,
)

DASH = {"—", "-", "－", ""}


def normalize_level(s: str) -> str:
    s = (s or "").strip()
    if s.startswith("本科") or s == "学士":
        return "本科"
    if s.startswith("硕士"):
        return "硕士"
    if s.startswith("博士"):
        return "博士"
    return s


def validate_case(
    case: dict,
    *,
    allowed_codes: Iterable[str] | None = None,
    use_test_catalogue_whitelist: bool = False,
) -> list[str]:
    """Return human-readable error list; empty means pass.

    allowed_codes: transcript/offer codes. If None, try case['allowed_codes'].
    If still empty, transcript-code checks are skipped (caller should supply them
    for final generation).
    """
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
        cell = str(m.get("domestic_0") or "").strip()
        if strength in {"弱", "无", "待核实"} and cell and cell not in DASH:
            errs.append(f"weak_mapping: strength={strength} 但 domestic_0={cell!r}（应写—）")
        cat = (m.get("category") or "").strip()
        if level == "本科" and cat == "通识" and strength in {"强", "中"} and cell not in DASH:
            errs.append(f"ge_forced: 通识课不应强行专业核心对应 → {cell!r}")

    delivery = str(case.get("delivery_status") or "").strip()
    cross = bool(req.get("cross_faculty") or case.get("cross_faculty"))
    if cross and not req.get("cross_faculty_confirmed"):
        if delivery == "已完成" or case.get("enforce_cross_faculty_confirm"):
            errs.append("cross_faculty: 跨门类未获用户确认，不得交付终稿/已完成")

    if delivery == "已完成":
        conf = case.get("confirmations") or {}
        for key in ("target", "package_risk"):
            node = conf.get(key) or {}
            if not node.get("confirmed"):
                errs.append(
                    f"confirmations: delivery_status=已完成 但 confirmations.{key}.confirmed 不为 true"
                )
        ev = case.get("evidence") or []
        types = {(e.get("type") or "").strip() for e in ev if isinstance(e, dict)}
        verified = [
            e
            for e in ev
            if isinstance(e, dict) and (e.get("status") or "").strip() == "verified"
        ]
        if not verified:
            errs.append("evidence: delivery_status=已完成 但无 status=verified 的 evidence")
        if case.get("require_critical_evidence", True):
            if not (types & {"certificate", "cert", "认证书"}):
                errs.append("evidence: 已完成状态缺少认证书类 evidence（type=certificate）")
            if not (types & {"transcript", "成绩单"}):
                errs.append("evidence: 已完成状态缺少成绩单类 evidence（type=transcript）")

    cs, cr = case.get("credit_sum"), case.get("credit_required")
    if cs is not None and cr is not None and cs != cr:
        if level == "硕士" or case.get("enforce_credits", True):
            errs.append(f"credits: credit_sum={cs} != credit_required={cr}")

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
    if codes:
        errs.extend(validate_transcript_codes(case, codes))
    elif case.get("require_allowed_codes"):
        errs.append("transcript_setup: 缺少 allowed_codes / --allowed（终稿须提供成绩单课号集合）")

    return errs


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
    """Post-generation checks on plain text extracted from docx (or draft body)."""
    errs: list[str] = []
    if not (text or "").strip():
        errs.append("postcheck: 生成文本为空")
        return errs
    if GRADE_LEAK_RE.search(text) or BANNED_RE.search(text):
        errs.append("postcheck: 生成文本含禁用/分级泄漏表述")
    if PLACEHOLDER_RE.search(text):
        errs.append("postcheck: 生成文本含占位符（TODO/待填/xxxx 等）")
    # 终稿不应残留内部五级标签字样（作为独立词）
    if re.search(r"[（(]?(强|中|弱|待核实)[）)]", text):
        # 允许「不强凑」等；仅拦括号包裹或表头式
        if re.search(r"[（(](强|中|弱|待核实)[）)]", text):
            errs.append("postcheck: 终稿疑似含内部对应等级标注")
    return errs


def extract_docx_text(path) -> str:
    from docx import Document  # lazy: only when post-checking

    doc = Document(str(path))
    parts: list[str] = []
    for p in doc.paragraphs:
        parts.append(p.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.append(cell.text)
    return "\n".join(parts)
