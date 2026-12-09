import unittest

from locate_course_pdf import locate


class CoursePdfLocator(unittest.TestCase):
    def test_exact_id_prefers_heading_over_an_index_or_reference(self):
        pages = ["课程目录见 EC2A1。", "EC2A10 不同课程", "EC2A1\nMicroeconomics II\nCourse content:"]
        found = locate(pages, ["ec2a1", "OTHER"])
        self.assertEqual([(x["page"], x["kind"]) for x in found["EC2A1"]],
                         [(3, "heading"), (1, "mention")])
        self.assertEqual(found["OTHER"], [])
