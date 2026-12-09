"""Developer-only fictional acceptance. Never installed; never writes an unmarked Word."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from build_review_docx import Builder
from case_validate import (
    compute_package_fingerprint, validate_case, validate_delivery_files,
)

FIXTURE = Path(__file__).parent / "fixtures" / "24_artifact_master_min.yaml"


def normalized(case):
    # Only the built-in fixture exercises the underlying gates in memory.
    # The original synthetic marker remains on disk and on every Word.
    work = deepcopy(case)
    work.pop("synthetic_fixture", None)
    return work


def run(root):
    case = yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))
    case["synthetic_fixture"] = True
    # Extend only the fictional fixture, with a separate source-scoped entry.
    row = next(m for m in case["mappings"] if m["code"] == "CS5002")
    source = next(e for e in case["evidence"] if e["id"] == "E11")
    title = "分布式系统导论"
    quote = "分布式复制及其一致性机制（虚构夹具课程）"
    source["domestic_courses"].append(title)
    source["excerpt"] += "\n" + quote
    source.setdefault("domestic_course_excerpts", {})["统计学习（课号）"] = {
        "locator": "第一条夹具课程", "excerpt": source["excerpt"].splitlines()[0],
    }
    source["domestic_course_excerpts"][title] = {
        "locator": "第二条夹具课程", "excerpt": quote,
    }
    row["domestic_1"] = title
    row["domestic_evidence_ids"]["1"] = ["E11"]
    row["evidence_ids"].append("E11")
    row["column_reviews"]["1"] = {
        "strength": "中", "kind": "course", "overlap": "复制与一致性", "domestic_quote": quote,
    }
    original_b = deepcopy(case["confirmations"]["package_risk"])
    case["confirmations"]["package_risk"] = {"confirmed": False}
    opts = {"use_test_catalogue_whitelist": True}
    ready = validate_case(normalized(case), purpose="prepare", **opts)
    assert not ready, ready
    assert any("package_risk" in e for e in validate_case(normalized(case), purpose="final", **opts))
    # New process rereads the checkpoint, proving the wait state is persisted, not assumed.
    waiting = root / "fixture-waiting-B.yaml"
    waiting.write_text(yaml.safe_dump(case, allow_unicode=True), encoding="utf-8")
    probe = """import sys,yaml; from pathlib import Path; sys.path.insert(0,sys.argv[1]); from case_validate import validate_case; c=yaml.safe_load(Path(sys.argv[2]).read_text()); assert c['synthetic_fixture'] and c['confirmations']['target']['confirmed']; assert not c['confirmations']['package_risk']['confirmed']; assert any('package_risk' in x for x in validate_case(c,purpose='final',use_test_catalogue_whitelist=True))"""
    subprocess.run([sys.executable, "-B", "-c", probe, str(ROOT), str(waiting)], check=True)
    # Fixed fixture event, not approval for any real case.
    case["confirmations"]["package_risk"] = dict(
        original_b, fingerprint=compute_package_fingerprint(case),
        user_reply="确认本隔离验收夹具方案，仅用于测试",
    )
    final_errors = validate_case(normalized(case), purpose="final", **opts)
    assert not final_errors, final_errors
    assert any("synthetic_fixture" in e for e in validate_case(case, purpose="final", **opts))
    switched = deepcopy(case)
    switched["domestic"][1]["name"] += "（模拟换校）"
    assert any("指纹与当前材料方案不一致" in e
               for e in validate_case(normalized(switched), purpose="final", **opts))
    for item in case["delivery_manifest"]:
        path = root / item["path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        if item["role"] == "statement":
            doc = Builder(case, {}, draft=True, base_dir=root).build()
            assert any("合成测试 · 不可提交" in p.text for p in doc.paragraphs)
            doc.save(path)
        else:
            path.write_text("【合成测试 · 不可提交】验收占位，不含任何真实申请资料。\n", encoding="utf-8")
    assert not validate_delivery_files(case, base_dir=root)
    return dict(prepare=True, without_B_blocks=True, checkpoint_process_reload=True,
                fixture_B_allows_validations=True, changed_school_revokes_B=True,
                synthetic_production_blocks=True, labeled_package_valid=True)


if __name__ == "__main__":
    with TemporaryDirectory(prefix="csc-developer-acceptance-") as td:
        print(json.dumps(run(Path(td)), ensure_ascii=False))
