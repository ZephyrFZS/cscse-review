import unittest

from locate_course_pdf import locate


class CoursePdfLocator(unittest.TestCase):
    def test_exact_id_prefers_heading_over_an_index_or_reference(self):
        pages = ["课程目录见 EC2A1。", "EC2A10 不同课程", "EC2A1\nMicroeconomics II\nCourse content:"]
        found = locate(pages, ["ec2a1", "OTHER"])
        self.assertEqual([(x["page"], x["kind"]) for x in found["EC2A1"]],
                         [(3, "entry"), (1, "mention")])
        self.assertEqual(found["OTHER"], [])

    def test_syllabus_entry_outranks_many_index_rows(self):
        pages = ["FM213 Principles of Finance"] * 12
        pages += ["FM213\nPrinciples of Finance\nThis information is for the 2023/24 session.\nCourse content:"]
        hits = locate(pages, ["FM213"], limit=3)["FM213"]
        self.assertEqual((hits[0]["page"], hits[0]["kind"]), (13, "entry"))
