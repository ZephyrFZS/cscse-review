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
import json
import sys
from pathlib import Path

import yaml
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from case_validate import (
    extract_docx_text,
    normalize_level,
    validate_case,
    validate_generated_text,
)


def clean_cell(v) -> str:
    s = str(v if v is not None else "—")
    # never print internal grades
    for bad in ("（强）", "(强)", "（中）", "(中)", "（弱）", "(弱)", "强：", "中：", "弱："):
        s = s.replace(bad, "")
    return s.strip() or "—"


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


class Builder:
    def __init__(self, case: dict, courses: dict, *, draft: bool = False, draft_reasons: list[str] | None = None):
        self.case = case
        self.courses = courses
        self.draft = draft
        self.draft_reasons = draft_reasons or []
        self.doc = Document()
        st = self.doc.styles["Normal"]
        st.font.name = "Times New Roman"
        st.font.size = Pt(11)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
        for s in self.doc.sections:
            s.left_margin = s.right_margin = Cm(2.2)
            s.top_margin = s.bottom_margin = Cm(2.0)

    def H(self, text, level=1):
        p = self.doc.add_paragraph()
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
        p.paragraph_format.line_spacing = 1.4
        if align:
            p.alignment = align

    def table(self, headers, rows, widths=None, size=9):
        t = self.doc.add_table(rows=1, cols=len(headers))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, h in enumerate(headers):
            c = t.rows[0].cells[i]
            c.text = ""
            set_font(c.paragraphs[0].add_run(h), size, True, "黑体")
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            shade(c)
        for row in rows:
            cells = t.add_row().cells
            for i, v in enumerate(row):
                cells[i].text = ""
                set_font(cells[i].paragraphs[0].add_run(str(v)), size)
        if widths:
            for row in t.rows:
                for i, w in enumerate(widths):
                    row.cells[i].width = Cm(w)
        self.doc.add_paragraph()

    def build(self) -> Document:
        c = self.case
        a = c["applicant"]
        r = c.get("request") or {}
        f = c.get("foreign") or {}
        domestic = c.get("domestic") or []
        mappings = c.get("mappings") or []
        modules = c.get("modules") or []
        level = normalize_level(c.get("degree_level", ""))

        if self.draft:
            self.H("【草稿 · 校验未通过 · 不得作为正式提交件】", 0)
            self.P(
                "以下材料因生成前校验未通过而仅作草稿。请修复后重新生成终稿。原因："
                + ("；".join(self.draft_reasons[:12]) if self.draft_reasons else "见命令行输出"),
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

        info = self.doc.add_table(rows=0, cols=2)
        info.style = "Table Grid"
        for k, v in [
            ("申请人", f"{a.get('name_zh','')}（{a.get('name_en','')}）"),
            ("学历层次", level or c.get("degree_level", "")),
            ("原认证书编号", a.get("cert_no", "")),
            ("就读院校", f.get("school_zh", "") or f.get("school_en", "")),
            ("就读项目", f"{f.get('program','')}（{f.get('program_code','')}）".replace("（）", "")),
            ("开设学院", f.get("school_unit", "")),
            ("原认证结果", a.get("original_major", "")),
            ("申请复核为", apply_line),
        ]:
            cells = info.add_row().cells
            cells[0].text = ""
            cells[1].text = ""
            set_font(cells[0].paragraphs[0].add_run(k), 10.5, True)
            set_font(cells[1].paragraphs[0].add_run(v), 10.5)
            shade(cells[0], "F2F2F2")
            cells[0].width = Cm(3)
            cells[1].width = Cm(13.5)

        self.doc.add_paragraph()
        self.H("目　录", 0)
        toc = [
            ("一、个人陈述", 0),
            ("二、培养目标与研究方向对比", 0),
        ]
        if level == "博士":
            toc += [("三、培养环节对照", 0), ("四、课程对比（辅）", 0), ("五、附录", 0)]
            course_heading = "四、课程对比（辅）"
            module_heading = "三、培养环节对照"
            appendix_heading = "五、附录"
        else:
            toc += [("三、课程对比", 0), ("四、附录", 0)]
            course_heading = "三、课程对比"
            module_heading = None
            appendix_heading = "四、附录"
        toc += [
            (f"附录一：培养方案及课程信息来源", 1),
            (f"附录二：国外课程描述原文", 1),
            (f"附录三：提交附件清单", 1),
        ]
        for text, lvl in toc:
            p = self.doc.add_paragraph()
            set_font(p.add_run(text), 12 if lvl == 0 else 11, lvl == 0)
            p.paragraph_format.left_indent = Cm(1.0 + lvl * 1.0)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.5
        self.doc.add_page_break()

        # 个人陈述
        self.H("一、个人陈述")
        stmt = c.get("personal_statement")
        if stmt:
            for para in stmt.strip().split("\n"):
                if para.strip():
                    self.P(
                        para.strip(),
                        indent=not para.strip().startswith(
                            ("1.", "2.", "3.", "此致", "申请人", "恳请", "尊敬", "您好")
                        ),
                    )
        else:
            self.P("（请在 case.yaml 的 personal_statement 字段按 templates.md 填写）", indent=False)
        self.P("申请人（签名）：＿＿＿＿＿＿＿＿（线上提交以系统为准，非强制手签）", indent=False, align=WD_ALIGN_PARAGRAPH.RIGHT)
        self.P(a.get("sign_date", ""), indent=False, align=WD_ALIGN_PARAGRAPH.RIGHT)
        self.doc.add_page_break()

        # 培养目标
        self.H("二、培养目标与研究方向对比")
        goal_rows = c.get("goal_comparison") or []
        if goal_rows:
            headers = ["对比项", f.get("program", "国外项目")] + [d.get("name", "") for d in domestic]
            self.table(headers, [[clean_cell(x) for x in row] for row in goal_rows], size=9)
        else:
            self.P("（在 case.yaml 的 goal_comparison 中填写对比行）", indent=False)

        # 博士环节主表
        if level == "博士":
            self.H(module_heading)
            if modules:
                dnames = [d.get("name", f"高校{i+1}") for i, d in enumerate(domestic)]
                headers = ["序号", "国外环节/要求", "依据来源", "主要内容"] + dnames
                rows = []
                for i, m in enumerate(modules, 1):
                    row = [
                        i,
                        clean_cell(m.get("name", "")),
                        clean_cell(m.get("source", "")),
                        clean_cell(m.get("desc", "")),
                    ]
                    for j, _ in enumerate(domestic):
                        row.append(clean_cell(m.get(f"domestic_{j}", "—")))
                    rows.append(row)
                self.table(headers, rows, size=8.5)
            else:
                self.P("（博士课少时请在 case.yaml 的 modules 填写培养环节对照）", indent=False)

        # 课程对比 — landscape
        new = self.doc.add_section()
        new.orientation = WD_ORIENT.LANDSCAPE
        new.page_width, new.page_height = new.page_height, new.page_width
        new.left_margin = new.right_margin = Cm(1.8)
        self.H(course_heading)
        if level == "博士":
            self.P("以下为授课课程对照（辅）；研究型项目以培养环节为主。", indent=False, size=9)
        note = c.get("course_table_note", "")
        if note:
            self.P(note, indent=False, size=9)
        dnames = [d.get("name", f"高校{i+1}") for i, d in enumerate(domestic)]
        headers = ["序号", "课号", "课程名称", "修读方式", "主要内容"] + dnames
        rows = []
        for i, m in enumerate(mappings, 1):
            code = m.get("code", "")
            title = m.get("title") or (
                f"{self.courses.get(code, {}).get('title', '')}" if code in self.courses else ""
            )
            if m.get("title_zh"):
                title = f"{m['title_zh']}\n{title}" if title else m["title_zh"]
            desc = m.get("desc") or self.courses.get(code, {}).get("desc", "")
            row = [
                i,
                code,
                clean_cell(title),
                clean_cell(m.get("mode", "")),
                clean_cell(desc[:200] + ("…" if len(desc) > 200 else "")),
            ]
            for j, _ in enumerate(domestic):
                key = f"domestic_{j}"
                if key in m:
                    cell = m.get(key)
                elif isinstance(m.get("domestic"), list) and j < len(m["domestic"]):
                    cell = m["domestic"][j]
                else:
                    cell = "—"
                # 弱/无/待核实 → 终稿 —（仅强/中可保留国内对应）
                if (m.get("strength") or "") in {"弱", "无", "待核实"}:
                    cell = "—"
                row.append(clean_cell(cell))
            rows.append(row)
        self.table(headers, rows, size=8.5)
        credit_note = c.get("credit_note", "")
        if credit_note:
            self.P(credit_note, indent=False, size=9.5)

        # 附录 — portrait
        back = self.doc.add_section()
        back.orientation = WD_ORIENT.PORTRAIT
        back.page_width, back.page_height = back.page_height, back.page_width
        back.left_margin = back.right_margin = Cm(2.2)
        self.H(appendix_heading)
        self.H("附录一：培养方案及课程信息来源", 2)
        if f.get("handbook_program_url"):
            self.P(f"国外项目页：{f['handbook_program_url']}", indent=False, size=10)
        for d in domestic:
            year = d.get("plan_year") or d.get("version", "")
            self.P(f"{d.get('name','')}：{d.get('url','')}（{year}）", indent=False, size=10)
        for code in [m.get("code") for m in mappings if m.get("code")]:
            meta = self.courses.get(code) or {}
            if meta.get("url"):
                yr = meta.get("year", "")
                self.P(f"{code} {meta.get('title','')}：{meta['url']}" + (f"（{yr}）" if yr else ""), indent=False, size=10)

        self.H("附录二：国外课程描述原文", 2)
        for code in [m.get("code") for m in mappings if m.get("code")]:
            meta = self.courses.get(code) or {}
            if not meta:
                continue
            self.P(
                f"{code} {meta.get('title','')}（{meta.get('uoc','')}，{meta.get('year','')}）",
                indent=False,
                size=10,
                bold=True,
            )
            self.P(meta.get("desc", ""), indent=False, size=9)

        self.H("附录三：提交附件清单", 2)
        for item in c.get("attachments") or []:
            self.P(item, indent=False, size=10)

        return self.doc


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
        help="生成前严格校验（默认开启；--no-strict 跳过，仅调试）",
    )
    ap.add_argument(
        "--allow-draft",
        action="store_true",
        help="校验失败时仍写出带草稿标注的文件，并 exit 1",
    )
    ap.add_argument(
        "--test-catalogue",
        action="store_true",
        help="启用测试目录白名单（仅测用）",
    )
    ap.add_argument(
        "--skip-postcheck",
        action="store_true",
        help="跳过生成后文本抽检",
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

    pre_errs: list[str] = []
    if args.strict:
        work = dict(case)
        # 终稿路径：若调用方提供了课号集合或 case 已有，则强制核对
        if allowed:
            work["require_allowed_codes"] = False
        pre_errs = validate_case(
            work,
            allowed_codes=allowed if allowed else None,
            use_test_catalogue_whitelist=args.test_catalogue,
        )
        if pre_errs and not args.allow_draft:
            print("FAIL: 生成前校验未通过，已阻止终稿输出（可用 --allow-draft 仅出草稿）", file=sys.stderr)
            for e in pre_errs:
                print("-", e, file=sys.stderr)
            sys.exit(1)

    courses_path = Path(args.courses)
    courses = json.loads(courses_path.read_text(encoding="utf-8")) if courses_path.exists() else {}
    if isinstance(courses, list):
        courses = {x["code"]: x for x in courses if "code" in x}

    is_draft = bool(pre_errs)
    out_path = Path(args.output)
    if is_draft and not out_path.name.startswith("草稿"):
        out_path = out_path.with_name("草稿_" + out_path.name)

    doc = Builder(case, courses, draft=is_draft, draft_reasons=pre_errs).build()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    print("wrote", out_path, f"(degree_level={level}{'；草稿' if is_draft else ''})")

    if not args.skip_postcheck:
        post = validate_generated_text(extract_docx_text(out_path))
        if post and not is_draft:
            print("FAIL: 生成后校验未通过，请勿将本文件当终稿提交", file=sys.stderr)
            for e in post:
                print("-", e, file=sys.stderr)
            sys.exit(1)
        if post and is_draft:
            for e in post:
                print("draft-postcheck:", e, file=sys.stderr)

    if is_draft:
        sys.exit(1)
    print("OK: 生成前/后校验通过（仍须人工对照 templates 与证据）")


if __name__ == "__main__":
    main()
