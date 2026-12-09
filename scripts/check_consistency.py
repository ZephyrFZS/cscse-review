#!/usr/bin/env python3
"""Production consistency gate (shares logic with tests via case_validate).

Usage:
  python check_consistency.py case.yaml --allowed CODE1,CODE2,BUNDLE1
  python check_consistency.py case.yaml --allowed-file transcript_codes.txt
  python check_consistency.py case.yaml --allowed CODE1,CODE2 --strict
  python check_consistency.py case.yaml --strict --test-catalogue   # fixtures only

Exit 0 if OK; 1 if conflicts; 2 if usage error.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from case_validate import DASH, BANNED_RE, GRADE_RE, validate_case, validate_transcript_codes, validate_delivery_files


def _load_allowed(args, case: dict) -> set[str]:
    allowed = {x.strip() for x in args.allowed.split(",") if x.strip()}
    if args.allowed_file:
        allowed |= {
            ln.strip()
            for ln in Path(args.allowed_file).read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        }
    if not allowed and case.get("allowed_codes"):
        allowed = {str(x).strip() for x in case["allowed_codes"] if str(x).strip()}
    return allowed


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("case_yaml")
    ap.add_argument("--allowed", default="")
    ap.add_argument("--allowed-file", default="")
    ap.add_argument(
        "--strict",
        action="store_true",
        help="完整 MUST 校验（层次/学分/窗口/证据完成态等）；生成前推荐",
    )
    ap.add_argument(
        "--test-catalogue",
        action="store_true",
        help="启用测试用目录白名单（仅 fixtures；生产勿开）",
    )
    ap.add_argument(
        "--require-allowed",
        action="store_true",
        help="无课号集合时失败（终稿建议）",
    )
    ap.add_argument("--stage", choices=["data", "prepare", "final", "package"],
                    help="data=整理；prepare=B前就绪；final=B后正式生成；package=实际整包")
    args = ap.parse_args()
    case = yaml.safe_load(Path(args.case_yaml).read_text(encoding="utf-8"))
    allowed = _load_allowed(args, case)

    if args.require_allowed and not allowed:
        print("ERROR: provide --allowed or --allowed-file with transcript/offer codes", file=sys.stderr)
        sys.exit(2)

    if args.strict or args.stage:
        work = dict(case)
        if args.require_allowed:
            work["require_allowed_codes"] = True
        purpose = args.stage or ("final" if (work.get("delivery_status") == "已完成" or args.require_allowed) else "data")
        if purpose == "package":
            purpose = "final"
        errors = validate_case(
            work,
            allowed_codes=allowed if allowed else None,
            use_test_catalogue_whitelist=args.test_catalogue,
            purpose=purpose,
        )
        if args.stage == "package":
            base = Path(args.case_yaml).resolve().parent
            if base.name == "02_过程资料":
                base = base.parent
            errors.extend(validate_delivery_files(work, base_dir=base))
    else:
        if not allowed:
            print(
                "ERROR: provide --allowed/--allowed-file，或使用 --strict 做完整校验",
                file=sys.stderr,
            )
            sys.exit(2)
        errors = []
        for m in case.get("mappings") or []:
            strength = (m.get("strength") or "").strip()
            cell0 = str(m.get("domestic_0") or "").strip()
            if strength in {"弱", "无", "待核实"} and cell0 and cell0 not in DASH:
                errors.append(
                    f"MAPPING: strength={strength} must use domestic_0='—' in final table, "
                    f"got {cell0!r}"
                )
        errors.extend(validate_transcript_codes(case, allowed))
        for label, text in (
            ("personal_statement", case.get("personal_statement") or ""),
            ("review_reason", case.get("review_reason") or ""),
        ):
            if GRADE_RE.search(text):
                errors.append(f"GRADES: possible grade language in {label}")
            if BANNED_RE.search(text):
                errors.append(f"BANNED: disallowed wording in {label} (see templates.md)")

    if errors:
        print("FAIL")
        for e in errors:
            print("-", e)
        sys.exit(1)
    print("OK")
    sys.exit(0)


if __name__ == "__main__":
    main()
