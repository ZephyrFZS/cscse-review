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

    def test_course_listing_cannot_supply_themes(self):
        ev = next(e for e in self.case["evidence"] if e["id"] == "E10")
        ev["excerpt"] = self.row["domestic_0"]
        self.assertNotIn(0, supported_columns(self.case, self.row)[0])
        self.row["column_reviews"]["0"]["domestic_quote"] = self.row["domestic_0"]
        self.assertNotIn(0, supported_columns(self.case, self.row)[0])

    def test_missing_or_reused_confirmation_reply(self):
        a = self.case["confirmations"]["target"]
        b = self.case["confirmations"]["package_risk"]
        b.pop("user_reply")
        self.assertTrue(any("缺明确用户原话" in error for error in validate_case(self.case, purpose="final")))
        b.update(user_reply="确认", reply_ref=a["reply_ref"])
        self.assertTrue(any("必须分别取得" in error for error in validate_case(self.case, purpose="final")))
