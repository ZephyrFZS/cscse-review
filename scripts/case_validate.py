#!/usr/bin/env python3
"""Shared case validation (D131–D133) — V2.2 hardened gates.

purpose: data | draft | final
Catalogue whitelist is test-only (J3).
"""
from __future__ import annotations

from datetime import date
from calendar import monthrange
from urllib.parse import urlsplit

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
    r"QS\s*排名|QS\s*前|名校背书|"
    r"不勉强凑对|不作课程级对应|不作对应|暂缺可核验|仅见课名清单|仅见课名|"
    r"缺课描故|表内从缺|合成摘要题|（课名）|\(课名\)|"
    r"未强行纳入|未纳入专业核心|未纳入专业核心对比|未纳入专业核心对应|"
    r"不作\w{0,8}核心对应|不作为\w{0,8}核心对应|不作化工核心|"
    r"不以虚构|虚构授课课表|材料明示无有|无发表记录|不作发表方面主张|无发表声明)"
)
GRADE_LEAK_RE = re.compile(
    r"(强对应|中对应|弱对应|高度一致|完全等同|保证通过|QS\s*前|证书将显示代码|"
    r"不勉强凑对|不作课程级对应|不作对应|合成摘要题|"
    r"未强行纳入|不作\w{0,8}核心对应|不作为\w{0,8}核心对应)"
)
PLACEHOLDER_RE = re.compile(
    r"(TODO|TBD|FIXME|【待填】|【占位】|\{\{[^{}]+\}\}|占位符|＜待填＞|<待填>|"
    r"请在\s*case\.yaml|在\s*case\.yaml\s*的|按\s*templates\.md\s*填写)",
    re.I,
)
PROCESS_NOTE_RE = BANNED_RE  # 终稿过程语与禁用词共用高信号清单
# 无转学分时整句不写；禁止主动声明「无/没有转学分」自找麻烦
NO_TRANSFER_DENIAL_RE = re.compile(
    r"(无转学分|没有转学分|未发生转学分|不存在转学分|无学分转入|未转入学分)"
)
# 示范 Word 目标对比表 6 项（标签锁定；禁止用「项目/层次/核心训练」等替代）
REQUIRED_GOAL_LABELS = (
    "开设单位",
    "培养目标",
    "专业方向",
    "学分与学制",
    "核心课程领域",
    "实践与研究环节",
)
FORBIDDEN_GOAL_LABELS = {"项目", "层次", "学科归属", "核心训练"}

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


def _iso_date(value):
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def eligibility_status(case, today=None):
    """核查常规路径。外部政策和书证由 Agent 实读，脚本只核对其记录。"""
    today = today or date.today()
    check = case.get("eligibility") or {}
    by_id = _evidence_index(case)
    cert = by_id.get(check.get("certificate_id"), {})
    policy = by_id.get(check.get("policy_id"), {})
    issued = _iso_date((case.get("applicant") or {}).get("cert_date"))
    checked = _iso_date(check.get("checked_on"))
    if not issued or not checked or not issued <= checked <= today:
        return "unknown"
    if (cert.get("type") not in CERT_TYPES or cert.get("status") != "verified"
            or not cert.get("source") or not cert.get("locator")
            or _iso_date(cert.get("issued_on")) != issued):
        return "unknown"
    url = urlsplit(str(policy.get("source") or ""))
    if (policy.get("type") != "review_policy" or policy.get("status") != "verified"
            or url.scheme != "https" or not (url.hostname or "").endswith(".cscse.edu.cn")
            or not policy.get("excerpt") or not policy.get("locator")):
        return "unknown"
    if issued.year >= 9999:
        return "unknown"
    deadline = issued.replace(year=issued.year + 1,
                              day=min(issued.day, monthrange(issued.year + 1, issued.month)[1]))
    if today > deadline or case.get("cert_within_12_months") is False:
        return "ineligible"
    if check.get("previous_review") is True and check.get("history_source"):
        return "ineligible"
    if check.get("previous_review") is not False or not check.get("history_source"):
        return "unknown"
    return "eligible"


def _plan_course_allowed(plan, course):
    entries = plan.get("domestic_course_titles") or {}
    entry = entries.get(course, {}) if isinstance(entries, dict) else {}
    if not isinstance(entry, dict):
        entry = {}
    if entry.get("domestic_eligible") is False or entry.get("offered") is False:
        return False
    if plan.get("student_scope") == "mixed" and (
        entry.get("domestic_eligible") is not True or not entry.get("scope_locator")
    ):
        return False
    return not re.search(r"停开|暂停|不再开设|\bsuspend(?:ed)?\b|\bdiscontinued\b",
                         str(entry.get("excerpt") or ""), re.IGNORECASE)


def _reviewed_plan(ev, require_student_scope=False):
    if ev.get("access") not in {"original", "verified_copy"}:
        return False
    if ev["access"] == "verified_copy" and not ev.get("original_source"):
        return False
    applicability = str(ev.get("applicability") or "").strip()
    scope = ev.get("student_scope")
    if require_student_scope or scope is not None:
        if scope not in {"domestic_students", "mixed"} or not ev.get("student_scope_locator"):
            return False
    if scope != "mixed" and re.search(
        r"留学生(?:版|方案|项目)|(?:级|·|[（(])留学生|(?:面向|针对|适用于|限)外国(?:籍)?学生|international students? only",
        applicability, re.IGNORECASE,
    ):
        return False
    if re.search(r"待核|未核实|未确认|无法确认|不能确认|仍待确认|适用性未知|仅作参考|仅作线索", applicability):
        return False
    return all(ev.get(k) for k in ("source", "excerpt", "locator", "year_or_version", "applicability"))


AWARD_CLAIM = re.compile(
    r"(?P<year>20[0-9]{2})\s*年(?:\s*[0-9]{1,2}\s*月(?:\s*[0-9]{1,2}\s*日)?)?"
    r"[^。；，,\n]{0,100}?(?:获(?:得)?|取得|授予|获颁)[^。；，,\n]{0,70}?学位"
)


def validate_award_claims(case, text):
    """Guard explicit Chinese award-year claims; semantic review still covers other wording."""
    evidence = _evidence_index(case)
    item = evidence.get(str((case.get("applicant") or {}).get("award_evidence_id") or ""), {})
    awarded = _iso_date(item.get("awarded_on"))
    supported = (awarded and item.get("type") in CERT_TYPES | TRANSCRIPT_TYPES | {"degree_certificate", "award_record"}
                 and item.get("status") == "verified" and item.get("locator") and item.get("source")
                 and item.get("excerpt") and str(awarded.year) in item["excerpt"])
    return [f"award_fact: 学位授予年份 {m['year']} 无相应原文依据，省略或补核"
            for m in AWARD_CLAIM.finditer(text or "") if not supported or int(m["year"]) != awarded.year]


def _confirmation_recorded(node):
    text = str(node.get("user_reply") or "").strip()
    return node.get("confirmed") is True and bool(text and node.get("at")
        and node.get("request_ref") and node.get("reply_ref")
        and node["request_ref"] != node["reply_ref"])


def course_key(row):
    return str(row.get("code") or row.get("title_en") or row.get("title") or row.get("title_zh") or "").strip()


def _cell_filled(value) -> bool:
    return str(value or "").strip() not in DASH


def count_bilateral_domestic_rows(case: dict) -> int:
    """Count course/module rows where both domestic columns have content (not —)."""
    n = 0
    for row in case.get("mappings") or []:
        if isinstance(row, dict) and _cell_filled(row.get("domestic_0")) and _cell_filled(row.get("domestic_1")):
            n += 1
    for mod in case.get("modules") or []:
        if isinstance(mod, dict) and _cell_filled(mod.get("domestic_0")) and _cell_filled(mod.get("domestic_1")):
            n += 1
    return n


def display_courses(case):
    """Source order, one record per source identity; mapping supplements never hide records."""
    mappings = case.get("mappings") or []
    by_key = {course_key(m): m for m in mappings if course_key(m)}
    result, seen = [], set()
    for original in case.get("courses") or mappings:
        key = course_key(original)
        if key and key in seen:
            continue
        row = dict(original)
        row.update(by_key.get(key, {}))
        result.append(row)
        seen.add(key)
    for row in mappings:
        if course_key(row) not in seen:
            result.append(row)
            seen.add(course_key(row))
    return result


def _supports_domestic_course_quote(plan, course, quote):
    """Bind a teaching excerpt to the selected course, not an entire programme PDF."""
    titles = plan.get("domestic_courses") or []
    if not isinstance(titles, list) or course not in titles or not quote:
        return False
    source_excerpt = str(plan.get("excerpt") or "")
    if quote not in source_excerpt or quote in course:
        return False
    # A list of programme offerings proves neither this course's syllabus nor its topics.
    normalize = lambda text: re.sub(r"[\s《》「」『』（）()]+", "", str(text))
    known = {normalize(title) for title in titles}
    items = [normalize(item) for item in re.split(r"[、，,；;\n]+", quote) if item.strip()]
    if items and all(item in known for item in items):
        return False
    scoped = plan.get("domestic_course_excerpts")
    if scoped is None and len(set(titles)) == 1:
        # Legacy evidence for a single known course can already be course-scoped.
        return True
    item = scoped.get(course, {}) if isinstance(scoped, dict) else {}
    if not isinstance(item, dict):
        return False
    excerpt = str(item.get("excerpt") or "").strip()
    return bool(str(item.get("locator") or "").strip() and excerpt and
                excerpt in source_excerpt and quote in excerpt)


def verified_domestic_course_entry(plan, course):
    """Locate the exact course/title code in a verified programme excerpt."""
    entries = plan.get("domestic_course_titles") or {}
    entry = entries.get(course) if isinstance(entries, dict) else None
    if not isinstance(entry, dict):
        return None
    quote = str(entry.get("excerpt") or "").strip()
    code = str(entry.get("code") or "").strip()
    if not (course and quote and course in quote and quote in str(plan.get("excerpt") or "")
            and str(entry.get("locator") or "").strip() and (not code or code in quote)):
        return None
    result = dict(entry)
    result.pop("credits", None)
    # Exact course row + its original header, not a number picked out of hours or codes.
    header = str(entry.get("credit_header") or "").strip()
    if header and header in str(plan.get("excerpt") or ""):
        split = lambda line: [c.strip() for c in line.strip().strip("|").split("|")]
        columns, values = split(header), split(quote)
        credit_cols = [i for i, h in enumerate(columns) if h in {"学分", "Credits", "credits"}]
        if len(columns) == len(values) and len(credit_cols) == 1:
            number = values[credit_cols[0]]
            if (re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", number) and
                    str(entry.get("credits", "")).strip() == number and credit_cols[0] != 0):
                result["credits"] = number
    return result


def is_thesis_record(row):
    """Recognise thesis records without mistaking thesis methods or project courses for theses."""
    record = str(row.get("record_kind") or "").strip().casefold()
    if record in {"dissertation", "thesis", "degree_thesis", "学位论文"}:
        return True
    titles = (row.get("title_en"), row.get("title"), row.get("title_zh"))
    return any(re.fullmatch(
        r"(?:(?:master.?s|doctoral|undergraduate|degree)\s+)?(?:dissertation|thesis)(?:\s*\([^)]*\))?|"
        r"(?:本科|学士|硕士|博士|研究生)?(?:毕业|学位)论文",
        str(title or "").strip(), re.I) for title in titles)


def _session_key(value):
    """Accept comparable academic years, not a retrieval/publication date."""
    m = re.search(r"(?<!\d)(20\d{2})\s*(?:年\s*)?[/\-–—至]\s*(?:20)?(\d{2})(?!\d)", str(value or ""))
    if not m:
        return ""
    first, end = int(m[1]), int(m[2])
    return str(first) if (first + 1) % 100 == end else ""


def _source_course_content(case, row, by_id, original=None):
    if original is None:
        original = next((c for c in case.get("courses") or []
                         if isinstance(c, dict) and course_key(c) == course_key(row)), {})
    refs = [by_id.get(str(eid), {}) for eid in row.get("evidence_ids") or []]
    verified = [e for e in refs if e.get("status") == "verified" and e.get("source")]
    descriptions = [e for e in verified if e.get("type") in FOREIGN_CONTENT_TYPES
                    and e.get("role") == "course_content" and e.get("excerpt") and e.get("locator")]
    transfer = (original.get("transfer") or original.get("is_transfer")
                or row.get("record_kind") in {"transfer", "block_credit"}
                or any(word in str(row.get("mode", "")).lower()
                       for word in ("转学分", "打包", "rpl", "transfer", "抵免")))
    if transfer:
        proven = {e.get("source_course") for e in verified
                  if e.get("role") == "prior_study_record" and e.get("source_course")
                  and e.get("type") in TRANSCRIPT_TYPES | {"transfer_detail"}
                  and e.get("locator") and e.get("excerpt")}
        return any(e.get("source_course") in proven for e in descriptions), "rpl_content"
    # Use the original record's session. A mapping's claimed year cannot override it.
    raw_session = original.get("academic_session") or row.get("academic_session")
    session = _session_key(raw_session)
    code = str(row.get("code") or "")
    matches = [e for e in descriptions if
               (code and str(e.get("course_code") or "") == code) or
               (not code and e.get("course_name") == course_key(row) and course_key(row))]
    if not matches:
        return False, "course_content"
    if raw_session and not any(
        session and session == _session_key(e.get("academic_session") or e.get("year_or_version"))
        for e in matches
    ):
        return False, "course_content_year"
    return True, ""


def course_evidence_gaps(case):
    """Group real taught-row gaps; not intended for outward-facing applicant prose."""
    index = _evidence_index(case)
    originals = {course_key(c): c for c in case.get("courses") or []
                 if isinstance(c, dict) and course_key(c)}
    groups = {}
    for r in display_courses(case):
        original = originals.get(course_key(r), {})
        if (is_thesis_record(original) or is_thesis_record(r)
                or str(original.get("category") or r.get("category") or "").strip() in {"通识", "通识课", "通识教育"}
                or (original.get("record_kind") or r.get("record_kind")) == "block_credit"):
            continue
        ok, reason = _source_course_content(case, r, index, original)
        key = reason if not ok else ("summary_missing" if not str(r.get("desc") or "").strip() else "")
        if key:
            groups.setdefault(key, []).append(course_key(r))
    return groups


def supported_columns(case, row, by_id=None):
    """Return publishable cells and specific reasons for rejected cells."""
    by_id = _evidence_index(case) if by_id is None else by_id
    cells = {}
    problems = []
    code = str(row.get("code") or "")
    original = next((c for c in case.get("courses") or []
                     if isinstance(c, dict) and course_key(c) == course_key(row)), {})
    if (is_thesis_record(original) or is_thesis_record(row)) and mapping_effective_domestics(row):
        return {}, [f"research_component: 学位论文仅作培养环节，保留原记录和学分，不计课程对应 ({code})"]
    foreign_ok, foreign_reason = _source_course_content(case, row, by_id, original)
    for key, value in mapping_effective_domestics(row):
        idx = re.search(r"\d+", key).group()
        decisions = row.get("column_reviews") or {}
        decision = decisions.get(idx, decisions.get(int(idx), {}))
        school = _domestic_school_name(case, key)
        dom_ids = row.get("domestic_evidence_ids") or {}
        ids = dom_ids.get(idx, dom_ids.get(int(idx), []))
        plans = [by_id.get(str(eid), {}) for eid in ids]
        if not foreign_ok:
            reason = {
                "rpl_content": "rpl_content: 缺原校实修明细及同课课描",
                "course_content_year": "course_content_year: 原校课描未核实适用实际修读学年",
                "course_content": "course_content: 缺该课可定位的课描",
            }[foreign_reason]
        elif (row.get("strength") not in {"强", "中"} or decision.get("strength") not in {"强", "中"}
              or decision.get("kind") != "course" or not decision.get("overlap")):
            reason = "column_review: 缺课程级主题比较，环节及方向另记"
        else:
            relevant = [e for e in plans if e.get("type") in DOMESTIC_PLAN_TYPES
                        and e.get("status") == "verified" and _reviewed_plan(e, str(case.get("schema_version") or "") == "3")
                        and _plan_course_allowed(e, value) and school
                        and _plan_covers_school(e, key=key, school=school, require_attribution=True)]
            if not relevant:
                reason = "plan_scope: 缺该校实际核查过的适用方案原文或可靠副本"
            elif decision.get("basis") == "official_title":
                if any(verified_domestic_course_entry(e, value) for e in relevant):
                    cells[int(idx)] = value
                    continue
                reason = "domestic_title: 缺可定位的同校正式课表课名记录"
            elif any(e.get("role") == "course_content" and _supports_domestic_course_quote(
                    e, value, str(decision.get("domestic_quote") or "").strip()) for e in relevant):
                cells[int(idx)] = value
                continue
            else:
                reason = "domestic_content: 国内逐课内容依据缺失，课程名称或课号不足"
        problems.append(f"{reason} ({code} {key})")
    return cells, problems


COMPARISON_RESULT = re.compile(r"相似|相近|接近|相同|一致|重合|共同|可比|相关性|可找到|可对应|有对应|匹配度|相当|相仿|共通|未能核实|不足以判断|证据不足|无法判断|不能判断|尚不能确认|不宜认定|不具可比性")

STATEMENT_HEADINGS = ("一、项目学科归属", "二、学习经历与主要内容", "三、与国内培养方案的对照")


def statement_structure_issues(case):
    """Check required section structure and references; compare thematic claims semantically too."""
    if str(case.get("schema_version") or "") != "3":
        return []
    statement = str(case.get("personal_statement") or "")
    headings = re.compile(r"(?m)^\s*(" + "|".join(map(re.escape, STATEMENT_HEADINGS)) + r")\s*[。．:：]?[ \t]*")
    matches = list(headings.finditer(statement))
    if tuple(m[1] for m in matches) != STATEMENT_HEADINGS:
        return ["statement_structure: 三段标题必须各出现一次、顺序正确；退回重写 personal_statement"]
    sections = [statement[m.end():matches[i+1].start() if i+1 < len(matches) else len(statement)].strip()
                for i, m in enumerate(matches)]
    sections[2] = re.split(r"(?:\n\s*|(?<=[。！？；]))恳请|\n\s*此致", sections[2], maxsplit=1)[0].strip()
    if any(not re.search(r"[\u4e00-\u9fffA-Za-z]", body) for body in sections):
        return ["statement_structure: 个人陈述三段都必须有正文"]
    index = _evidence_index(case)
    topics = {}
    for row in case.get("mappings") or []:
        if isinstance(row, dict):
            for n, title in supported_columns(case, row, index)[0].items():
                topics.setdefault(n, set()).add(title)
    if normalize_level(case.get("degree_level")) == "博士":
        for row in case.get("modules") or []:
            if isinstance(row, dict):
                for n in range(2):
                    value = str(row.get(f"domestic_{n}") or "").strip()
                    if _cell_filled(value):
                        topics.setdefault(n, set()).add(value)
    errs = []
    clauses = re.split(r"[。！？；\n]+", sections[2])
    for n, school in enumerate(case.get("domestic") or []):
        if n not in topics or not isinstance(school, dict):
            continue
        name = str(school.get("name") or "").strip()
        programme = str(school.get("statement_programme") or "").strip()
        if not programme:
            errs.append(f"statement_programme: {name} 缺官方培养方案中的具体专业或方向名称")
            continue
        if not any(name and name in clause and programme in clause for clause in clauses):
            errs.append(f"statement_anchor: 第三段须写明 {name} 和官方专业或方向 {programme}")
    if topics and not COMPARISON_RESULT.search(sections[2]):
        errs.append("statement_comparison: 第三段须据已核对照概括相似程度，不必逐门列课程")
    return errs


def goal_output_issues(case):
    """Schema 3 complete-style Word must not silently omit the comparison."""
    if str(case.get("schema_version") or "") != "3":
        return []
    rows = case.get("goal_comparison") or []
    labels = [str(r[0]).strip() for r in rows if isinstance(r, (list, tuple)) and r]
    missing = [label for label in REQUIRED_GOAL_LABELS if labels.count(label) != 1]
    issues = ["goal_comparison: 六项须各有一行，缺失或重复：" + "、".join(missing)] if missing else []
    summary = str(case.get("goal_summary") or "").strip()
    if not summary:
        issues.append("goal_comparison: 缺表后有据结语")
    else:
        sentences = [s.strip() for s in re.split(r"[。！？\n]+", summary) if s.strip()]
        if not sentences or not COMPARISON_RESULT.search(sentences[-1]):
            issues.append("goal_conclusion: 表后最后一句须明确说明有据的相似程度或证据边界")
    return issues


def taught_school_coverage(case: dict) -> tuple[int, tuple[int, int]]:
    """Deduplicate original taught courses and count only independently verified cells."""
    originals = {}
    for row in case.get("courses") or []:
        if not isinstance(row, dict):
            continue
        key = course_key(row)
        if key and key not in originals:
            originals[key] = row
    eligible = {k for k, r in originals.items()
                if not is_thesis_record(r)
                and str(r.get("category") or "").strip() not in {"通识", "通识课", "通识教育"}
                and r.get("record_kind") != "block_credit"}
    hits = (set(), set())
    index = _evidence_index(case)
    for row in case.get("mappings") or []:
        if not isinstance(row, dict):
            continue
        key = course_key(row)
        if key not in eligible or is_thesis_record(row):
            continue
        if (str(row.get("category") or "").strip() in {"通识", "通识课", "通识教育"}
                or row.get("record_kind") == "block_credit"):
            continue
        cells, _ = supported_columns(case, row, index)
        for i in (0, 1):
            if i in cells:
                hits[i].add(key)
    return len(eligible), (len(hits[0]), len(hits[1]))


def compute_target_fingerprint(case: dict) -> str:
    """确认点 A：目标 + 诉求（用途）。不含校验用途 purpose∈{data,draft,final}。"""
    req = case.get("request") or {}
    level = normalize_level(case.get("degree_level", ""))
    app_purpose = str(
        req.get("purpose")
        or req.get("application_purpose")
        or case.get("application_purpose")
        or ""
    ).strip()
    # 兼容历史：顶层 purpose 若不是闸门词则视为申请用途
    top_p = str(case.get("purpose") or "").strip()
    if not app_purpose and top_p and top_p.lower() not in {"data", "draft", "final"}:
        app_purpose = top_p
    payload = {
        "level": level,
        "code": str(req.get("discipline_code") or "").strip(),
        "discipline": str(req.get("discipline") or "").strip(),
        "target": str(req.get("target_major") or "").strip(),
        "degree_type": str(req.get("degree_type") or "").strip(),
        "cross": bool(req.get("cross_faculty") or case.get("cross_faculty")),
        "app_purpose": app_purpose,
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def compute_package_fingerprint(case: dict) -> str:
    """确认点 B：绑定当前目标指纹 + 高校/映射/学分口径/短学制/风险。"""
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
                "version": str(d.get("version") or d.get("year_or_version") or "").strip(),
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
                "reviews": m.get("column_reviews"),
                "refs": m.get("evidence_ids"),
                "domestic_refs": m.get("domestic_evidence_ids"),
                "record_kind": m.get("record_kind"),
                "mode": m.get("mode"),
            }
        )
    for row, original in zip(maps, case.get("mappings") or []):
        if not row["code"]:
            row["source_name"] = course_key(original)
    n, mcount = compute_nm(case)
    # 关键证据（课描/方案/目录）状态与内容摘要变更使 B 失效（V24-03）；不含普通路径别名无关项
    crit_ev = []
    for e in case.get("evidence") or []:
        if not isinstance(e, dict):
            continue
        crit_ev.append(dict(e))
    crit_ev.sort(key=lambda x: str(x.get("id", "")))
    payload = {
        "target_fp": compute_target_fingerprint(case),
        "domestic": domestic,
        "maps": maps,
        "transfer": str(case.get("transfer_credit_ratio") or case.get("transfer_credit_ratio_value") or ""),
        "short": case.get("short_program") or {},
        "nm": [n, mcount],
        "credit_sum": case.get("credit_sum"),
        "credit_required": case.get("credit_required"),
        "crit_ev": crit_ev,
        "eligibility": case.get("eligibility"),
        "cert_date": (case.get("applicant") or {}).get("cert_date"),
        "courses": case.get("courses"),
    }
    if case.get("modules"):
        payload["modules"] = case["modules"]
    risk_flags = case.get("risk_flags") or case.get("risks")
    if risk_flags:
        payload["risk_flags"] = risk_flags
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _evidence_has_source(ev: dict) -> bool:
    return bool(str(ev.get("source") or "").strip())


def _evidence_locatable(ev: dict) -> bool:
    """年份单独不足；须有 locator 或摘录（V24-02）。"""
    return bool(str(ev.get("locator") or "").strip() or str(ev.get("excerpt") or "").strip())


CATALOGUE_TYPES = {
    "catalogue",
    "catalogue_entry",
    "moe_catalogue",
    "目录",
    "学科目录",
    "official_catalogue",
}

# 完整材料包必需角色（full 任务；可用 role 或名称/路径关键词推断）
PACKAGE_REQUIRED_ROLES = ("review_reason", "statement", "submit_guide")


def _infer_delivery_role(item: dict) -> str:
    role = str(item.get("role") or "").strip().lower()
    if role:
        return role
    blob = f"{item.get('name') or ''} {item.get('path') or ''}"
    if any(k in blob for k in ("复核理由", "review_reason", "理由.txt")):
        return "review_reason"
    if any(k in blob for k in ("个人陈述", "陈述", "statement", ".docx")):
        return "statement"
    if any(k in blob for k in ("提交说明", "上传", "submit", "清单")):
        return "submit_guide"
    return ""


def resolve_delivery_path(path: str, base_dir=None):
    """统一相对/绝对路径；避免 base 已是「复核材料」时再拼接同名前缀。"""
    from pathlib import Path

    p = Path(str(path))
    if p.is_absolute():
        return p
    base = Path(base_dir) if base_dir else Path(".")
    parts = p.parts
    if parts and parts[0] == "复核材料" and base.name == "复核材料":
        p = Path(*parts[1:]) if len(parts) > 1 else Path(".")
    return (base / p).resolve() if base.exists() else (base / p)


def _domestic_school_name(case: dict, key: str) -> str:
    domestic = [d for d in (case.get("domestic") or []) if isinstance(d, dict)]
    m = re.fullmatch(r"domestic_(\d+)", key) or re.fullmatch(r"domestic\[(\d+)\]", key)
    if not m:
        return ""
    idx = int(m.group(1))
    if 0 <= idx < len(domestic):
        return str(domestic[idx].get("name") or "").strip()
    return ""


def _plan_covers_school(ev: dict, *, key: str, school: str, require_attribution: bool) -> bool:
    """培养方案证据是否归属到指定国内列。显式学校冲突时 covers 不得覆盖（V24-02）。"""
    ev_school = str(ev.get("school") or ev.get("university") or "").strip()
    if school and ev_school:
        school_ok = ev_school == school or school in ev_school or ev_school in school
        if not school_ok:
            return False
    covers = ev.get("covers") or []
    idx = key.replace("domestic_", "").replace("domestic[", "").replace("]", "")
    cover_hit = (
        key in covers
        or key.replace("domestic_", "domestic[") in covers
        or f"domestic_{idx}" in covers
        or f"domestic[{idx}]" in covers
    )
    if cover_hit:
        return True
    if school and ev_school:
        return True
    if require_attribution:
        return False
    return not ev_school or not school


STATEMENT_TEST_MARKERS = re.compile(
    r"合成(?:测试|样本|用例|修读记录)|测试(?:样本|用例|编号|身份)|"
    r"模拟(?:认证|修读记录)|\b(?:DEMO-Q\d+|TEST-Q\d+|CSCSE-TEST-)", re.I
)


def personal_statement_test_issues(case: dict) -> list[str]:
    if STATEMENT_TEST_MARKERS.search(str(case.get("personal_statement") or "")):
        return ["statement_process_leak: 个人陈述不得含测试身份、样本编号或模拟认证说明。"
                "测试标识留在封面和过程资料，重生成正文后再输出 Word。"]
    return []


def validate_case(
    case: dict,
    *,
    allowed_codes: Iterable[str] | None = None,
    use_test_catalogue_whitelist: bool = False,
    purpose: str = "data",
) -> list[str]:
    purpose = (purpose or "data").strip().lower()
    if purpose not in {"data", "prepare", "final", "draft"}:
        purpose = "data"  # 兼容旧案例把申请用途传入此参数；CLI 阶段使用 choices 限定
    formal = purpose in {"prepare", "final"}

    errs: list[str] = personal_statement_test_issues(case)
    level = normalize_level(case.get("degree_level", ""))
    if level not in {"本科", "硕士", "博士"}:
        errs.append("degree_level: missing or invalid")

    if not (case.get("catalogue_source") or "").strip():
        errs.append("catalogue_source: empty (第2步禁止无来源写代码)")

    if case.get("cert_within_12_months") is False:
        errs.append("window_12m: 超过12个月，暂停常规正式交付，按留服当前官方说明处理")

    delivery = str(case.get("delivery_status") or "").strip()
    if delivery and delivery not in VALID_DELIVERY:
        errs.append(f"delivery_status: 非法值 {delivery!r}（允许：{'/'.join(sorted(VALID_DELIVERY))}）")

    blocked = (case.get("execution") or {}).get("blocked_by") or []
    if formal and blocked:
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
        if strength in {"强", "中"} and not cells and purpose in {"prepare", "final", "data"}:
            # 强/中却无有效国内列：正式口径下不应计 M；final 时直接失败
            if formal:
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
        if formal or delivery == "已完成" or case.get("enforce_cross_faculty_confirm"):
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
            if formal or delivery == "已完成":
                errs.append("confirmations: target 已确认但缺少绑定 fingerprint（须重做确认点 A）")
        elif bound != live_target_fp:
            errs.append("confirmations: target 确认指纹与当前目标不一致（目标已变更，须重做确认点 A）")
    if purpose != "prepare" and pkg_node.get("confirmed"):
        bound = str(pkg_node.get("fingerprint") or "").strip()
        if not bound:
            if formal or delivery == "已完成":
                errs.append("confirmations: package_risk 已确认但缺少绑定 fingerprint（须重做确认点 B）")
        elif bound != live_pkg_fp:
            errs.append("confirmations: package_risk 确认指纹与当前材料方案不一致（须重做确认点 B）")

    need_gate = formal or delivery == "已完成"
    # 单项标签不得豁免完整 Word 正式闸门（V22-01 / V25-02）；仅 purpose=draft 可放宽
    full_final = formal or (
        delivery == "已完成" and purpose != "draft"
    )
    if full_final and case.get("synthetic_fixture") is True:
        errs.append("synthetic_fixture: 合成测试输入只允许带「合成测试、不可提交」标识的草稿")
    if need_gate:
        status = eligibility_status(case)
        if status != "eligible":
            errs.append(f"eligibility: {status}；核对认证结果出具日、申请历史及适用官方政策，暂停相关终稿")
    if need_gate and full_final:
        if purpose != "prepare" and target_node.get("reply_ref") and target_node.get("reply_ref") == pkg_node.get("reply_ref"):
            errs.append("confirmations: A 与 B 必须分别取得当前方案的用户答复")
        for key in (("target",) if purpose == "prepare" else ("target", "package_risk")):
            node = conf.get(key) or {}
            if not _confirmation_recorded(node):
                errs.append(f"confirmations: {key} 缺明确用户原话、时间或提问/答复定位")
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

        # verified 关键证据须有来源；课描/方案类还须可定位（locator/excerpt/版本）
        for e in ev_list:
            if (e.get("status") or "").strip() != "verified":
                continue
            eid = str(e.get("id") or "").strip()
            et = (e.get("type") or "").strip()
            if not _evidence_has_source(e):
                errs.append(f"evidence: verified 证据缺少 source（id={eid}）")
            if et in DOMESTIC_PLAN_TYPES and not _reviewed_plan(e, str(case.get("schema_version") or "") == "3"):
                errs.append(f"plan_scope: verified 方案须记录查阅范围、版本、摘录、定位和适用性 id={eid}")
            if et in FOREIGN_CONTENT_TYPES | DOMESTIC_PLAN_TYPES:
                if not _evidence_locatable(e) and formal:
                    errs.append(
                        f"evidence: verified 课描/方案证据缺少 locator/excerpt/版本定位（id={eid}）"
                    )

        # 目录证据：已完成须可追溯条目（catalogue_checked 布尔值不足，V24-02）
        cat_eid = str(case.get("catalogue_evidence_id") or "").strip()
        if cat_eid:
            ev = by_id.get(cat_eid)
            if not ev:
                errs.append(f"evidence_ref: catalogue_evidence_id 不存在 id={cat_eid}")
            else:
                if (ev.get("status") or "").strip() != "verified":
                    errs.append(f"evidence_ref: 目录证据未 verified id={cat_eid}")
                if not _evidence_has_source(ev):
                    errs.append(f"evidence_ref: 目录证据缺少 source id={cat_eid}")
                et = (ev.get("type") or "").strip()
                if et not in CATALOGUE_TYPES:
                    errs.append(
                        f"evidence_ref: 目录证据类型不适用 type={et!r} id={cat_eid}"
                        f"（须为 catalogue/目录 等，不能用成绩单/认证书冒充）"
                    )
                if formal and not _evidence_locatable(ev):
                    errs.append(f"evidence_ref: 目录证据缺少条目定位/摘录 id={cat_eid}")
        elif delivery == "已完成" or formal:
            # V25-02：完整正式 Word 闸门不因 task_type=partial/single 降低；
            # 合法单项分析应走 purpose=data/draft，不得用标签绕过目录证据
            errs.append(
                "evidence: 正式目录结论须 catalogue_evidence_id 指向已核实目录类证据"
                "（仅 catalogue_checked=true 不足）"
            )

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

        domestic_rows = [d for d in (case.get("domestic") or []) if isinstance(d, dict)]
        for m in case.get("mappings") or []:
            if not isinstance(m, dict):
                continue
            strength = (m.get("strength") or "").strip()
            eids = [str(x).strip() for x in (m.get("evidence_ids") or []) if str(x).strip()]
            for eid in eids:
                if eid not in by_id:
                    errs.append(f"evidence_ref: mapping 引用不存在的 evidence id={eid}")
            _, problems = supported_columns(case, m, by_id)
            errs.extend(problems)
            if strength not in {"强", "中"}:
                continue
            if not eids:
                errs.append(
                    f"evidence_ref: 强/中对应缺少 evidence_ids（课号={m.get('code')!r}；evidence_note 不足）"
                )
                continue
            # 国外课描必须本身 verified（不能用成绩单 verified + 未核实课描混过）
            foreign_ok = False
            for eid in eids:
                ev = by_id.get(eid) or {}
                if (ev.get("status") or "").strip() != "verified":
                    continue
                if (ev.get("type") or "").strip() in FOREIGN_CONTENT_TYPES:
                    foreign_ok = True
                    break
            if not foreign_ok:
                errs.append(
                    f"evidence_ref: 强/中缺少已核实国外课描类证据（handbook/syllabus 等须 verified；"
                    f"成绩单不足）课号={m.get('code')!r}"
                )
            # 每所有效国内列：多校时须分列归属，禁止 A 校方案覆盖 B 校
            effective = mapping_effective_domestics(m)
            require_attr = len(effective) > 1 or len(domestic_rows) > 1
            dom_map = m.get("domestic_evidence_ids") or {}
            for key, cell in effective:
                idx = key.replace("domestic_", "").replace("domestic[", "").replace("]", "")
                school = _domestic_school_name(case, key if key.startswith("domestic_") else f"domestic_{idx}")
                specific: list[str] = []
                if isinstance(dom_map, dict):
                    raw_spec = dom_map.get(idx)
                    if raw_spec is None and idx.isdigit():
                        raw_spec = dom_map.get(int(idx))
                    specific = [str(x).strip() for x in (raw_spec or []) if str(x).strip()]
                if require_attr and not specific:
                    errs.append(
                        f"evidence_ref: 多校对照时 {key} 须 domestic_evidence_ids 分列归属"
                        f"（课号={m.get('code')!r}）"
                    )
                    continue
                covered = False
                wrong_school = False
                for eid in specific or eids:
                    ev = by_id.get(eid) or {}
                    if (ev.get("status") or "").strip() != "verified":
                        continue
                    t = (ev.get("type") or "").strip()
                    if t not in DOMESTIC_PLAN_TYPES:
                        continue
                    if specific and eid not in specific:
                        continue
                    ev_school = str(ev.get("school") or ev.get("university") or "").strip()
                    if specific and ev_school and school and not _plan_covers_school(
                        ev, key=key, school=school, require_attribution=True
                    ):
                        wrong_school = True
                        continue
                    if _plan_covers_school(
                        ev, key=key, school=school, require_attribution=bool(specific) or require_attr
                    ):
                        covered = True
                        break
                if not covered:
                    if wrong_school:
                        errs.append(
                            f"evidence_ref: {key} 培养方案证据学校归属不匹配（课号={m.get('code')!r}）"
                        )
                    else:
                        errs.append(
                            f"evidence_ref: 强/中对应 {key} 缺少 verified 培养方案类证据"
                            f"（课号={m.get('code')!r}）"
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
    # 有 courses 时，强/中映射课号必须属于原始清单
    course_rows = case.get("courses")
    if isinstance(course_rows, list) and course_rows:
        n_codes = {
            str(r.get("code") or "").strip()
            for r in course_rows
            if isinstance(r, dict) and str(r.get("code") or "").strip()
        }
        for mp in case.get("mappings") or []:
            if not isinstance(mp, dict):
                continue
            if (mp.get("strength") or "").strip() not in {"强", "中"}:
                continue
            if not mapping_effective_domestics(mp):
                continue
            mc = str(mp.get("code") or "").strip()
            if (mc and mc not in n_codes) or (not mc and course_key(mp) not in {course_key(r) for r in course_rows}):
                errs.append(
                    f"nm: 映射课号 {mc} 不在 courses[] 原始清单中，不得计入有效 M"
                )

    # 短学制字段（确定性部分）
    sp = case.get("short_program")
    if isinstance(sp, dict) and sp:
        kind = str(sp.get("kind") or "").strip()
        if kind and kind not in {"official_short", "early_completion", "unknown"}:
            errs.append(f"short_program: kind 非法 {kind!r}")
        if formal and kind in {"official_short", "early_completion"} and not (
            sp.get("note") or ""
        ).strip():
            errs.append("short_program: 正式生成须注明 short_program.note 依据")

    if level == "博士":
        modules = case.get("modules") or []
        maps = case.get("mappings") or []
        if len(maps) <= 2 and not modules:
            errs.append("phd_shell: 授课很少且无培养环节对照")

    if need_gate:
        errs.extend(statement_structure_issues(case))
        errs.extend(goal_output_issues(case))

    for label in ("personal_statement", "review_reason", "goal_summary", "risk_summary"):
        text = case.get(label) or ""
        if formal and label == "personal_statement" and not str(text).strip():
            errs.append("content: personal_statement 为空，不得正式生成")
        if need_gate and label in {"personal_statement", "review_reason"}:
            errs.extend(validate_award_claims(case, text))
        if text and GRADE_RE.search(text):
            errs.append(f"grades: {label} 含成绩表述")
        if text and BANNED_RE.search(text):
            errs.append(f"banned_words: {label} 含 templates 禁用/过程语表述")
        if formal and text and NO_TRANSFER_DENIAL_RE.search(str(text)):
            errs.append(
                f"transfer: {label} 含「无转学分」类否定句；无转学分则整句不写，有才说明"
            )

    codes = set(allowed_codes) if allowed_codes is not None else set(case.get("allowed_codes") or [])
    has_course_codes = any((m.get("code") or "").strip() for m in (case.get("mappings") or []))
    if codes:
        errs.extend(validate_transcript_codes(case, codes))
    elif formal and has_course_codes:
        # no_course_codes 仅当映射确实无课号；有课号时禁止自报豁免（V22-01）
        errs.append(
            "transcript_setup: 正式生成缺少 allowed_codes/--allowed（课号须来自成绩单/录取原文）"
        )
    elif case.get("require_allowed_codes"):
        errs.append("transcript_setup: 缺少 allowed_codes / --allowed（终稿须提供成绩单课号集合）")

    # 授课型原始清单（V24-04）：禁止无依据自报 mappings_only / research_track 绕过
    courses = case.get("courses")
    has_courses = isinstance(courses, list) and bool(courses)
    maps_list = [m for m in (case.get("mappings") or []) if isinstance(m, dict)]
    taught_codes = any(str(m.get("code") or "").strip() for m in maps_list)
    cb = str(case.get("credit_basis") or "").strip()
    rt = bool(case.get("research_track"))
    modules = case.get("modules") or []
    # V25-02：正式 Word 的授课型 courses[] 闸门与 task_type 解耦；
    # research_track / mappings_only（有 note）例外保留；单项任务用 purpose=data/draft
    if formal and full_final and level in {"本科", "硕士"}:
        if cb == "mappings_only":
            if not str(case.get("credit_basis_note") or "").strip():
                errs.append(
                    "credits: credit_basis=mappings_only 须填写 credit_basis_note 依据，"
                    "不得无故跳过 courses[]"
                )
        elif rt:
            has_research_ev = any(
                (e.get("type") or "").strip() in {"research_proof", "论文", "研究证明", "thesis"}
                and (e.get("status") or "").strip() == "verified"
                for e in (case.get("evidence") or [])
                if isinstance(e, dict)
            )
            if not modules and not has_research_ev:
                errs.append(
                    "credits: research_track 须有 modules 或 verified 研究类证据，不得空壳跳过 courses[]"
                )
            if taught_codes and not has_courses:
                errs.append(
                    "credits: research_track 仍含授课映射课号时须提供 courses[]（或去掉课号映射）"
                )
        elif taught_codes and not has_courses and not modules:
            errs.append(
                "credits: 正式授课型完整流程缺少 courses[] 原始修读清单"
            )
        elif not maps_list and not modules and not rt:
            errs.append(
                "credits: 完整授课型案例缺少 mappings 或培养环节，不得空壳标正式完成"
            )

    if formal:
        applicant = case.get("applicant") or {}
        if str(applicant.get("name_zh") or applicant.get("name_en") or "").strip() in DASH:
            errs.append("content: applicant 姓名缺失；按本人材料填写 name_zh/name_en，未知则保留草稿")
        if str(applicant.get("cert_no") or "").strip() in DASH:
            errs.append("content: applicant.cert_no 缺失；保留材料原有编号或脱敏原值，不得编造")
        for record in case.get("courses") or []:
            if not course_key(record):
                errs.append("courses: 无课号记录须保留原文课程名称，不得编课号")
        for row in display_courses(case):
            desc = str(row.get("desc") or "").strip()
            if not desc:
                errs.append(
                    f"content: 课程 {course_key(row)} 缺教学内容说明（写主题；无国内对应填—，勿写过程语）"
                )
            elif BANNED_RE.search(desc):
                errs.append(f"banned_words: 课程说明含过程语/禁用表述（{course_key(row)}）")
        for module in modules:
            if not module.get("name") or not module.get("desc") or not module.get("source"):
                errs.append("modules: 环节须有 name、desc、source；不得生成空表")
            elif BANNED_RE.search(str(module.get("desc") or "")):
                errs.append(f"banned_words: 环节说明含过程语/禁用表述（{module.get('name')}）")
        if not str(case.get("review_reason") or "").strip():
            errs.append("content: review_reason 为空")
        # 示范 Word：正式完整稿 goal_comparison 必须含锁定的 6 个对比项
        if full_final:
            goal_rows = case.get("goal_comparison") or []
            labels = [
                str(row[0]).strip()
                for row in goal_rows
                if isinstance(row, (list, tuple)) and row
            ]
            missing = [name for name in REQUIRED_GOAL_LABELS if name not in labels]
            if missing:
                errs.append(
                    "goal_comparison: 正式稿须含示范 6 项对比项（开设单位/培养目标/专业方向/"
                    f"学分与学制/核心课程领域/实践与研究环节），缺：{'、'.join(missing)}"
                )
            bad = sorted(FORBIDDEN_GOAL_LABELS.intersection(labels))
            if bad and missing:
                errs.append(
                    "goal_comparison: 勿用「"
                    + "、".join(bad)
                    + "」替代示范对比项；请按 templates 6 项填写"
                )
        # 授课型的最低证据关独立于择校排序；研究型保留既有环节闸门。
        if full_final:
            taught_need_courses = level in {"本科", "硕士"} and not bool(case.get("research_track"))
            if taught_need_courses:
                n_taught, counts = taught_school_coverage(case)
                minimum = 3 if n_taught >= 5 else 2
                names = [_domestic_school_name(case, f"domestic_{i}") for i in (0, 1)]
                if not all(names) or len({re.sub(r"\s+", "", name).casefold() for name in names}) != 2:
                    errs.append("mapping_coverage: 须选两所不同的对照校")
                for i, count in enumerate(counts):
                    if count < minimum:
                        name = names[i] or f"国内第 {i+1} 校"
                        errs.append(f"mapping_coverage: 两校须各有可核课程对应；{name}仅 {count}/{n_taught} 门，本例每校至少 {minimum} 门。换校复查；仍不足则仅出草稿")
            elif count_bilateral_domestic_rows(case) < 1:
                errs.append("mapping_coverage: 两所对照校均无「双侧有内容」的正式对应行；或仅出草稿")
    if full_final and "研究训练" in str(case.get("personal_statement") or ""):
        errs.append("statement_wording: 个人陈述勿写「研究训练」，请根据证据具体写本人完成的学位论文、开题、调研或答辩。")
    if full_final:
        dated_codes = {course_key(row) for row in case.get("courses") or []
                       if isinstance(row, dict) and row.get("academic_session")}
        for reason, keys in course_evidence_gaps(case).items() if dated_codes else ():
            affected = [key for key in keys if key in dated_codes]
            if affected:
                errs.append(f"course_evidence_audit: {reason}（{len(affected)} 门）：{', '.join(affected)}")
    # 文书 N/M 与计算结果一致性（若正文写出 N/M）
    n_stat, m_stat = compute_nm(case)
    for label in ("personal_statement", "review_reason", "risk_summary"):
        text = str(case.get(label) or "")
        if not text:
            continue
        # 匹配「N 门…M 门」类表述中的数字对
        for match in re.finditer(r"(\d+)\s*门[^。；\n]{0,24}?(\d+)\s*门", text):
            tn, tm = int(match.group(1)), int(match.group(2))
            if tn != n_stat or tm != m_stat:
                errs.append(
                    f"nm: {label} 中 N/M={tn}/{tm} 与统计 {n_stat}/{m_stat} 不一致"
                )

    # V24-01：生成前只查 pre；已完成须覆盖完整包角色（Word 合格 ≠ 整包完成）
    # post.present 不作为生成前闸门；已完成时以角色齐全为准，真实文件由 validate_delivery_files 验收
    manifest = case.get("delivery_manifest") or []
    if need_gate and full_final:
        for item in manifest:
            if not isinstance(item, dict):
                continue
            phase = str(item.get("phase") or "post").strip()
            if phase == "pre" and item.get("required") and not item.get("present"):
                errs.append(
                    f"delivery: 缺少生成前置材料 {item.get('name') or item.get('path') or item}"
                )
        if delivery == "已完成":
            if not manifest:
                errs.append(
                    "delivery: 已完成须非空 delivery_manifest（整包验收；单份 Word 合格不足）"
                )
            else:
                roles = {
                    _infer_delivery_role(i)
                    for i in manifest
                    if isinstance(i, dict)
                    and i.get("required")
                    and str(i.get("phase") or "post").strip() == "post"
                }
                missing = [r for r in PACKAGE_REQUIRED_ROLES if r not in roles]
                if missing:
                    errs.append(
                        "delivery: 完整材料包缺少必需项 "
                        f"{missing}（须含复核理由/个人陈述Word/提交说明；仅 Word 不足）"
                    )

    return errs


def compute_credit_stats(case: dict) -> dict:
    import math

    rows = case.get("courses")
    if not isinstance(rows, list) or not rows:
        return {}
    groups: dict[str, list[dict]] = {}
    for r in rows:
        if not isinstance(r, dict) or r.get("skip_credit"):
            continue
        code = str(r.get("code") or "").strip()
        rep = str(r.get("repeat_of") or "").strip()
        gid = rep or course_key(r) or f"row_{id(r)}"
        if rep:
            gid = rep
        groups.setdefault(gid, []).append(r)

    total = 0.0
    transfer = 0.0
    counted = 0
    for gid, items in groups.items():
        parsed: list[tuple[float, bool, object]] = []
        for r in items:
            raw = r.get("credits", r.get("uoc"))
            if raw is None or raw == "":
                continue
            if isinstance(raw, str) and raw.strip().lower() in {
                "nan",
                "inf",
                "+inf",
                "-inf",
                "infinity",
                "+infinity",
                "-infinity",
                ".nan",
                ".inf",
            }:
                return {"error": f"非法学分数值 {raw!r}（须为有限非负数；code={r.get('code')!r}）"}
            try:
                val = float(raw)
            except (TypeError, ValueError):
                return {"error": f"无法解析学分数值 {raw!r}（code={r.get('code')!r}）"}
            if not math.isfinite(val) or val < 0:
                return {"error": f"非法学分数值 {raw!r}（须为有限非负数；code={r.get('code')!r}）"}
            parsed.append((val, bool(r.get("transfer") or r.get("is_transfer")), raw))
        if not parsed:
            return {"error": f"课程组 {gid!r} 缺少可解析学分"}
        vals = {p[0] for p in parsed}
        if len(vals) > 1:
            return {
                "error": f"课程组 {gid!r} 学分冲突 {sorted(vals)}（须核实重修/抵免口径，勿默取首条）"
            }
        val = parsed[0][0]
        is_transfer = any(p[1] for p in parsed)
        total += val
        counted += 1
        if is_transfer:
            transfer += val
    if counted == 0:
        return {}
    ratio = (transfer / total) if total else None
    return {"sum": total, "transfer_sum": transfer, "transfer_ratio": ratio}


def compute_nm(case: dict) -> tuple[int, int]:
    originals = case.get("courses") or case.get("mappings") or []
    keys = {course_key(row) for row in originals if course_key(row)}
    matched = {course_key(row) for row in case.get("mappings") or []
               if course_key(row) in keys and row.get("strength") in {"强", "中"}
               and supported_columns(case, row)[0]}
    return len(keys), len(matched)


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
    """Post-generation / package check: required post paths must be real non-empty files.
    以真实文件为准，不信任 present 自报（V24-01）。
    """
    from pathlib import Path

    errs: list[str] = []
    base = Path(base_dir) if base_dir else Path(".")
    role_paths = {}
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
        p = resolve_delivery_path(str(path), base)
        role = _infer_delivery_role(item)
        if role in PACKAGE_REQUIRED_ROLES:
            resolved = p.resolve()
            if resolved in role_paths and role_paths[resolved] != role:
                errs.append("delivery: 不同必需角色不得复用同一文件")
            role_paths[resolved] = role
            if role == "statement" and p.suffix.lower() != ".docx":
                errs.append("delivery: statement 须为实际可读 Word 文件")
            elif role in {"review_reason", "submit_guide"} and p.suffix.lower() not in {".txt", ".md"}:
                errs.append(f"delivery: {role} 须为可读文本文件")
        exists = p.exists()
        if item.get("present") and not exists:
            errs.append(f"delivery: present=true 但文件不存在 {p}")
        if not exists:
            errs.append(f"delivery: 必需文件不存在 {p}")
            continue
        if p.is_dir():
            errs.append(f"delivery: 路径是目录而非文件 {p}")
            continue
        if p.is_file() and p.stat().st_size == 0:
            errs.append(f"delivery: 文件为空 {p}")
            continue
        if str(p).endswith(".docx"):
            try:
                text = extract_docx_text(p)
                errs.extend(validate_award_claims(case, text))
                errs.extend(validate_generated_text(text))
                if not (text or "").strip():
                    errs.append(f"delivery: Word 无可读正文 {p}")
            except Exception as e:  # noqa: BLE001
                errs.append(f"delivery: 文件不可读 {p}: {e}")
        if str(p).endswith(".txt"):
            try:
                raw = p.read_text(encoding="utf-8")
                errs.extend(validate_award_claims(case, raw))
                errs.extend(validate_generated_text(raw))
                if not raw.strip():
                    errs.append(f"delivery: TXT 为空 {p}")
            except Exception as e:  # noqa: BLE001
                errs.append(f"delivery: TXT 不可读 {p}: {e}")
    roles = {_infer_delivery_role(i) for i in case.get("delivery_manifest") or []
             if isinstance(i, dict) and i.get("required") and i.get("phase", "post") == "post"}
    missing = [role for role in PACKAGE_REQUIRED_ROLES if role not in roles]
    if missing:
        errs.append(f"delivery: 整包角色不完整，缺少 {missing}")
    for item in case.get("attachments") or []:
        if isinstance(item, dict) and item.get("required"):
            file = resolve_delivery_path(str(item.get("path") or ""), base)
            if not item.get("path") or not file.is_file() or not file.stat().st_size:
                errs.append(f"delivery: 必需附件未取得 {item.get('name') or item.get('path')}")
    return errs
