#!/usr/bin/env python3
"""EXAMPLE ONLY: Fetch UNSW handbook JSON from __NEXT_DATA__.

For other universities, see ../course-sources.md — do not assume this pattern.
预存入口失效时：换学年重试一次 → 仍失败则按 qs300/course-sources「匹配失败路径」向用户要大纲。

Usage:
  python fetch_unsw_handbook.py course COURSECODE 2026
  python fetch_unsw_handbook.py courses CODE1,CODE2 2025 -o courses.json
  python fetch_unsw_handbook.py program PROGRAMCODE 2025

COURSECODE / PROGRAMCODE 换成成绩单或 handbook 上的真实代码；下列仅为该校抓取方式示例。
"""
from __future__ import annotations

import argparse
import html as html_lib
import json
import re
import subprocess
import sys
from pathlib import Path


class HandbookFetchError(RuntimeError):
    """Structured fetch failure for Agent / caller messaging."""

    def __init__(self, code: str, url: str, reason: str, hint: str = ""):
        self.code = code
        self.url = url
        self.reason = reason
        self.hint = hint
        msg = f"{code}: {reason} ({url})"
        if hint:
            msg += f" | 建议: {hint}"
        super().__init__(msg)


HINT_COMMON = (
    "核对课号与学年；可换相邻学年重试；仍失败则向用户索取官方 syllabus/handbook PDF，"
    "勿编造课描（见 qs300-course-sources.md 匹配失败路径）"
)


def fetch_html(url: str) -> str:
    r = subprocess.run(
        ["curl", "-sL", "-A", "Mozilla/5.0", "-w", "\n%{http_code}", url],
        capture_output=True,
        text=True,
        check=False,
    )
    if r.returncode != 0:
        raise RuntimeError(f"curl failed for {url}: {r.stderr or r.returncode}")
    body = r.stdout or ""
    if "\n" in body:
        html, _, code = body.rpartition("\n")
        code = code.strip()
    else:
        html, code = body, ""
    if code and code not in {"200", "301", "302"}:
        raise RuntimeError(f"HTTP {code} for {url}")
    if not html.strip():
        raise RuntimeError(f"empty body for {url}")
    return html


def page_content(url: str) -> dict:
    try:
        html = fetch_html(url)
    except RuntimeError as e:
        raise HandbookFetchError("", url, str(e), HINT_COMMON) from e
    m = re.search(
        r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',
        html,
        re.S,
    )
    if not m:
        raise HandbookFetchError(
            "",
            url,
            "页面无 __NEXT_DATA__（可能改版、课号不存在或需登录）",
            HINT_COMMON,
        )
    try:
        return json.loads(m.group(1))["props"]["pageProps"]["pageContent"]
    except (KeyError, TypeError, json.JSONDecodeError) as e:
        raise HandbookFetchError("", url, f"__NEXT_DATA__ 解析失败: {e}", HINT_COMMON) from e


def strip_html(s: str | None) -> str:
    if not s:
        return ""
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def course_record(code: str, year: str) -> dict:
    url = f"https://www.handbook.unsw.edu.au/postgraduate/courses/{year}/{code}"
    try:
        p = page_content(url)
    except HandbookFetchError as e:
        e.code = code
        raise
    lo = p.get("unit_learning_outcomes")
    if isinstance(lo, str):
        try:
            lo = json.loads(lo)
        except json.JSONDecodeError:
            lo = []
    outcomes = []
    if isinstance(lo, list):
        outcomes = [strip_html(x.get("description")) for x in lo if isinstance(x, dict)]
    title = p.get("title")
    if not title and not p.get("description"):
        raise HandbookFetchError(code, url, "课页无标题/简介，可能课号或学年错误", HINT_COMMON)
    return {
        "code": code,
        "year": year,
        "title": title,
        "uoc": p.get("credit_points"),
        "desc": strip_html(p.get("description")),
        "outcomes": outcomes,
        "url": url,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    c1 = sub.add_parser("course", help="one course")
    c1.add_argument("code")
    c1.add_argument("year")

    c2 = sub.add_parser("courses", help="comma-separated courses → JSON")
    c2.add_argument("codes")
    c2.add_argument("year")
    c2.add_argument("-o", "--output", default="courses.json")

    p1 = sub.add_parser("program", help="program page raw pageContent keys summary")
    p1.add_argument("code")
    p1.add_argument("year")

    args = ap.parse_args()
    if args.cmd == "course":
        try:
            print(json.dumps(course_record(args.code, args.year), ensure_ascii=False, indent=2))
        except HandbookFetchError as e:
            print(str(e), file=sys.stderr)
            sys.exit(1)
    elif args.cmd == "courses":
        out = {}
        failed: list[str] = []
        for code in [x.strip() for x in args.codes.split(",") if x.strip()]:
            try:
                out[code] = course_record(code, args.year)
                print(code, "ok", out[code]["title"], file=sys.stderr)
            except Exception as e:  # noqa: BLE001
                failed.append(code)
                print(code, "FAIL", e, file=sys.stderr)
        Path(args.output).write_text(
            json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print("wrote", args.output, f"({len(out)} ok, {len(failed)} failed)")
        if failed:
            print(
                "HINT: 失败课号勿编造简介；换学年或向用户要官方大纲。失败:",
                ", ".join(failed),
                file=sys.stderr,
            )
            sys.exit(1)
    elif args.cmd == "program":
        url = f"https://www.handbook.unsw.edu.au/postgraduate/programs/{args.year}/{args.code}"
        try:
            p = page_content(url)
        except HandbookFetchError as e:
            e.code = args.code
            print(str(e), file=sys.stderr)
            sys.exit(1)
        print(
            json.dumps(
                {
                    "title": p.get("title"),
                    "credit_points": p.get("credit_points"),
                    "asced_broad": p.get("asced_broad"),
                    "description": strip_html(p.get("description"))[:2000],
                    "url": url,
                },
                ensure_ascii=False,
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
