from unittest import TestCase

from build_review_docx import statement_lines


class StatementStyle(TestCase):
    def test_common_headings_and_single_signoff(self):
        for labels in (
            ("1. 项目学科归属。", "2. 课程构成。", "3. 与国内方案对应。"),
            ("一、专业归属。", "二、课程构成。", "三、课程对应。"),
            ("一、项目与学科归属。", "二、论文与培养环节。", "三、与国内培养方案的对应。"),
        ):
            with self.subTest(labels=labels):
                text = "本人就读于示例项目。\n" + "\n".join(
                    label + "已核实的经历。" for label in labels
                ) + "恳请复核。\n此致\n敬礼！\n申请人（签名）＿＿＿\n日期＿＿＿"
                lines = statement_lines(text)
                self.assertEqual([x for k, x in lines if k == "point"], [
                    "一、项目学科归属", "二、学习经历与主要内容", "三、与国内培养方案的对照"
                ])
                self.assertEqual(lines[-3:], [
                    ("body", "恳请复核。"), ("fixed", "此致"), ("fixed", "敬礼！")
                ])
                self.assertNotIn("日期", str(lines))
                self.assertEqual(lines[2], ("body", "本人就读于示例项目。"))

    def test_credit_unit_requires_known_scqf(self):
        text = "本人修读六门课程，合计120英国学分。"
        self.assertIn("120 SCQF 学分", str(statement_lines(text, "SCQF")))
        self.assertIn("120英国学分", str(statement_lines(text)))

    def test_already_formatted_letter_keeps_one_greeting(self):
        text = "尊敬的教育部留学服务中心老师：\n您好！本人就读于示例项目。\n一、项目学科归属\n具体事实。"
        lines = statement_lines(text)
        self.assertEqual(lines[2], ("body", "本人就读于示例项目。"))
        self.assertEqual(lines[3], ("point", "一、项目学科归属"))

    def test_schema3_rejects_one_paragraph_and_missing_school_anchors(self):
        from pathlib import Path
        import yaml
        from case_validate import statement_structure_issues
        case = yaml.safe_load((Path(__file__).parent / "fixtures/24_artifact_master_min.yaml").read_text())
        case["schema_version"] = "3"
        case["personal_statement"] = "申请学科复核。与国内政治学相近。"
        self.assertIn("statement_structure", statement_structure_issues(case)[0])
        for item in case["evidence"]:
            if item.get("type") in {"domestic_plan", "培养方案"}:
                item.update(student_scope="domestic_students", student_scope_locator="原文范围")
        for school in case["domestic"]:
            school["statement_programme"] = "计算机科学与技术"
        case["personal_statement"] = "一、项目学科归属\n示例项目。\n二、学习经历与主要内容\n示例课程。\n三、与国内培养方案的对照\n与国内学科相近。"
        issues = statement_structure_issues(case)
        self.assertTrue(any("statement_anchor" in x for x in issues), issues)
        schools = "、".join(s["name"] + s["statement_programme"] for s in case["domestic"])
        intro = case["personal_statement"].rsplit("\n", 1)[0] + "\n"
        case["personal_statement"] = intro + f"与{schools}的培养方案比较，核心课程设置较为相近。具体对应见下表。"
        self.assertEqual(statement_structure_issues(case), [])
        case["personal_statement"] = intro + f"列出{schools}的培养方案。具体对应见下表。"
        self.assertTrue(any("statement_comparison" in x for x in statement_structure_issues(case)))

    def test_schema3_no_silent_goal_section_omission(self):
        from case_validate import REQUIRED_GOAL_LABELS, goal_output_issues
        case = {"schema_version": "3"}
        self.assertTrue(goal_output_issues(case))
        case["goal_comparison"] = [[name, "核实内容", "—"] for name in REQUIRED_GOAL_LABELS]
        case["goal_summary"] = "对比可见，有据主题相近。"
        self.assertEqual(goal_output_issues(case), [])
        case["goal_summary"] = "两校均设专业课。甲校实行两年学制，乙校实行三年学制。"
        self.assertTrue(any("goal_conclusion" in e for e in goal_output_issues(case)))
        case["goal_summary"] += "因此，两校的培养目标与研究方向在核心议题上相近。"
        self.assertEqual(goal_output_issues(case), [])
        case["goal_comparison"].append(case["goal_comparison"][0])
        self.assertTrue(goal_output_issues(case))
