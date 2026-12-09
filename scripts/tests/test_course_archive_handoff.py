import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from check_course_archives import check_handoff
from run_isolated_acceptance import run


class CourseArchiveHandoff(unittest.TestCase):
    def test_local_archive_is_pinned_by_year_and_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            blob = b"%PDF-1.7 synthetic body"
            (root / "archive.pdf").write_bytes(blob)
            m = root / "manifest.json"
            m.write_text(json.dumps({"archives": [{
                "file": "archive.pdf", "academic_session": "2023/24",
                "source": "https://example.edu/archive.pdf", "sha256": hashlib.sha256(blob).hexdigest(),
            }]}))
            self.assertIn("2023/24", check_handoff(m, ["2023/24"]))
            with self.assertRaisesRegex(ValueError, "未交接"):
                check_handoff(m, ["2024/25"])
            (root / "archive.pdf").write_bytes(blob + b"changed")
            with self.assertRaisesRegex(ValueError, "校验值"):
                check_handoff(m)

    def test_isolated_workflow_exercises_confirmations_and_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = run(Path(tmp))
            self.assertTrue(all(report.values()))
