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
