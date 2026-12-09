#!/usr/bin/env python3
"""Build CSCSE review supporting Word doc from case.yaml + courses.json.

Requires: pip install python-docx pyyaml

Usage:
  python build_review_docx.py case.yaml -o 复核材料/01_提交材料/个人陈述申请及相关证明材料.docx
  python build_review_docx.py case.yaml -o out.docx --allowed CODE1,CODE2   # 生成前严格闸门
  python build_review_docx.py case.yaml -o draft.docx --allow-draft         # 校验失败仍出草稿

Notes:
  - case.yaml MUST include degree_level: 本科/学士 | 硕士 | 博士
  - Default: --strict 生成前跑 case_validate；失败不写终稿（可用 --allow-draft 写草稿标注）
  - Prose must already follow templates.md (banned words, N/M口径, 申请句).
  - Do NOT put 强/中/弱/待核实 labels into domestic mapping cells.
"""
from __future__ import annotations

import argparse
import re
import json
import sys
from pathlib import Path

import yaml
from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION_START
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from case_validate import (
    CATALOGUE_TYPES,
    CERT_TYPES,
    DOMESTIC_PLAN_TYPES,
    FOREIGN_CONTENT_TYPES,
    TRANSCRIPT_TYPES,
    extract_docx_text,
    course_key,
    compute_credit_stats,
    course_evidence_gaps,
    is_thesis_record,
    personal_statement_test_issues,
    statement_structure_issues,
    goal_output_issues,
    verified_domestic_course_entry,
    supported_columns,
    display_courses,
    normalize_level,
    validate_case,
    validate_generated_text,
    validate_award_claims,
)


def add_source_link(paragraph, url: str, label: str = "查看官方原文"):
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True))
    run = paragraph.add_run(label)
    set_font(run, 9)
    run.font.color.rgb = RGBColor.from_string("0563C1")
    run.underline = True
    link.append(run._r)
    paragraph._p.append(link)


_STATEMENT_LABELS = (
    "一、项目学科归属",
    "二、学习经历与主要内容",
    "三、与国内培养方案的对照",
)
_STATEMENT_POINT = re.compile(
    r"^(?:([一二三])[、．.]|([1-3])[.．、])\s*[^。．.：:]{1,32}[。．.：:]\s*(.*)$"
)
_STATEMENT_SIGNOFF = re.compile(
    r"^(?:此致|敬礼)[！!。]?$|"
    r"^(?:申请人\s*(?:[（(]签名[)）]|签名)?|签名|日期)\s*[:：]?\s*"
    r"(?:[＿_\s]*|\d{4}(?:年|[-/])\d{1,2}(?:月|[-/])\d{1,2}日?)$|"
    r"^(?:[【\[]日期[】\]]|\d{4}(?:年|[-/])\d{1,2}(?:月|[-/])\d{1,2}日?)$"
)


def statement_lines(statement: str, credit_unit: str | None = None):
    """Canonicalize letter presentation; do not infer application facts."""
    lines = [line.strip() for line in statement.splitlines() if line.strip()]
    while lines and _STATEMENT_SIGNOFF.fullmatch(lines[-1]):
        lines.pop()
    result = [("fixed", "尊敬的教育部留学服务中心老师："), ("fixed", "您好！")]
    if lines and (lines[0].startswith("尊敬") or lines[0].startswith("您好")):
        lines[0] = re.sub(r"^尊敬的?[^：:]*[：:，,]\s*", "", lines[0])
        lines[0] = re.sub(r"^您好[！!。！：:，,]?\s*", "", lines[0])
        if not lines[0]:
            lines.pop(0)
    first = True
    for line in lines:
        if credit_unit == "SCQF":
            line = re.sub(r"(?<=\d)\s*(?:个)?英国学分", " SCQF 学分", line)
        line = re.sub(r"(?<=[。；！])\s*(?=恳请)", "\n", line)
        for part in line.splitlines():
            if part in _STATEMENT_LABELS:
                result.append(("point", part))
                first = False
                continue
            match = _STATEMENT_POINT.fullmatch(part)
            if match:
                i = "一二三".index(match[1]) if match[1] else int(match[2]) - 1
                result.append(("point", _STATEMENT_LABELS[i]))
                if match[3]:
                    result.append(("body", match[3]))
            elif first:
                part = re.sub(r"^您好[！!。：:，,]?\s*", "", part)
                if part:
                    result.append(("body", part))
            else:
                result.append(("body", part))
            first = False
    return result + [("fixed", "此致"), ("fixed", "敬礼！")]


def clean_cell(v) -> str:
    s = str(v if v is not None else "—")
    # never print internal grades
    for bad in ("（强）", "(强)", "（中）", "(中)", "（弱）", "(弱)", "强：", "中：", "弱："):
        s = s.replace(bad, "")
    return s.strip() or "—"


_INTERNAL_EVIDENCE_KINDS = {
    "internal", "school_selection", "ranking", "school_ranking",
    "shortlist", "dual_first_class", "search_log", "excluded_option",
}
_WORD_SUBSTANTIVE_TYPES = (
    CATALOGUE_TYPES | CERT_TYPES | DOMESTIC_PLAN_TYPES | FOREIGN_CONTENT_TYPES | TRANSCRIPT_TYPES |
    {"programme", "program", "review_policy", "research_proof", "研究证明", "thesis", "论文",
     "degree_certificate", "award_record", "transfer_detail", "transcript_detail"}
)


def _refs(value) -> set[str]:
    if not isinstance(value, (list, tuple)):
        return set()
    return {str(item).strip() for item in value if item and str(item).strip()}


def _word_source_evidence(case: dict, mappings: list, modules: list) -> list[dict]:
    """Export only verified, substantively referenced evidence; retain screening evidence in case data."""
    direct = set()
    for key in ("catalogue_evidence_id",):
        if case.get(key):
            direct.add(str(case[key]))
    for key in ("policy_id", "certificate_id"):
        if (case.get("eligibility") or {}).get(key):
            direct.add(str(case["eligibility"][key]))
    if (case.get("applicant") or {}).get("award_evidence_id"):
        direct.add(str(case["applicant"]["award_evidence_id"]))
    direct |= _refs((case.get("foreign") or {}).get("evidence_ids"))
    for fact in case.get("facts") or []:
        if isinstance(fact, dict):
            direct |= _refs(fact.get("evidence_ids"))
    for module in modules:
        if isinstance(module, dict):
            direct |= _refs(module.get("evidence_ids"))
    for row in mappings:
        direct |= _refs(row.get("evidence_ids"))
        selected = row.get("domestic_evidence_ids") or {}
        for i in supported_columns(case, row)[0]:
            direct |= _refs(selected.get(str(i), selected.get(i)))
    domestic = set()
    if case.get("goal_comparison"):
        for school in case.get("domestic") or []:
            if isinstance(school, dict):
                domestic |= _refs(school.get("evidence_ids"))
    result = []
    for item in case.get("evidence") or []:
        if not isinstance(item, dict) or item.get("status") != "verified" or not item.get("id"):
            continue
        key = str(item["id"])
        kind = str(item.get("type") or "").strip()
        role = str(item.get("role") or "").strip().lower()
        audience = str(item.get("audience") or "").strip().lower()
        if audience in {"internal", "reviewer_only", "process_only"} or role in _INTERNAL_EVIDENCE_KINDS or kind in _INTERNAL_EVIDENCE_KINDS:
            continue
        if ((key in direct and (kind in _WORD_SUBSTANTIVE_TYPES or role == "claim_support"))
                or (key in domestic and kind in DOMESTIC_PLAN_TYPES)):
            result.append(item)
    return result


def _course_credit_summary(case, taught, thesis, unit):
    originals = {}
    source = case.get("courses") or []
    if not source:
        return ""
    for original in source:
        if isinstance(original, dict):
            originals.setdefault(course_key(original), original)
    def keyed(rows):
        return [originals[course_key(r)] for r in rows if course_key(r) in originals]
    def stats(rows):
        return compute_credit_stats({"courses": rows})
    def number(n):
        return f"{n:g}" + (f" {unit} 学分" if unit != "—" else " 学分")
    a = stats(keyed(taught))
    b = stats(keyed(thesis))
    total = stats(source)
    if "sum" not in a or "sum" not in total or (thesis and "sum" not in b):
        return ""
    if abs(a["sum"] + b.get("sum", 0) - total["sum"]) > 1e-6:
        return ""
    pieces = ["授课表小计 " + number(a["sum"])]
    if thesis:
        pieces.append("学位论文另计 " + number(b["sum"]) + "，见「实践与研究环节」")
    pieces.append("原校学分合计 " + number(total["sum"]))
    transfer = total.get("transfer_sum", 0)
    if transfer:
        names = list(dict.fromkeys(str(r.get("transfer_source_school") or "").strip() for r in source
                                  if isinstance(r, dict) and (r.get("transfer") or r.get("is_transfer"))
                                  and str(r.get("transfer_source_school") or "").strip()))
        origin = "（来源：" + "、".join(names) + "）" if names else ""
        pieces.append("其中计入转学分 " + number(transfer) + origin + "，已包含在合计内，不重复计算")
    return "；".join(pieces) + "。"


def _short_foreign_school(foreign: dict) -> str:
    """对比表表头用短校名，避免整句英文校名与中文校名混用。"""
    en = (foreign.get("school_en") or "").lower()
    zh = (foreign.get("school_zh") or "").strip()
    if "unsw" in en or "new south wales" in en or "新南威尔士" in zh:
        return "UNSW"
    if zh:
        return zh
    return (foreign.get("school_en") or "国外院校").strip()


def goal_comparison_headers(case: dict) -> list[str]:
    """培养目标对比表表头：统一「校名/缩写 + 代码 + 中文专业名」；可用 goal_column_headers 覆盖。"""
    override = case.get("goal_column_headers")
    if isinstance(override, list) and len(override) >= 2:
        return [str(x).strip() for x in override]

    req = case.get("request") or {}
    foreign = case.get("foreign") or {}
    domestic = [d for d in (case.get("domestic") or []) if isinstance(d, dict)]
    level = normalize_level(case.get("degree_level", "")) or "硕士"
    level_short = {"本科": "学士", "硕士": "硕士", "博士": "博士"}.get(level, level)

    major_zh = (
        (req.get("foreign_major_zh_literal") or "").strip()
        or (case.get("applicant") or {}).get("original_major")
        or "国外专业"
    )
    prog_code = str(foreign.get("program_code") or "").strip()
    foreign_hdr = " ".join(
        x for x in (_short_foreign_school(foreign), prog_code, f"{major_zh}{level_short}") if x
    ).strip()

    disc = (req.get("discipline") or "").strip() or "对应学科"
    disc_code = str(req.get("discipline_code") or "").strip()
    headers = ["对比项", foreign_hdr]
    for d in domestic:
        name = (d.get("name") or "国内高校").strip()
        parts = [name]
        code = str(d.get("plan_code") or disc_code).strip()
        if code:
            parts.append(code)
        parts.append(f"{disc}{level_short}")
        headers.append(" ".join(parts))
    return headers


def set_font(run, size=None, bold=None, east="宋体"):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold


def shade(cell, color="D9E2F3"):
    tc_pr = cell._element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tc_pr.append(shd)


def _set_cell_margins(cell, top=40, bottom=40, left=50, right=50):
    """紧凑单元格边距（twips），减少表内留白。"""
    tc_pr = cell._element.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for edge, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{edge}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def _set_table_fixed_layout(table, widths_cm: list[float]):
    """固定列宽：短列收紧、长列加宽，避免 Word 平均分栏造成大片空白。"""
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    if tbl_pr is None:
        tbl_pr = OxmlElement("w:tblPr")
        tbl.insert(0, tbl_pr)
    # 去掉旧 layout
    for child in list(tbl_pr):
        if child.tag == qn("w:tblLayout"):
            tbl_pr.remove(child)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)

    total = sum(widths_cm)
    tbl_w = OxmlElement("w:tblW")
    tbl_w.set(qn("w:w"), str(int(total * 567)))  # cm≈567 twips
    tbl_w.set(qn("w:type"), "dxa")
    for child in list(tbl_pr):
        if child.tag == qn("w:tblW"):
            tbl_pr.remove(child)
    tbl_pr.append(tbl_w)

    # tblGrid
    grid = tbl.tblGrid
    if grid is None:
        grid = OxmlElement("w:tblGrid")
        tbl.insert(1, grid)
    for child in list(grid):
        grid.remove(child)
    for w in widths_cm:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(int(w * 567)))
        grid.append(gc)

    for row in table.rows:
        for i, w in enumerate(widths_cm):
            if i < len(row.cells):
                row.cells[i].width = Cm(w)


def _style_cell_paragraphs(cell, *, size: float, bold: bool = False, align=None, east="宋体"):
    for pi, p in enumerate(cell.paragraphs):
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.15
        if align is not None:
            p.alignment = align
        if not p.runs:
            continue
        for run in p.runs:
            set_font(run, size, bold if pi == 0 and bold else run.bold, east)


class Builder:
    def __init__(self, case: dict, courses: dict, *, base_dir=None, draft: bool = False, draft_reasons: list[str] | None = None):
        self.case = case
        self.base_dir = base_dir
        self.courses = courses
        self.draft = draft
        self.draft_reasons = draft_reasons or []
        self.doc = Document()
        st = self.doc.styles["Normal"]
        st.font.name = "Times New Roman"
        st.font.size = Pt(11)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
        for name in ("Title", "Heading 1", "Heading 2"):
            style = self.doc.styles[name]
            style.font.color.rgb = RGBColor(0, 0, 0)
            for border in style.element.xpath("./w:pPr/w:pBdr"):
                border.getparent().remove(border)
        for s in self.doc.sections:
            s.page_width, s.page_height = Cm(21), Cm(29.7)
            s.left_margin = s.right_margin = Cm(2.2)
            s.top_margin = s.bottom_margin = Cm(2.0)

    def H(self, text, level=1, *, in_outline=True, new_page=False):
        style = f"Heading {level}" if level and in_outline else "Title"
        p = self.doc.add_paragraph(style=style)
        p.paragraph_format.keep_with_next = True
        if new_page:
            p.paragraph_format.page_break_before = True
        r = p.add_run(text)
        set_font(r, {0: 18, 1: 14, 2: 12}[level], True, "黑体")
        if level == 0:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(6)

    def P(self, text, indent=True, size=11, bold=False, align=None):
        p = self.doc.add_paragraph()
        r = p.add_run(text)
        set_font(r, size, bold)
        if indent:
            p.paragraph_format.first_line_indent = Pt(size * 2)
        p.paragraph_format.line_spacing = 1.15 if size <= 10 else 1.4
        p.paragraph_format.space_after = Pt(4 if size <= 10 else 6)
        if align:
            p.alignment = align
        return p

    def table(
        self,
        headers,
        rows,
        widths=None,
        size=9,
        *,
        center_cols: set[int] | None = None,
        narrow_cols: set[int] | None = None,
    ):
        """widths 单位 cm。center_cols/narrow_cols 用于短列居中、紧凑排版。"""
        center_cols = center_cols or set()
        narrow_cols = narrow_cols or set()
        t = self.doc.add_table(rows=1, cols=len(headers))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False

        def _fill(cell, text: str, *, header: bool = False, col: int = 0):
            cell.text = ""
            # 多行单元格（中英课名）按行写入，避免挤成一块
            lines = str(text).split("\n") if text is not None else ["—"]
            if not lines:
                lines = ["—"]
            p0 = cell.paragraphs[0]
            set_font(p0.add_run(lines[0]), size, True if header else False, "黑体" if header else "宋体")
            for line in lines[1:]:
                p = cell.add_paragraph()
                set_font(p.add_run(line), size - 0.5 if size > 8 else size, False)
            align = WD_ALIGN_PARAGRAPH.CENTER if (header or col in center_cols) else WD_ALIGN_PARAGRAPH.LEFT
            _style_cell_paragraphs(cell, size=size, bold=header, align=align, east="黑体" if header else "宋体")
            # 短列垂直居中；长内容列顶对齐，阅读更整齐
            cell.vertical_alignment = (
                WD_CELL_VERTICAL_ALIGNMENT.CENTER
                if col in narrow_cols or header
                else WD_CELL_VERTICAL_ALIGNMENT.TOP
            )
            _set_cell_margins(cell, top=35, bottom=35, left=45, right=45)
            if header:
                shade(cell)

        t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        for i, h in enumerate(headers):
            _fill(t.rows[0].cells[i], h, header=True, col=i)
        for row in rows:
            table_row = t.add_row()
            # Keep ordinary course rows intact; unusually long entries may span pages.
            if "课号" in headers and "主要内容" in headers and all(
                len(str(value)) <= 450 and str(value).count("\n") <= 4 for value in row
            ):
                table_row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            cells = table_row.cells
            for i, v in enumerate(row):
                _fill(cells[i], str(v), header=False, col=i)

        if widths and len(widths) == len(headers):
            _set_table_fixed_layout(t, widths)
        return t

    def build(self) -> Document:
        c = self.case
        issues = personal_statement_test_issues(c) + statement_structure_issues(c) + goal_output_issues(c)
        if issues:
            raise ValueError(issues[0])
        if c.get("synthetic_fixture") is True and not self.draft:
            raise ValueError("synthetic_fixture: 合成测试输入只允许草稿")
        a = c.get("applicant") or {}
        r = c.get("request") or {}
        f = c.get("foreign") or {}
        domestic = c.get("domestic") or []
        mappings = display_courses(c)
        modules = c.get("modules") or []
        level = normalize_level(c.get("degree_level", ""))
        thesis = [row for row in mappings if is_thesis_record(row)] if level in {"本科", "硕士"} else []
        if thesis:
            mappings = [row for row in mappings if not is_thesis_record(row)]

        if self.draft:
            if c.get("synthetic_fixture") is True:
                self.P("【合成测试 · 不可提交】", indent=False, size=11, bold=True)
            self.H("【草稿 · 校验未通过 · 不得作为正式提交件】", 0)
            self.P(
                "此件仅供核对材料，不得提交。",
                indent=False,
                size=10,
                bold=True,
            )

        self.H("国外学历学位认证复核申请", 0)
        self.H("个人陈述申请及相关证明材料", 0)

        target = r.get("target_major") or ""
        field = r.get("discipline") or ""
        # 对外强调专业领域中文名；代码仅内部核对，不写成「证书打印代码」
        apply_line = f"申请专业领域/名称：{target or field}"
        if field and target and field not in target:
            apply_line = f"申请专业领域：{field}；专业名称：{target}"

        def _cover_text(value) -> str:
            text = str(value or "").strip()
            return text if text else "【缺项】"

        name_zh = str(a.get("name_zh") or "").strip()
        name_en = str(a.get("name_en") or "").strip()
        if name_zh and name_en:
            applicant_name = f"{name_zh}（{name_en}）"
        else:
            applicant_name = name_zh or name_en or "【缺项】"

        info = self.doc.add_table(rows=0, cols=2)
        info.style = "Table Grid"
        info.autofit = False
        for k, v in [
            ("申请人", applicant_name),
            ("学历层次", _cover_text(level or c.get("degree_level", ""))),
            ("原认证书编号", _cover_text(a.get("cert_no"))),
            ("就读院校", _cover_text(f.get("school_zh", "") or f.get("school_en", ""))),
            ("就读项目", _cover_text(f"{f.get('program','')}（{f.get('program_code','')}）".replace("（）", ""))),
            ("开设学院", _cover_text(f.get("school_unit", ""))),
            ("原认证结果", _cover_text(a.get("original_major", ""))),
            ("申请复核为", _cover_text(apply_line)),
        ]:
            cells = info.add_row().cells
            cells[0].text = ""
            cells[1].text = ""
            set_font(cells[0].paragraphs[0].add_run(k), 10.5, True, "黑体")
            set_font(cells[1].paragraphs[0].add_run(v), 10.5)
            shade(cells[0], "F2F2F2")
            _set_cell_margins(cells[0])
            _set_cell_margins(cells[1])
            cells[0].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cells[1].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            _style_cell_paragraphs(cells[0], size=10.5, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, east="黑体")
            _style_cell_paragraphs(cells[1], size=10.5, align=WD_ALIGN_PARAGRAPH.LEFT)
        _set_table_fixed_layout(info, [3.0, 13.6])

        self.doc.add_paragraph()
        self.H("目　录", 0)
        goal_rows = c.get("goal_comparison") or []
        # 本/硕对齐示范 Word：不出「培养环节对照」章；博士才渲染 modules。
        modules_section = modules if level == "博士" else []
        public_sources = _word_source_evidence(c, mappings, modules_section)
        public_ids = {str(e["id"]) for e in public_sources}
        evidence = [e for e in public_sources
                    if str(e.get("source", "")).startswith(("https://", "http://"))]
        excerpts = [e for e in evidence if e.get("excerpt") and e.get("locator")
                    and e.get("type") not in DOMESTIC_PLAN_TYPES]
        appendix_data = evidence or excerpts
        headings = ["个人陈述"]
        for name, data in (
            ("培养目标与研究方向对比", goal_rows),
            ("培养环节对照", modules_section),
            ("课程对比", mappings),
            ("附录", appendix_data),
        ):
            if data:
                headings.append(name)
        numbered = dict(zip(headings, (f"{n}、{h}" for n, h in zip("一二三四五", headings))))
        subsections = [title for title, data in (
            ("附录一：培养方案及课程信息来源", evidence),
            ("附录二：课程描述原文", excerpts),
        ) if data]
        toc = [(title, 0) for title in numbered.values()] + [(title, 1) for title in subsections]
        for text, lvl in toc:
            p = self.doc.add_paragraph()
            set_font(p.add_run(text), 12 if lvl == 0 else 11, lvl == 0)
            p.paragraph_format.left_indent = Cm(1.0 + lvl * 1.0)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.5

        # 封面和目录单独成页，避免个人陈述从封面底部开始。
        self.H(numbered["个人陈述"], new_page=True)
        stmt = c.get("personal_statement")
        if stmt:
            for kind, line in statement_lines(str(stmt), f.get("credit_unit")):
                self.P(line, indent=kind == "body", bold=kind == "point")
        else:
            self.P("（请在 case.yaml 的 personal_statement 字段按 templates.md 填写）", indent=False)
        signature = self.P("申请人签名：＿＿＿＿＿＿＿＿", indent=False, align=WD_ALIGN_PARAGRAPH.RIGHT)
        signature.paragraph_format.keep_with_next = True
        self.P(a.get("sign_date") or "日期：＿＿＿＿＿＿＿＿", indent=False, align=WD_ALIGN_PARAGRAPH.RIGHT)

        # 培养目标（竖版可用宽约 16.6cm：对比项窄、三校内容列均分加宽）
        if goal_rows:
            self.H(numbered["培养目标与研究方向对比"], new_page=True)
            versions = [f"{d['name']}（{d.get('version') or d.get('plan_year')}）"
                        for d in domestic if d.get("name") and (d.get("version") or d.get("plan_year"))]
            if versions:
                self.P("对照方案版本：" + "、".join(versions), indent=False, size=9)
            headers = goal_comparison_headers(c)
            # 行首「对比项」列与表头对齐；若行内误带旧表头文案则仍按列位置渲染
            n_content = max(1, len(headers) - 1)
            label_w = 2.4
            content_w = round((16.6 - label_w) / n_content, 2)
            goal_widths = [label_w] + [content_w] * n_content
            normalized = []
            for row in goal_rows:
                cells = [clean_cell(x) for x in row]
                # 保证列数与表头一致
                if len(cells) < len(headers):
                    cells = cells + ["—"] * (len(headers) - len(cells))
                elif len(cells) > len(headers):
                    cells = cells[: len(headers)]
                normalized.append(cells)
            goal_table = self.table(
                headers,
                normalized,
                widths=goal_widths,
                size=9,
                center_cols={0},
                narrow_cols={0},
            )
            summary = " ".join(str(c.get("goal_summary") or "").split())
            if summary:
                if not summary.startswith("对比可见"):
                    summary = "对比可见，" + summary
                for cell in goal_table.rows[-1].cells:
                    for para in cell.paragraphs:
                        para.paragraph_format.keep_with_next = True
                conclusion = self.P(summary, indent=False, size=10)
                conclusion.paragraph_format.keep_together = True
                conclusion.paragraph_format.space_before = Pt(3)
        if mappings or modules_section:
            new = self.doc.add_section(WD_SECTION_START.NEW_PAGE)
            # The last portrait paragraph is a section marker, not another content page.
            switch = self.doc.paragraphs[-1]
            fmt = switch.paragraph_format
            fmt.space_before = fmt.space_after = Pt(0)
            fmt.line_spacing = Pt(1)
            fmt.keep_with_next = False
            fmt.keep_together = False
            fmt.widow_control = False
            fmt.page_break_before = False
            new.orientation = WD_ORIENT.LANDSCAPE
            new.page_width, new.page_height = new.page_height, new.page_width
            new.left_margin = new.right_margin = Cm(1.8)
        if modules_section:
            self.H(numbered["培养环节对照"])
            dnames = [d.get("name", f"高校{i+1}") for i, d in enumerate(domestic)]
            headers = ["序号", "国外环节/要求", "依据来源", "主要内容"] + dnames
            rows = []
            for i, m in enumerate(modules_section, 1):
                row = [
                    i,
                    clean_cell(m.get("name", "")),
                    clean_cell("、".join(str(eid) for eid in m["evidence_ids"] if str(eid) in public_ids)
                               if isinstance(m.get("evidence_ids"), list) else m.get("source", "")),
                    clean_cell(m.get("desc", "")),
                ]
                for j, _ in enumerate(domestic):
                    row.append(clean_cell(m.get(f"domestic_{j}", "—")))
                rows.append(row)
            # 横版环节表：序号窄，主要内容宽
            n_dom = len(dnames)
            desc_w = 7.5 if mappings else 4.5
            table_width = 24.3 if mappings else 16.6
            side = (table_width - 0.9 - 3.2 - 2.4 - desc_w) / max(n_dom, 1)
            mod_widths = [0.9, 3.2, 2.4, desc_w] + [side] * n_dom
            self.table(
                headers,
                rows,
                widths=mod_widths,
                size=8.5,
                center_cols={0},
                narrow_cols={0},
            )
        table_refs = {}
        if mappings:
            self.H(numbered["课程对比"])
            plans = []
            all_evidence = {str(e.get("id")): e for e in c.get("evidence") or [] if isinstance(e, dict)}
            for school in domestic:
                official = next((all_evidence[str(eid)] for eid in school.get("evidence_ids") or []
                                 if str(eid) in public_ids and str(eid) in all_evidence
                                 and all_evidence[str(eid)].get("type") in DOMESTIC_PLAN_TYPES), {})
                name = str(school.get("name") or "").strip()
                title = str(school.get("plan_title") or official.get("title") or official.get("name") or "").strip().strip("《》")
                version = str(school.get("year_or_version") or school.get("version") or school.get("plan_year")
                              or official.get("year_or_version") or "").strip()
                if name and title and (official or self.draft):
                    plans.append(name + "《" + title + "》" + (f"（{version}）" if version else ""))
            intro = []
            if plans:
                intro.append("国内对照课程取自" + "、".join(plans) + "。")
            if domestic:
                intro.append("「—」表示未查到可核的相似课程，国内学分按原方案列示，不换算。")
            note = c.get("course_table_note", "")
            if note and (self.draft or not re.search(r"合成|测试|示例|仅供查看|不可提交", str(note))):
                note = " ".join(str(note).split())
                if note:
                    intro.append(note if note.endswith(("。", "！", "？", "；")) else note + "。")
            dnames = [d.get("name", f"高校{i+1}") for i, d in enumerate(domestic)]
            from decimal import Decimal, InvalidOperation
            originals = {course_key(r): r for r in c.get("courses") or [] if isinstance(r, dict)}
            credits = [originals.get(course_key(row), {}).get("credits") for row in mappings]
            try:
                values = [Decimal(str(v)) for v in credits]
                uniform = (bool(values) and all(v.is_finite() and v > 0 for v in values)
                           and len(set(values)) == 1)
            except (InvalidOperation, ValueError):
                uniform = False
            unit = clean_cell(re.sub(r"\s*学分\s*$", "", str(f.get("credit_unit") or "").strip()))
            if re.fullmatch(r"SCQF(?:\s+credits?)?(?:\s*[（(]英国学分[）)])?", unit, re.IGNORECASE):
                unit = "SCQF"
            suffix = (" " + unit + " 学分") if unit != "—" else " 原校学分"
            if uniform:
                amount = format(values[0].normalize(), "f")
                intro.append("本表每门课程均为 " + amount + suffix + "。")
            headers = ["序号", "课号", "课程名称", "修读方式"]
            if not uniform:
                headers.append("原校学分")
            headers += ["主要内容"] + dnames
            rows = []
            refs_by_id = {str(e.get("id")): e for e in c.get("evidence") or [] if isinstance(e, dict)}
            draft_gaps = {key: label for label, keys in course_evidence_gaps(c).items() for key in keys} if self.draft else {}
            for i, m in enumerate(mappings, 1):
                code = m.get("code") or ""
                title = m.get("title") or m.get("title_en") or (
                    f"{self.courses.get(code, {}).get('title', '')}" if code in self.courses else ""
                )
                if m.get("title_zh"):
                    title = f"{m['title_zh']}\n{title}" if title else m["title_zh"]
                desc = m.get("desc") or self.courses.get(code, {}).get("desc", "")
                gap = draft_gaps.get(course_key(m))
                if gap and (m.get("academic_session") or not desc):
                    desc = {
                        "course_content": "原校课程说明未核实",
                        "course_content_year": "原校课程说明的适用学年未核实",
                        "rpl_content": "原修读记录或课程说明未核实",
                        "summary_missing": "原校课程说明尚未整理",
                    }[gap]
                # 主要内容保留 handbook 要点；过短由 Agent/模板约束，此处仅防极端超长撑破表格
                desc_cell = desc if len(desc) <= 600 else (desc[:600] + "…")
                mode = clean_cell(m.get("mode", ""))
                # 表内短写，减少窄列撑破；完整口径仍见 note / case
                mode_short = (
                    "转学分（打包）"
                    if "打包" in mode
                    else ("转学分" if mode.startswith("转学分") else mode)
                )
                row = [
                    i,
                    code or "—",
                    clean_cell(title),
                    mode_short,
                ]
                if not uniform:
                    row.append(clean_cell(credits[i - 1]))
                row.append(clean_cell(desc_cell))
                cells, _ = supported_columns(c, m)
                for j in range(len(domestic)):
                    label = clean_cell(cells.get(j, "—"))
                    if j in cells:
                        decisions = m.get("column_reviews") or {}
                        review = decisions.get(str(j), decisions.get(j, {}))
                        refs = m.get("domestic_evidence_ids") or {}
                        ids = [eid for eid in refs.get(str(j), refs.get(j, [])) if str(eid) in public_ids]
                        raw_ids = refs.get(str(j), refs.get(j, []))
                        entries = [verified_domestic_course_entry(refs_by_id.get(str(eid), {}), cells[j])
                                   for eid in raw_ids if str(eid) in public_ids]
                        course_code = next((str(entry["code"]) for entry in entries if entry and entry.get("code")), "")
                        known_credits = {str(entry["credits"]) for entry in entries if entry and "credits" in entry}
                        credit = next(iter(known_credits)) + " 学分" if len(known_credits) == 1 else ""
                        details = "，".join(part for part in (course_code, credit) if part)
                        if details:
                            label += "（" + details + "）"
                        if review.get("basis") != "official_title":
                            label += "\n" + review["overlap"]
                        if ids:
                            for eid in ids:
                                table_refs.setdefault(str(eid), len(table_refs) + 1)
                            label += "".join(f"〔{table_refs[str(eid)]}〕" for eid in ids)
                    row.append(label)
                rows.append(row)
            # A4 横版正文内分配：序号/学分窄，内容列最大，国内列各留足课名和课号宽度。
            compact = [0.85, 1.95, 3.1, 1.75] + ([] if uniform else [1.45])
            desc_width = 9.25 if uniform else 8.1
            if not uniform and unit != "—":
                intro.append("原校学分单位为 " + unit + "，不换算。")
            if intro:
                self.P("说明：" + "".join(intro), indent=False, size=9)
            course_widths = compact + ([desc_width] + [(24.3 - sum(compact) - desc_width) / len(dnames)] * len(dnames)
                                       if dnames else [24.3 - sum(compact)])
            short_cols = {0, 1, 3} | (set() if uniform else {4})
            self.table(headers, rows, widths=course_widths, size=8.5,
                       center_cols=short_cols, narrow_cols=short_cols)
            notes = []
            credit_summary = _course_credit_summary(c, mappings, thesis, unit)
            if credit_summary:
                notes.append(credit_summary)
            else:
                credit_note = str(c.get("credit_note") or "").strip()
                if credit_note and (self.draft or not re.search(r"合成|测试|示例|仅供查看|不可提交", credit_note)):
                    for line in credit_note.splitlines():
                        line = line.strip()
                        if line:
                            notes.append(line if line.endswith(("。", "！", "？", "；")) else line + "。")
            if notes:
                self.P("说明：" + "".join(notes), indent=False, size=9)

        if subsections:
            self.H(numbered["附录"])
        if evidence:
            self.H("附录一：培养方案及课程信息来源", 2)
            for item in evidence:
                details = [item.get(k) for k in ("school", "year_or_version", "locator")]
                number = table_refs.get(str(item.get("id")))
                label = "，".join(str(value) for value in details if value)
                if number:
                    label = f"〔{number}〕" + label
                source_line = self.P(label + "　" if label else "", indent=False, size=9)
                add_source_link(source_line, item["source"])
        if excerpts:
            self.H("附录二：课程描述原文", 2)
            for item in excerpts:
                self.P(f"{item.get('id', '')}　{item['locator']}", indent=False, size=10,
                       bold=True).paragraph_format.keep_with_next = True
                self.P(item["excerpt"], indent=False, size=9)
        return self.doc


def _draft_path(path: Path) -> Path:
    if path.name.startswith("草稿"):
        return path
    return path.with_name("草稿_" + path.name)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("case_yaml")
    ap.add_argument("-o", "--output", default="个人陈述申请及相关证明材料.docx")
    ap.add_argument("--courses", default="courses.json")
    ap.add_argument("--allowed", default="", help="成绩单/录取课号，逗号分隔")
    ap.add_argument("--allowed-file", default="")
    ap.add_argument(
        "--strict",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="生成前校验（默认开）。--no-strict 仅调试：强制草稿标注，不得当终稿",
    )
    ap.add_argument(
        "--allow-draft",
        action="store_true",
        help="正式闸门失败时仍写出带草稿标注的文件，并 exit 1",
    )
    ap.add_argument(
        "--test-catalogue",
        action="store_true",
        help="启用测试目录白名单（仅测用）",
    )
    ap.add_argument(
        "--skip-postcheck",
        action="store_true",
        help="仅调试：跳过生成后抽检；输出强制为草稿名",
    )
    ap.add_argument(
        "--mode",
        choices=["final", "draft", "auto"],
        default="auto",
        help="final=完整流程正式生成；draft=过程稿；auto=按校验结果",
    )
    args = ap.parse_args()
    case = yaml.safe_load(Path(args.case_yaml).read_text(encoding="utf-8"))
    level = normalize_level(case.get("degree_level", ""))
    if not level:
        print("ERROR: case.yaml 缺少 degree_level（本科/学士|硕士|博士）", file=sys.stderr)
        sys.exit(2)

    allowed = {x.strip() for x in args.allowed.split(",") if x.strip()}
    if args.allowed_file:
        allowed |= {
            ln.strip()
            for ln in Path(args.allowed_file).read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        }
    if not allowed and case.get("allowed_codes"):
        allowed = {str(x).strip() for x in case["allowed_codes"] if str(x).strip()}

    statement_issues = personal_statement_test_issues(case) + statement_structure_issues(case) + goal_output_issues(case)
    if statement_issues:
        print("FAIL: " + statement_issues[0], file=sys.stderr)
        sys.exit(1)
    if case.get("synthetic_fixture") is True and args.mode == "final":
        print("FAIL: 合成测试输入只允许草稿。", file=sys.stderr)
        sys.exit(1)
    debug_bypass = (not args.strict) or args.skip_postcheck
    delivery = str(case.get("delivery_status") or "").strip()

    # 生成完整 Word 时始终跑 final 闸门（单项 task_type 不得绕过）
    pre_errs: list[str] = []
    if not debug_bypass:
        pre_errs = validate_case(
            case,
            allowed_codes=allowed if allowed else None,
            use_test_catalogue_whitelist=args.test_catalogue,
            purpose="final" if args.mode in {"final", "auto"} else "draft",
        )
        if pre_errs and not args.allow_draft and args.mode != "draft":
            print(
                "FAIL: 正式生成闸门未通过，已阻止未标注终稿（可用 --allow-draft 或 --mode draft）",
                file=sys.stderr,
            )
            for e in pre_errs:
                print("-", e, file=sys.stderr)
            sys.exit(1)

    # V24-01：未标注终稿取决于确认/证据/正文闸门，不要求提前虚报 delivery=已完成
    # 「已完成」仅表示整包验收通过；生成阶段常用「待确认」
    if args.mode == "draft":
        is_draft = True
    else:
        is_draft = bool(pre_errs) or debug_bypass or case.get("synthetic_fixture") is True
    if delivery == "草稿" and not pre_errs and not debug_bypass and args.mode != "draft":
        # 显式草稿状态：仍允许生成，但强制草稿标注
        is_draft = True
        if not pre_errs:
            pre_errs = ["delivery_status: 当前为「草稿」，输出带草稿标注（确认与整包验收后可出正式件）"]

    courses_path = Path(args.courses)
    courses = json.loads(courses_path.read_text(encoding="utf-8")) if courses_path.exists() else {}
    # 兼容 fetch_unsw_handbook 部分失败包装 {ok, failed, year, level}
    if isinstance(courses, dict) and "ok" in courses and isinstance(courses["ok"], dict):
        courses = courses["ok"]
    if isinstance(courses, list):
        courses = {x["code"]: x for x in courses if "code" in x}

    requested = Path(args.output)
    # 草稿不覆盖正式路径：写到 草稿_* ，保留已有有效终稿
    out_path = _draft_path(requested) if is_draft else requested
    out_path.parent.mkdir(parents=True, exist_ok=True)

    case_path = Path(args.case_yaml).resolve()
    attachment_root = case_path.parent
    if attachment_root.name == "02_过程资料":
        attachment_root = attachment_root.parent
    doc = Builder(case, courses, base_dir=attachment_root, draft=is_draft, draft_reasons=pre_errs).build()
    tmp_path = out_path.with_name(out_path.stem + ".__tmp__.docx")
    doc.save(str(tmp_path))

    post: list[str] = []
    if not args.skip_postcheck:
        rendered = extract_docx_text(tmp_path)
        post = validate_generated_text(rendered) + validate_award_claims(case, rendered)
    if post and not is_draft:
        # 隔离到过程资料目录（若有），并重写带草稿标记的正文
        work = ((case.get("output_dirs") or {}).get("work") or "").strip()
        if work:
            q = Path(work) / ("不合格_" + requested.name)
            q.parent.mkdir(parents=True, exist_ok=True)
        else:
            q = _draft_path(requested)
        tmp_path.unlink(missing_ok=True)
        bad = Builder(case, courses, base_dir=attachment_root, draft=True, draft_reasons=post).build()
        bad.save(str(q))
        print("FAIL: 生成后校验未通过；已隔离为过程草稿，未写入未标记终稿", file=sys.stderr)
        for e in post:
            print("-", e, file=sys.stderr)
        print("wrote", q, "(隔离草稿)", file=sys.stderr)
        sys.exit(1)

    if out_path.exists():
        out_path.unlink()
    tmp_path.replace(out_path)

    print("wrote", out_path, f"(degree_level={level}{'；草稿' if is_draft else ''})")
    if is_draft and pre_errs:
        for e in pre_errs:
            print("-", e, file=sys.stderr)
    if post and is_draft:
        for e in post:
            print("draft-postcheck:", e, file=sys.stderr)
    if is_draft or debug_bypass:
        for category, keys in course_evidence_gaps(case).items():
            print("course_evidence_audit:", category, "、".join(keys), file=sys.stderr)
        print("NOTE: 本文件为草稿/调试输出，不得当作正式提交件", file=sys.stderr)
        sys.exit(1)

    # V23-02：Word 合格 ≠ 整包完成；缺 post 清单项时保留 Word，明确材料包未完成
    from case_validate import validate_delivery_files

    post_files = validate_delivery_files(case, base_dir=attachment_root)
    if post_files:
        print(
            "PACKAGE_INCOMPLETE: Word 已生成且通过正文校验，但材料包未完成；"
            "请保持/改为「部分完成」，不得标「已完成」或宣称可直接交全包",
            file=sys.stderr,
        )
        for e in post_files:
            print("-", e, file=sys.stderr)
        sys.exit(2)

    if delivery == "已完成":
        print("OK: Word 与材料包验收通过（仍须人工对照 templates 与证据）")
    else:
        print(
            "OK: Word 正文校验通过；delivery_status 尚未「已完成」——"
            "请在整包文件齐备后更新状态（当前可用「待确认」/「部分完成」）",
        )


if __name__ == "__main__":
    main()
