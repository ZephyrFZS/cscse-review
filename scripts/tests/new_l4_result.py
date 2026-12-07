#!/usr/bin/env python3
"""Scaffold an L4 agent-results run file from TEMPLATE.

Usage:
  python3 new_l4_result.py P1 C cursor
  python3 new_l4_result.py P2 A codex --date 20261207

Does NOT mark the run as executed — only creates a draft sheet.
"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "docs" / "v2" / "evals" / "agent-results" / "TEMPLATE.md"
RUNS = ROOT / "docs" / "v2" / "evals" / "agent-results" / "runs"
SCORECARD = ROOT / "docs" / "v2" / "evals" / "scorecard.md"

GROUPS = {"A": "A 无 Skill", "B": "B V1", "C": "C V2"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("playbook", help="P1|P2|P3|P4")
    ap.add_argument("group", choices=sorted(GROUPS), help="A|B|C")
    ap.add_argument("client", help="cursor|codex|claude|workbuddy|...")
    ap.add_argument("--date", default=date.today().strftime("%Y%m%d"))
    args = ap.parse_args()

    pb = args.playbook.upper()
    if not pb.startswith("P"):
        pb = "P" + pb
    client = args.client.lower().replace(" ", "")
    name = f"{pb}-{args.group}-{client}-{args.date}.md"
    RUNS.mkdir(parents=True, exist_ok=True)
    out = RUNS / name
    if out.exists():
        print(f"exists: {out}")
        return 1

    body = TEMPLATE.read_text(encoding="utf-8")
    body = body.replace("- 剧本：P1 / P2 / P3 / P4（删掉不用的）", f"- 剧本：{pb}")
    body = body.replace("- 客户端：", f"- 客户端：{client}")
    body = body.replace(
        "- 对照分组：A 无 Skill / B V1 / C V2",
        f"- 对照分组：{GROUPS[args.group]}",
    )
    body = body.replace("- 日期：", f"- 日期：{args.date}")
    body += "\n\n## 记分卡（粘贴自 scorecard）\n\n"
    if SCORECARD.is_file():
        # 只附路径，避免重复维护两份长表
        body += f"请打开并勾选：`docs/v2/evals/scorecard.md`\n"
    body += "\n## 框架状态\n\n- 本文件由 `new_l4_result.py` 生成，**尚未执行评测**。\n"

    out.write_text(body, encoding="utf-8")
    print("wrote", out.relative_to(ROOT))
    print("next: run playbook, fill scorecard, update agent-results/STATUS.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
