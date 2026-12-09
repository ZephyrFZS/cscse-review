#!/usr/bin/env python3
"""cscse-review skill fixture tests (happy + boundary).

Run:
  python3 run_skill_tests.py
  python3 run_skill_tests.py -v
"""
from __future__ import annotations

from datetime import date

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from case_validate import (  # noqa: E402
    compute_package_fingerprint,
    extract_docx_text,
    validate_case,
    validate_delivery_files,
    validate_generated_text,
)

CHECK = ROOT / "check_consistency.py"
BUILD = ROOT / "build_review_docx.py"
FIX = Path(__file__).resolve().parent / "fixtures"
EVALS = ROOT.parent / "docs" / "v2" / "evals"


def run_check_cli_smoke(case: dict) -> list[str]:
    """Ensure production CLI stays wired to shared validator (narrow path)."""
    allowed = case.get("allowed_codes") or []
    if not allowed:
        return ["transcript_setup: fixture 缺少 allowed_codes"]
    with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8") as f:
        yaml.safe_dump(
            {
                "degree_level": case.get("degree_level"),
                "mappings": case.get("mappings") or [],
                "personal_statement": case.get("personal_statement") or "",
                "review_reason": case.get("review_reason") or "",
            },
            f,
            allow_unicode=True,
        )
        path = f.name
    proc = subprocess.run(
        [sys.executable, str(CHECK), path, "--allowed", ",".join(allowed)],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    if proc.returncode == 0:
        return []
    out = (proc.stdout or "") + (proc.stderr or "")
    errs = []
    for line in out.splitlines():
        if line.startswith("- "):
            errs.append("transcript_code: " + line[2:])
    if proc.returncode != 0 and not errs:
        errs.append(f"transcript_code: check_consistency exit={proc.returncode} {out.strip()}")
    return errs


def run_build_gate(case: dict, expect_blocked: bool) -> list[str]:
    """Generation-blocked fixture: --strict must refuse final output."""
    with tempfile.TemporaryDirectory() as td:
        case_path = Path(td) / "case.yaml"
        out_path = Path(td) / "out.docx"
        case_path.write_text(yaml.safe_dump(case, allow_unicode=True), encoding="utf-8")
        cmd = [
            sys.executable,
            str(BUILD),
            str(case_path),
            "-o",
            str(out_path),
            "--strict",
            "--test-catalogue",
            "--mode",
            "auto",
        ]
        # build_block 用例允许 skip-postcheck 仅测生成前闸门时由 fixture 声明
        if case.get("skip_postcheck_in_gate"):
            cmd.append("--skip-postcheck")
        allowed = case.get("allowed_codes") or []
        if allowed:
            cmd.extend(["--allowed", ",".join(str(x) for x in allowed)])
        proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))
        wrote_final = out_path.exists()
        wrote_draft = (out_path.parent / ("草稿_" + out_path.name)).exists()
        if expect_blocked:
            if proc.returncode == 0 and wrote_final and not wrote_draft:
                return ["build_gate: 期望阻断未标注终稿，但写出了正式文件"]
            if wrote_final and not str(out_path.name).startswith("草稿"):
                # 存在目标路径正式件 → 失败
                return ["build_gate: 正式路径存在未标注终稿"]
            return []
        if proc.returncode != 0 or not wrote_final:
            detail = ((proc.stdout or "") + (proc.stderr or "")).strip()
            return [f"build_gate: 期望生成成功，exit={proc.returncode} draft={wrote_draft} {detail[:200]}"]
        return []


def run_artifact_assertions(case: dict) -> list[str]:
    """Layer-3: build docx and assert required / forbidden text (D138)."""
    errs: list[str] = []
    pre = validate_case(
        case,
        allowed_codes=case.get("allowed_codes"),
        use_test_catalogue_whitelist=True,
        purpose="final",
    )
    if pre:
        return [f"artifact_pre: {e}" for e in pre]

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        # 为整包验收创建最小真实文件，避免 PACKAGE_INCOMPLETE 掩盖正文断言
        for item in case.get("delivery_manifest") or []:
            if not isinstance(item, dict):
                continue
            if str(item.get("phase") or "post").strip() != "post":
                continue
            rel = item.get("path") or item.get("name")
            if not rel:
                continue
            p = td_path / str(rel)
            p.parent.mkdir(parents=True, exist_ok=True)
            if str(p).endswith(".docx"):
                # 占位：真正产物仍由 build 写入 out_path；清单项用最小可读 docx
                from docx import Document

                Document().save(str(p))
                # 写入一点正文避免「无可读正文」
                doc = Document()
                doc.add_paragraph("artifact fixture stub")
                doc.save(str(p))
            else:
                p.write_text("artifact fixture stub\n", encoding="utf-8")
        case_path = td_path / "case.yaml"
        out_path = td_path / "artifact.docx"
        # 清单路径相对工作区根；build 以 out.parent 为 base
        case_path.write_text(yaml.safe_dump(case, allow_unicode=True), encoding="utf-8")
        cmd = [
            sys.executable,
            str(BUILD),
            str(case_path),
            "-o",
            str(out_path),
            "--strict",
            "--test-catalogue",
            "--mode",
            "final",
        ]
        allowed = case.get("allowed_codes") or []
        if allowed:
            cmd.extend(["--allowed", ",".join(str(x) for x in allowed)])
        proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(td_path))
        if proc.returncode != 0 or not out_path.exists():
            detail = ((proc.stdout or "") + (proc.stderr or "")).strip()
            return [f"artifact_build: exit={proc.returncode} {detail[:300]}"]

        text = extract_docx_text(out_path)
        post = validate_generated_text(text)
        errs.extend(post)

        must_have = [
            "国外学历学位认证复核申请",
            "个人陈述",
            "培养目标与研究方向对比",
            "课程对比",
            "附录",
            "开设单位",
            "实践与研究环节",
            "硕士",
            "计算机科学与技术（信息技术）",
            "申请",
            "机器学习",
        ]
        for s in must_have:
            if s not in text:
                errs.append(f"artifact_missing: 产物缺少「{s}」")

        must_not = [
            "强对应",
            "中对应",
            "弱对应",
            "保证通过",
            "高度一致",
            "QS 前",
            "【草稿",
            "培养方案对照",
            "课程对照",
            "证据与附件",
            "培养环节对照",
            "无转学分",
        ]
        for s in must_not:
            if s in text:
                errs.append(f"artifact_forbidden: 产物含「{s}」")

        # 弱映射不得把硬凑课名写进终稿单元格；「—」应存在
        if "—" not in text and "-" not in text:
            errs.append("artifact_dash: 弱/无对应应在表中出现「—」")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-v", action="store_true")
    args = ap.parse_args()

    root = ROOT.parent
    parts = [(root / "SKILL.md").read_text(encoding="utf-8")]
    ref_dir = root / "references"
    if ref_dir.is_dir():
        for p in sorted(ref_dir.glob("*.md")):
            parts.append(p.read_text(encoding="utf-8"))
    parts.append((root / "reference.md").read_text(encoding="utf-8"))
    corpus = "\n".join(parts)
    skill = parts[0]
    validate_src = (ROOT / "case_validate.py").read_text(encoding="utf-8")
    build_src = (ROOT / "build_review_docx.py").read_text(encoding="utf-8")
    static_checks = [
        ("ask_user_on_miss", "L1" in corpus and "L4" in corpus and ("缺失" in corpus or "大纲" in corpus)),
        ("degree_lock", "degree_level" in corpus and "本科/学士" in corpus),
        ("no_hallucination_catalogue", "禁止" in corpus and "目录" in corpus),
        ("codex_claude", "Codex" in skill and "Claude" in skill),
        ("scope_major_only", "专业领域" in skill and "不覆盖" in skill),
        ("no_overclaim", "不保证" in skill and ("申请" in skill or "申请" in corpus)),
        ("ban_高度一致_rule", "禁用「高度一致」" in corpus or "高度一致" in (root / "templates.md").read_text(encoding="utf-8")),
        ("c1_transfer_ratio", "转学分" in corpus and "占比" in corpus),
        ("d1_no_code_on_cert", "不展示" in corpus and "代码" in corpus),
        ("d2_literal_translate", "直接中文翻译" in corpus or "国外专业直译" in corpus),
        ("d3_cross_faculty", "跨学科门类" in corpus or "跨门类" in corpus),
        ("d4_ug_2026", "2026" in corpus or "教高函〔2026〕" in corpus),
        ("e3_qs_link_only", "预存" in corpus and "QS" in corpus),
        ("f1_double_first_class", "双一流" in corpus and "985" in corpus),
        ("f2_expand_beyond_first_batch", all(term in corpus for term in ("四所不是总上限", "两所各自达标立即停止", "指定学校", "官方培养方案链接", "仍不足先给草稿，不发起 B"))),
        ("f2_readable_official_plan_or_switch", all(term in corpus for term in ("招生简章、招生目录", "不能代替培养方案", "无法直接打开即换校", "不请用户下载"))),
        ("f2_default_two", "默认 2 所" in corpus or "默认 **2**" in corpus or "默认**2**所" in corpus),
        ("g_no_grade_in_final", ("不得出现" in corpus or "不得出现" in skill) and "强" in corpus),
        ("g2_nm", "只含强+中" in corpus or "强或中" in corpus),
        ("h3_risk_summary", "风险摘要" in corpus),
        ("h1_system_first", "以系统提示为准" in corpus),
        ("i2_banned_table", "生成禁用词" in (root / "templates.md").read_text(encoding="utf-8")),
        ("j1_script_degree", "degree_level" in build_src),
        ("j3_whitelist_note", "仅用于测试" in (Path(__file__).parent / "README.md").read_text(encoding="utf-8")
         or "仅测用" in corpus or "test-only" in validate_src),
        ("j4_maintain", "维护约定" in corpus),
        ("v2_two_confirm", "确认点" in skill and ("确认点 A" in skill or "A. 目标" in skill)),
        ("v2_progressive_load", "references/workflow.md" in skill),
        ("v2_fuzzy_target", "目标模糊" in corpus and "fuzzy-target" in skill),
        ("v2_exceptions_l", "L1" in corpus and "L4" in corpus),
        ("v2_official_tag", "【官方】" in corpus and "【产品经验】" in corpus),
        ("v2_case_schema", "case-schema.md" in skill and "待核实" in corpus),
        ("v2_output_dirs", "01_提交材料" in corpus and "02_过程资料" in corpus),
        ("v2_shared_validate", "case_validate" in (ROOT / "check_consistency.py").read_text(encoding="utf-8")),
        ("v2_build_strict", "--strict" in build_src and "validate_case" in build_src),
        ("v2_three_stage", "生成前" in corpus and ("生成后" in corpus or "postcheck" in validate_src)),
        ("v2_evals_docs", (EVALS / "README.md").is_file() and (EVALS / "coverage-matrix.md").is_file()),
        ("v2_agent_playbooks", (EVALS / "playbooks" / "P1-master-clear-target.md").is_file()),
        ("v2_baseline_compare", (EVALS / "baseline-comparison.md").is_file()),
        (
            "v2_client_adapters",
            (root / "references" / "client-adapters.md").is_file()
            and "降级" in (root / "references" / "client-adapters.md").read_text(encoding="utf-8")
            and "client-adapters.md" in skill,
        ),
        (
            "v2_no_false_compat",
            "未验收" in (root / "README.md").read_text(encoding="utf-8")
            or "待验证" in (root / "references" / "client-adapters.md").read_text(encoding="utf-8"),
        ),
        (
            "v2_release_files",
            (root / "VERSION").is_file()
            and (root / "CHANGELOG.md").is_file()
            and (root / "VERSION").read_text().strip() in (root / "CHANGELOG.md").read_text()
            and "2.4.0" in (root / "CHANGELOG.md").read_text(encoding="utf-8")
            and (root / "docs" / "v2" / "acceptance-v2.4.md").is_file(),
        ),
        (
            "v2_progress_board",
            (root / "docs" / "v2" / "PROGRESS.md").is_file()
            and "L4" in (root / "docs" / "v2" / "PROGRESS.md").read_text(encoding="utf-8"),
        ),
        (
            "v2_l4_runbook",
            (EVALS / "l4-runbook.md").is_file()
            and (EVALS / "scorecard.md").is_file()
            and (EVALS / "agent-results" / "QUEUE.md").is_file()
            and (ROOT / "tests" / "new_l4_result.py").is_file(),
        ),
    ]

    files = sorted(FIX.glob("*.yaml"))
    if not files:
        print("No fixtures found", file=sys.stderr)
        return 2

    passed = failed = 0
    rows = []
    for name, ok in static_checks:
        if ok:
            passed += 1
            rows.append(("PASS", f"static_{name}", "pass", "OK"))
        else:
            failed += 1
            rows.append(("FAIL", f"static_{name}", "pass", "skill text missing expected gate"))
        if args.v or not ok:
            print(f"[{'PASS' if ok else 'FAIL'}] static_{name}")

    for fp in files:
        case = yaml.safe_load(fp.read_text(encoding="utf-8"))
        # Translate synthetic dates together while preserving stale-confirmation failures.
        if anchor := case.get("fixture_clock"):
            shift = date.today() - date.fromisoformat(anchor)
            saved = case["confirmations"]["package_risk"]
            valid_binding = saved["fingerprint"] == compute_package_fingerprint(case)
            cert = next(e for e in case["evidence"] if e["id"] == case["eligibility"]["certificate_id"])
            for obj, field in [(case["applicant"], "cert_date"), (cert, "issued_on"),
                               (case["eligibility"], "checked_on")]:
                obj[field] = (date.fromisoformat(obj[field]) + shift).isoformat()
            if valid_binding:
                saved["fingerprint"] = compute_package_fingerprint(case)
        cid = case.get("case_id") or fp.stem
        expect = (case.get("expect") or "pass").lower()
        gate = (case.get("gate") or "validate").lower()

        if gate == "build_block":
            # expect=fail：业务应被生成闸门阻断；测试 PASS = 确实未写出终稿
            gate_errs = run_build_gate(case, expect_blocked=True)
            expect_err = str(case.get("expect_error") or "").strip()
            if expect == "fail":
                success = len(gate_errs) == 0
                detail = "caught: build blocked by pre-check" if success else "; ".join(gate_errs)
                # 若指定 expect_error，再跑一次捕获 stderr 命中类别（V22-09）
                if success and expect_err:
                    import tempfile as _tf
                    with _tf.TemporaryDirectory() as _td:
                        _cp = Path(_td) / "case.yaml"
                        _op = Path(_td) / "out.docx"
                        _cp.write_text(yaml.safe_dump(case, allow_unicode=True), encoding="utf-8")
                        _cmd = [
                            sys.executable, str(BUILD), str(_cp), "-o", str(_op),
                            "--strict", "--test-catalogue", "--mode", "auto",
                        ]
                        if case.get("allowed_codes"):
                            _cmd.extend(["--allowed", ",".join(str(x) for x in case["allowed_codes"])])
                        _p = subprocess.run(_cmd, capture_output=True, text=True, cwd=str(ROOT))
                        blob = ((_p.stdout or "") + (_p.stderr or ""))
                        # support alternation with |
                        ok_tok = any(tok.strip() and tok.strip() in blob for tok in expect_err.split("|"))
                        if not ok_tok:
                            success = False
                            detail = f"EXPECTED_ERROR {expect_err!r} not in build output: {blob[:240]}"
            else:
                success = False
                detail = "build_block fixture 须 expect=fail"
        elif gate == "build_ok":
            gate_errs = run_build_gate(case, expect_blocked=False)
            success = len(gate_errs) == 0
            detail = "OK" if success else "; ".join(gate_errs)
        elif gate == "artifact":
            gate_errs = run_artifact_assertions(case)
            success = (len(gate_errs) == 0) if expect == "pass" else (len(gate_errs) > 0)
            if expect == "pass":
                detail = "OK" if success else "; ".join(gate_errs)
            else:
                expected = str(case.get("expect_error") or "").strip()
                if expected and not any(expected in err for err in gate_errs):
                    success = False
                detail = ("caught: " + "; ".join(gate_errs)) if success else (
                    f"EXPECTED_ERROR {expected!r}: " + "; ".join(gate_errs))
        elif gate == "delivery_files":
            # V22-07：真实路径存在性（不依赖 Word 生成）
            base = case.get("delivery_base") or "."
            gate_errs = validate_delivery_files(case, base_dir=base)
            expect_err = str(case.get("expect_error") or "").strip()
            joined = "; ".join(gate_errs)
            if expect == "fail":
                if not gate_errs:
                    success = False
                    detail = "EXPECTED_FAIL but delivery_files passed"
                elif expect_err and expect_err not in joined:
                    success = False
                    detail = f"EXPECTED_ERROR {expect_err!r} not in: {joined}"
                else:
                    success = True
                    detail = "caught: " + joined
            else:
                success = len(gate_errs) == 0
                detail = "OK" if success else joined
        else:
            purpose = str(case.get("purpose") or "data").strip() or "data"
            errs = validate_case(
                case,
                allowed_codes=case.get("allowed_codes"),
                use_test_catalogue_whitelist=True,
                purpose=purpose,
            )
            if expect == "pass":
                cli_errs = run_check_cli_smoke(case)
                if cli_errs:
                    errs = errs + [f"cli_smoke: {e}" for e in cli_errs]
            ok = len(errs) == 0
            expect_err = str(case.get("expect_error") or "").strip()
            if expect == "pass":
                success = ok
                detail = "OK" if ok else "; ".join(errs)
            else:
                # R08/V22-09：负向用例必须声明并命中 expect_error
                joined = "; ".join(errs)
                if not expect_err:
                    success = False
                    detail = "fail fixture 缺少 expect_error"
                elif not errs:
                    success = False
                    detail = "EXPECTED_FAIL but passed gates"
                elif not any(tok.strip() and tok.strip() in joined for tok in expect_err.split("|")):
                    success = False
                    detail = f"EXPECTED_ERROR {expect_err!r} not in: {joined}"
                else:
                    success = True
                    detail = "caught: " + joined
        if success:
            passed += 1
            status = "PASS"
        else:
            failed += 1
            status = "FAIL"
        rows.append((status, cid, expect, detail))
        if args.v or not success:
            print(f"[{status}] {cid} (expect={expect})")
            print(f"  {detail}")

    print()
    import unittest
    regressions = unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parent))
    result = unittest.TextTestRunner().run(regressions)
    regress_failed = len(result.failures) + len(result.errors)
    passed += result.testsRun - regress_failed
    failed += regress_failed
    print(f"Summary: {passed} passed, {failed} failed, {len(files)} total")
    for status, cid, expect, detail in rows:
        short = detail if len(detail) < 100 else detail[:97] + "..."
        print(f"  {status:4}  {cid:28}  expect={expect:4}  {short}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
