"""Regression tests for the actual E01/E06 failure modes and supported exceptions."""
import copy
from datetime import date
from pathlib import Path
import unittest

import yaml
from case_validate import compute_credit_stats, compute_nm, compute_package_fingerprint, eligibility_status, supported_columns, validate_award_claims, validate_case

ROOT = Path(__file__).resolve().parents[2]


class ReleaseRules(unittest.TestCase):
    def setUp(self):
        self.case = yaml.safe_load(next((ROOT / "scripts/tests/fixtures").glob("24_*.yaml")).read_text())
        self.row = self.case["mappings"][0]

    def test_frozen_runs(self):
        for run in ("E01", "E06"):
            path = next((ROOT / "docs/v2/evals/agent-results/runs/artifacts").glob(run + "-C*/02*/case.yaml"))
            case = yaml.safe_load(path.read_text())
            self.assertEqual(eligibility_status(case), "unknown")
            self.assertFalse(supported_columns(case, case["mappings"][0])[0])
            self.assertIn("eligibility: unknown", " ".join(validate_case(case, purpose="final")))

    def test_one_supported_school_and_one_weak(self):
        self.row["column_reviews"]["1"]["strength"] = "弱"
        cells, errors = supported_columns(self.case, self.row)
        self.assertEqual(set(cells), {0})
        self.assertIn("column_review", errors[0])
        self.assertEqual(compute_nm(self.case), (3, 2))
        self.assertIn("column_review", " ".join(validate_case(self.case, purpose="final")))

    def test_components_and_background(self):
        for review in self.row["column_reviews"].values():
            review["kind"] = "component"
        self.assertFalse(supported_columns(self.case, self.row)[0])
        self.assertEqual(compute_nm(self.case), (3, 1))

    def test_transfer_needs_matching_original_study_and_syllabus(self):
        self.case["courses"][0]["transfer"] = True
        before = compute_credit_stats(self.case)
        self.assertIn("rpl_content", supported_columns(self.case, self.row)[1][0])
        desc = next(e for e in self.case["evidence"] if e["id"] == "E03")
        desc.update(role="policy", source_course="原校/统计学")
        detail = dict(id="PRIOR", type="transfer_detail", role="prior_study_record", status="verified",
                      source="prior.txt", locator="项目2", excerpt="统计学", source_course="原校/统计学")
        self.case["evidence"].append(detail)
        self.row["evidence_ids"].append("PRIOR")
        self.assertFalse(supported_columns(self.case, self.row)[0])
        desc["role"] = "course_content"
        self.assertEqual(len(supported_columns(self.case, self.row)[0]), 2)
        self.assertEqual(compute_credit_stats(self.case), before)
        detail["source_course"] = "原校/其他课"
        self.assertFalse(supported_columns(self.case, self.row)[0])

    def test_source_access(self):
        for ev in self.case["evidence"]:
            if ev.get("type") == "domestic_plan":
                ev["access"] = "index"
        self.assertIn("plan_scope", supported_columns(self.case, self.row)[1][0])
        self.assertEqual(compute_nm(self.case), (3, 0))
        ev = next(e for e in self.case["evidence"] if e["id"] == "E10")
        ev.update(access="verified_copy", original_source="虚构原校文件编号")
        self.assertEqual(set(supported_columns(self.case, self.row)[0]), {0})

    def test_window_and_unknown(self):
        asof = date(2026, 12, 7)
        self.assertEqual(eligibility_status(self.case, asof), "eligible")
        self.assertEqual(eligibility_status(self.case, date(2027,12,2)), "ineligible")
        for field, value, expected in [("previous_review", None, "unknown"), ("previous_review", True, "ineligible"),
                                       ("policy_id", "missing", "unknown"), ("checked_on", "2027-01-01", "unknown")]:
            case = copy.deepcopy(self.case)
            case["eligibility"][field] = value
            self.assertEqual(eligibility_status(case, asof), expected)
        self.case["applicant"]["cert_date"] = "2026-01-01"
        self.assertEqual(eligibility_status(self.case, asof), "unknown")
        self.case["applicant"]["cert_date"] = ""
        self.assertEqual(eligibility_status(self.case, asof), "unknown")

    def test_plan_and_binding_changes_invalidate_b(self):
        before = compute_package_fingerprint(self.case)
        self.row["domestic_evidence_ids"]["0"] = ["E11"]
        self.assertNotEqual(compute_package_fingerprint(self.case), before)
        self.assertNotIn(0, supported_columns(self.case, self.row)[0])


    def test_claim_needs_personal_award_date(self):
        claim = "本人于2024年获相关大学硕士学位。"
        self.assertTrue(validate_award_claims(self.case, claim))
        self.assertFalse(validate_award_claims(self.case, "本人取得该校硕士学位。"))
        cert = next(e for e in self.case["evidence"] if e["id"] == "E01")
        cert.update(awarded_on="2024-10-28", excerpt="Award date: 2024-10-28")
        self.case["applicant"]["award_evidence_id"] = "E01"
        self.assertFalse(validate_award_claims(self.case, claim))
        self.assertTrue(validate_award_claims(self.case, claim.replace("2024", "2026")))

    def test_unconfirmed_plan_applicability_is_not_formal_evidence(self):
        ev = next(e for e in self.case["evidence"] if e["id"] == "E10")
        old = ev["applicability"]
        for unconfirmed in ("待核：版本适用性", "北外2015公开版，未核实是否适用"):
            ev["applicability"] = unconfirmed
            cells, errors = supported_columns(self.case, self.row)
            self.assertNotIn(0, cells)
            self.assertTrue(any("plan_scope" in e for e in errors))
        ev["applicability"] = old
        self.assertIn(0, supported_columns(self.case, self.row)[0])

    def test_new_plan_requires_verified_domestic_student_scope(self):
        ev = next(e for e in self.case["evidence"] if e["id"] == "E10")
        self.case["schema_version"] = "3"
        self.assertNotIn(0, supported_columns(self.case, self.row)[0])
        ev.update(student_scope="international_only", student_scope_locator="适用范围原文")
        self.assertNotIn(0, supported_columns(self.case, self.row)[0])
        ev.update(student_scope="domestic_students", applicability="限国内学生")
        self.assertIn(0, supported_columns(self.case, self.row)[0])
        ev["applicability"] = "2022级国际关系专业（留学生）"
        self.assertNotIn(0, supported_columns(self.case, self.row)[0])

    def test_mixed_student_plan_needs_eligible_open_course(self):
        ev = next(e for e in self.case["evidence"] if e["id"] == "E10")
        ev.update(student_scope="mixed", student_scope_locator="适用对象原文")
        course = self.row["domestic_0"]
        self.assertNotIn(0, supported_columns(self.case, self.row)[0])
        ev["domestic_course_titles"] = {course: {"domestic_eligible": True, "scope_locator": "第2页课程行"}}
        self.assertIn(0, supported_columns(self.case, self.row)[0])
        ev["domestic_course_titles"][course]["excerpt"] = "暂停开设"
        self.assertNotIn(0, supported_columns(self.case, self.row)[0])

    def test_course_listing_cannot_supply_themes(self):
        ev = next(e for e in self.case["evidence"] if e["id"] == "E10")
        ev["excerpt"] = self.row["domestic_0"]
        self.assertNotIn(0, supported_columns(self.case, self.row)[0])
        self.row["column_reviews"]["0"]["domestic_quote"] = self.row["domestic_0"]
        self.assertNotIn(0, supported_columns(self.case, self.row)[0])

    def test_one_official_training_plan_can_support_scope_and_course_content(self):
        plan = next(e for e in self.case["evidence"] if e["id"] == "E10")
        course = self.row["domestic_0"]
        topic = "统计推断、置信区间与假设检验"
        plan.update(
            source="https://university.example.edu/official-programme-plan.pdf",
            locator="第1页：项目与适用范围",
            excerpt=f"本方案适用于本专业硕士。第8页：{course}。{topic}。",
            domestic_courses=[course, "其他核心课"],
            domestic_course_excerpts={course: {"locator": "第8页：本课教学内容", "excerpt": topic}},
        )
        self.case["domestic"][0]["evidence_ids"] = ["E10"]
        self.row["domestic_evidence_ids"]["0"] = ["E10"]
        self.row["column_reviews"]["0"].update(domestic_quote=topic, overlap="两边涉及统计推断")
        self.assertIn(0, supported_columns(self.case, self.row)[0])
        plan["domestic_course_excerpts"][course]["excerpt"] = course
        self.row["column_reviews"]["0"]["domestic_quote"] = course
        self.assertNotIn(0, supported_columns(self.case, self.row)[0])

    def test_official_title_word_shows_course_code_not_unverified_topic(self):
        from build_review_docx import Builder
        plan = next(e for e in self.case["evidence"] if e["id"] == "E10")
        course = self.row["domestic_0"]
        header = "课号 | 课程名称 | 学时 | 学分"
        quote = f"XY101 | {course} | 32 | 2"
        plan.update(role="programme_plan", excerpt=header + "\n" + quote,
                    domestic_course_titles={course: {"locator": "第3页正式课表", "excerpt": quote, "code": "XY101",
                                                     "credit_header": header, "credits": 2}})
        review = self.row["column_reviews"]["0"]
        review.update(basis="official_title", overlap="不得渲染此内部对照理由")
        self.assertIn(0, supported_columns(self.case, self.row)[0])
        extra = copy.deepcopy(self.case["mappings"][0])
        extra.update(code="MIXED", domestic_0="—", domestic_1="—")
        self.case["mappings"].append(extra)
        self.case["courses"].append({"code":"MIXED","title_zh":"学分不同课","credits":2})
        doc = Builder(self.case, {}, draft=True).build()
        table = next(t for t in doc.tables if any(c.text == "原校学分" for c in t.rows[0].cells))
        row = table.rows[1].cells
        self.assertEqual(row[4].text, str(self.case["courses"][0]["credits"]))
        self.assertIn("XY101，2 学分", row[6].text)
        self.assertIn("〔1〕", row[6].text)
        self.assertFalse(any(p.text.startswith("课程出处：") for p in doc.paragraphs))
        self.assertNotIn("不得渲染", row[6].text)
        plan["domestic_course_titles"][course]["credits"] = 32
        from case_validate import verified_domestic_course_entry
        self.assertNotIn("credits", verified_domestic_course_entry(plan, course))
        plan["domestic_course_titles"][course]["code"] = "WRONG"
        self.assertNotIn(0, supported_columns(self.case, self.row)[0])

    def test_uniform_credits_are_a_note_not_a_column(self):
        from build_review_docx import Builder
        self.case.setdefault("foreign", {})["credit_unit"] = "SCQF"
        for c in self.case["courses"]:
            c["credits"] = 20
        doc = Builder(self.case, {}, draft=True).build()
        table = next(t for t in doc.tables if t.rows[0].cells[0].text == "序号")
        self.assertNotIn("原校学分", [c.text for c in table.rows[0].cells])
        self.assertTrue(any("每门课程均为 20 SCQF 学分" in p.text for p in doc.paragraphs))
        self.assertLess(table.rows[0].cells[0].width.cm, 1)
        self.assertGreater(table.rows[0].cells[4].width.cm, 8)

    def test_thesis_credit_is_separate_and_transfer_is_included_not_added_twice(self):
        from build_review_docx import Builder
        case = {"degree_level":"硕士", "foreign":{"credit_unit":"SCQF 学分"},
                "applicant":{"name_zh":"合成测试"},
                "courses":[{"code":"C1","title_en":"Research Methods","credits":20},
                           {"code":"C2","title_en":"Applied Politics","credits":20},
                           {"code":"T1","title_en":"Dissertation (MSc)","credits":60}]}
        def extract():
            d=Builder(case,{},draft=True).build()
            t=next(t for t in d.tables if t.rows[0].cells[0].text=="序号")
            return t,"\n".join(p.text for p in d.paragraphs)
        t, text=extract()
        self.assertEqual(len(t.rows),3)
        self.assertNotIn("原校学分", [c.text for c in t.rows[0].cells])
        for expected in ("每门课程均为 20 SCQF", "授课表小计 40 SCQF", "学位论文另计 60 SCQF",
                         "原校学分合计 100 SCQF"):
            self.assertIn(expected,text)
        self.assertNotIn("其中计入转学分",text)
        self.assertNotIn("学分 学分",text)
        note = next(line for line in text.splitlines() if line.startswith("说明：授课表小计"))
        self.assertIn("学位论文另计 60 SCQF", note)
        self.assertIn("原校学分合计 100 SCQF", note)
        case["courses"][1].update(transfer=True,transfer_source_school="测试来源大学")
        _, text=extract()
        self.assertIn("其中计入转学分 20 SCQF 学分（来源：测试来源大学）",text)
        self.assertIn("原校学分合计 100 SCQF",text)

    def test_goal_section_has_own_page_and_summary_follows_table(self):
        from build_review_docx import Builder
        from docx.oxml.ns import qn
        case = copy.deepcopy(self.case)
        case["goal_summary"] = "用于验收的培养目标简述。"
        doc = Builder(case, {}, draft=True).build()
        goal = next(p for p in doc.paragraphs if p.text.endswith("培养目标与研究方向对比") and p.style.name == "Heading 1")
        self.assertTrue(goal.paragraph_format.page_break_before)
        p = next(p for p in doc.paragraphs if p.text == "对比可见，" + case["goal_summary"])
        self.assertEqual(p._p.getprevious().tag, qn("w:tbl"))
        self.assertTrue(p.paragraph_format.keep_together)
        markers = [p for p in doc.paragraphs if p._p.xpath("./w:pPr/w:sectPr")]
        self.assertEqual(len(markers), 1)
        self.assertFalse(markers[0].paragraph_format.page_break_before)

    def test_taught_coverage_is_per_school_and_deduplicates(self):
        from unittest.mock import patch
        from case_validate import taught_school_coverage
        case = copy.deepcopy(self.case)
        original = case["mappings"][0]
        case["courses"] = [{"code": f"T{i}"} for i in range(6)] + [
            {"code": "R1", "title_en": "Dissertation"}, {"code": "G1", "category": "通识"},
        ]
        rows = []
        for i in range(6):
            row = copy.deepcopy(original)
            row.update(code=f"T{i}", domestic_0="对应" if i < 4 else "—",
                       domestic_1="对应" if i in (0, 1) else "—")
            rows.append(row)
        case["mappings"] = rows + [copy.deepcopy(rows[0])]
        def supported(_case, row, *_):
            return ({i: row[f"domestic_{i}"] for i in (0, 1)
                     if row.get(f"domestic_{i}") not in ("—", None)}, [])
        with patch("case_validate.supported_columns", side_effect=supported):
            self.assertEqual(taught_school_coverage(case), (6, (4, 2)))
            for stage in ("prepare", "final"):
                self.assertTrue(any("2/6" in e and "至少 3 门" in e
                                    for e in validate_case(case, purpose=stage)))
            self.assertFalse(any("mapping_coverage" in e for e in validate_case(case, purpose="draft")))
            # Distinct rows support the two schools; no double-filled row is required.
            for i, row in enumerate(rows):
                row.update(domestic_0="对应" if i < 3 else "—",
                           domestic_1="对应" if i >= 3 else "—")
            case["mappings"] = rows
            self.assertEqual(taught_school_coverage(case), (6, (3, 3)))
            self.assertFalse(any("mapping_coverage" in e for e in validate_case(case, purpose="final")))

    def test_dissertation_stays_in_original_credits_not_course_matches(self):
        before = compute_credit_stats(self.case)
        n, m = compute_nm(self.case)
        self.case["courses"][0]["title_en"] = "Dissertation (MSc/Dip International Relations)"
        cells, errors = supported_columns(self.case, self.row)
        self.assertFalse(cells)
        self.assertIn("research_component", errors[0])
        self.assertEqual(compute_nm(self.case), (n, m - 1))
        self.assertEqual(compute_credit_stats(self.case), before)
        self.case["courses"][0]["title_en"] = "Dissertation Research Methods"
        self.assertTrue(supported_columns(self.case, self.row)[0])

    def test_q06_catalogue_and_other_course_quote_are_not_course_content(self):
        ev = next(item for item in self.case["evidence"] if item["id"] == "E10")
        course = "博弈论导论"
        listing = "博弈论导论、产业组织理论"
        syllabus = "占优策略、纳什均衡与混合策略"
        other = "消费者选择、福利与市场失灵"
        ev.update(domestic_courses=[course, "产业组织理论", "中级微观经济学"],
                  excerpt=f"核心课程：{listing}。\n博弈论课程内容：{syllabus}。\n中级微观：{other}。")
        self.row["domestic_0"] = course
        review = self.row["column_reviews"]["0"]
        review["domestic_quote"] = listing
        self.assertNotIn(0, supported_columns(self.case, self.row)[0])
        ev["domestic_course_excerpts"] = {
            course: {"locator": "博弈论课程大纲 §2", "excerpt": syllabus},
            "中级微观经济学": {"locator": "微观课程大纲 §3", "excerpt": other},
        }
        review["domestic_quote"] = other
        self.assertNotIn(0, supported_columns(self.case, self.row)[0])
        ev["domestic_course_excerpts"][course]["excerpt"] = listing
        review["domestic_quote"] = listing
        self.assertNotIn(0, supported_columns(self.case, self.row)[0])
        ev["domestic_course_excerpts"][course]["excerpt"] = syllabus
        review.update(domestic_quote=syllabus, overlap="双方课描均明确占优策略与纳什均衡")
        self.assertIn(0, supported_columns(self.case, self.row)[0])

    def test_missing_or_reused_confirmation_reply(self):
        a = self.case["confirmations"]["target"]
        b = self.case["confirmations"]["package_risk"]
        b.pop("user_reply")
        self.assertTrue(any("缺明确用户原话" in error for error in validate_case(self.case, purpose="final")))
        b.update(user_reply="确认", reply_ref=a["reply_ref"])
        self.assertTrue(any("必须分别取得" in error for error in validate_case(self.case, purpose="final")))


    def test_prepare_waits_for_b_and_final_requires_b(self):
        self.case["delivery_status"] = "待确认"
        self.case["confirmations"]["package_risk"] = {"confirmed": False}
        from unittest.mock import patch
        # Isolate the confirmation state machine from the independent evidence coverage gate.
        with patch("case_validate.taught_school_coverage", return_value=(3, (2, 2))):
            self.assertEqual(validate_case(self.case, purpose="prepare"), [])
            self.assertTrue(any("package_risk" in e for e in validate_case(self.case, purpose="final")))
            self.case["confirmations"]["target"]["confirmed"] = False
            self.assertTrue(any("target" in e for e in validate_case(self.case, purpose="prepare")))

    def test_statement_names_actual_evidence_instead_of_generic_research_training(self):
        self.case["personal_statement"] = "恳请结合修读课程和研究训练审核本次申请。"
        self.assertTrue(any("statement_wording" in e for e in validate_case(self.case, purpose="prepare")))
        self.case["personal_statement"] = "恳请贵中心结合本人修读的课程和学位论文，复核所学专业的学科归属。"
        self.assertFalse(any("statement_wording" in e for e in validate_case(self.case, purpose="prepare")))

    def test_synthetic_marker_stays_on_cover_not_in_statement(self):
        from build_review_docx import Builder
        self.case["synthetic_fixture"] = True
        self.case["personal_statement"] = "本陈述对应合成测试样本 DEMO-Q06，模拟认证专业为经济学。"
        for purpose in ("draft", "prepare", "final"):
            self.assertTrue(any("statement_process_leak" in e for e in validate_case(self.case, purpose=purpose)))
        with self.assertRaisesRegex(ValueError, "statement_process_leak"):
            Builder(self.case, {}, draft=True).build()
        self.case["personal_statement"] = "本人修读经济学学士项目，申请复核本科专业归属。"
        doc = Builder(self.case, {}, draft=True).build()
        text = [p.text for p in doc.paragraphs]
        self.assertLess(text.index("【合成测试 · 不可提交】"), text.index(self.case["personal_statement"]))
        with self.assertRaisesRegex(ValueError, "synthetic_fixture"):
            Builder(self.case, {}, draft=False).build()

    def test_course_evidence_audit_distinguishes_year_mismatch_from_no_match(self):
        from build_review_docx import Builder
        from case_validate import course_evidence_gaps
        case = copy.deepcopy(self.case)
        row = case["mappings"][0]
        code = row["code"]
        original = next(c for c in case["courses"] if c["code"] == code)
        original["academic_session"] = "2023/24"
        original_source = next(e for e in case["evidence"] if e.get("course_code") == code and e.get("role") == "course_content")
        original_source["year_or_version"] = "2026–2027"
        self.assertFalse(supported_columns(case, row)[0])
        self.assertIn(code, course_evidence_gaps(case)["course_content_year"])
        self.assertTrue(any("course_evidence_audit: course_content_year" in e for e in validate_case(case, purpose="prepare")))
        draft = Builder(case, {}, draft=True).build()
        self.assertTrue(any("原校课程说明的适用学年未核实" in c.text
                            for t in draft.tables for r in t.rows for c in r.cells))
        original_source["year_or_version"] = "2023–2024"
        self.assertTrue(supported_columns(case, row)[0])
        self.assertNotIn(code, sum(course_evidence_gaps(case).values(), []))
        row["domestic_0"] = row["domestic_1"] = "—"
        row["desc"] = "已核对同年大纲的课程内容"
        draft = Builder(case, {}, draft=True).build()
        self.assertTrue(any(row["desc"] in c.text for t in draft.tables for r in t.rows for c in r.cells))

    def test_empty_manifest_and_required_attachment_cannot_pass(self):
        from case_validate import validate_delivery_files
        self.case["delivery_manifest"] = []
        self.assertTrue(any("整包角色不完整" in e for e in validate_delivery_files(self.case)))
        self.case["attachments"] = [{"name": "必要证明", "required": True, "url": "https://example.edu/proof"}]
        self.assertTrue(any("必需附件" in e for e in validate_delivery_files(self.case)))
        self.case["delivery_manifest"] = [dict(role=role, path="one.txt", required=True)
                                          for role in ("review_reason", "statement", "submit_guide")]
        errors = validate_delivery_files(self.case)
        self.assertTrue(any("不得复用" in e for e in errors))
        self.assertTrue(any("Word 文件" in e for e in errors))

    def test_source_without_code_has_consistent_identity_and_display(self):
        from case_validate import display_courses
        row = self.row
        old = row.pop("code")
        row["title_en"] = "Source course without a code"
        self.case["courses"][0].pop("code")
        self.case["courses"][0]["title_en"] = row["title_en"]
        ev = next(e for e in self.case["evidence"] if e.get("course_code") == old)
        ev.pop("course_code")
        ev["course_name"] = row["title_en"]
        self.assertTrue(supported_columns(self.case, row)[0])
        self.assertEqual(compute_nm(self.case), (3, 2))
        rows = display_courses(self.case)
        self.assertEqual(len(rows), 3)
        self.assertFalse(rows[0].get("code"))
        self.assertEqual(rows[0]["title_en"], row["title_en"])

    def test_word_omits_internal_and_unreferenced_sources_from_both_appendices(self):
        from build_review_docx import Builder

        screening = {
            "id": "SCREEN", "type": "other", "status": "verified",
            "source": "https://example.edu/internal-list", "locator": "内部学校排序",
            "excerpt": "只用于内部选校",
        }
        source = {
            "id": "VISIBLE", "type": "programme", "status": "verified",
            "source": "https://example.edu/official-training", "locator": "研究训练原文定位",
            "excerpt": "研究者接受研究设计和论文评审。",
        }
        hidden_even_when_referenced = dict(
            source, id="HIDDEN", audience="internal", locator="内部排除轨迹",
            excerpt="只在过程资料保存", source="https://example.edu/internal-review",
        )
        unused = dict(source, id="UNUSED", source="https://example.edu/unused")
        self.case["evidence"] += [screening, source, hidden_even_when_referenced, unused]
        self.case["domestic"][0].setdefault("evidence_ids", []).append("SCREEN")
        self.case["degree_level"] = "博士"
        self.case["modules"] = [{"name": "研究训练", "desc": "原样保留研究记录。",
            "source": "SCREEN、VISIBLE、HIDDEN", "evidence_ids": ["SCREEN", "VISIBLE", "HIDDEN"]}]
        doc = Builder(self.case, {}, draft=True).build()
        all_text = "\n".join([p.text for p in doc.paragraphs] +
                             [c.text for t in doc.tables for row in t.rows for c in row.cells])
        for msg in ("SCREEN", "HIDDEN", "UNUSED", "内部学校排序", "只用于内部选校",
                    "https://example.edu/internal-review", "https://example.edu/unused"):
            self.assertNotIn(msg, all_text)
        urls = {r.target_ref for r in doc.part.rels.values() if r.is_external}
        self.assertIn("https://example.edu/official-training", urls)
        self.assertNotIn("https://example.edu/internal-review", urls)
        self.assertNotIn("https://example.edu/unused", urls)
        for msg in ("VISIBLE",
                    "研究训练原文定位", "研究者接受研究设计和论文评审。"):
            self.assertIn(msg, all_text)

    def test_word_does_not_include_submission_attachment_list(self):
        from build_review_docx import Builder
        self.case["attachments"] = [{"name": "测试附件，仅在材料包中", "path": "sample.pdf"}]
        doc = Builder(self.case, {}, draft=True).build()
        text = "\n".join(p.text for p in doc.paragraphs)
        self.assertNotIn("提交附件清单", text)
        self.assertNotIn("测试附件，仅在材料包中", text)

    def test_required_render_fields(self):
        self.case["modules"] = [{"title": "论文"}]
        self.assertTrue(any("modules:" in e for e in validate_case(self.case, purpose="prepare")))

        self.case["applicant"].pop("name_zh", None)
        self.case["applicant"].pop("name_en", None)
        self.case["applicant"].pop("cert_no", None)
        errors = validate_case(self.case, purpose="prepare")
        self.assertTrue(any("姓名缺失" in e for e in errors))
        self.assertTrue(any("cert_no 缺失" in e for e in errors))

    def test_cover_marks_missing_identity(self):
        from build_review_docx import Builder

        case = copy.deepcopy(self.case)
        case["applicant"].pop("name_zh", None)
        case["applicant"].pop("name_en", None)
        case["applicant"].pop("cert_no", None)
        doc = Builder(case, {}, draft=True, draft_reasons=["content: applicant 姓名缺失"]).build()
        cover = "\n".join(cell.text for table in doc.tables[:1] for row in table.rows for cell in row.cells)
        self.assertIn("【缺项】", cover)
        self.assertIn("原认证书编号", cover)

        case["applicant"]["name_zh"] = "测某某（合成）"
        case["applicant"]["cert_no"] = "CSCSE-TEST-E01-2024-0001（合成，非真实编号）"
        filled = Builder(case, {}, draft=True).build()
        text = "\n".join(cell.text for table in filled.tables[:1] for row in table.rows for cell in row.cells)
        self.assertIn("测某某（合成）", text)
        self.assertIn("CSCSE-TEST-E01-2024-0001（合成，非真实编号）", text)
        self.assertNotIn("【缺项】", text)

    def test_process_notes_and_hollow_mapping_blocked(self):
        from case_validate import count_bilateral_domestic_rows, validate_case

        case = copy.deepcopy(self.case)
        case["personal_statement"] = (case.get("personal_statement") or "") + "其余课程表内从缺、不勉强凑对。"
        self.assertTrue(any("banned_words" in e for e in validate_case(case, purpose="prepare")))

        case = copy.deepcopy(self.case)
        for row in case.get("mappings") or []:
            row["domestic_0"] = "—"
            row["domestic_1"] = "—"
            row["desc"] = "国外主题说明"
        for mod in case.get("modules") or []:
            mod["domestic_0"] = "—"
            mod["domestic_1"] = "—"
        self.assertEqual(count_bilateral_domestic_rows(case), 0)
        errs = validate_case(case, purpose="final")
        self.assertTrue(any("mapping_coverage" in e for e in errs))
        self.assertTrue(any("各有可核课程对应" in e or "双侧有内容" in e for e in errs))
