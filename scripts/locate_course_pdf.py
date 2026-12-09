#!/usr/bin/env python3
"""Find candidate course pages in a locally downloaded official PDF."""
import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path


def pdf_pages(path):
    with path.open("rb") as f:
        if not f.read(1024).lstrip().startswith(b"%PDF-"):
            raise ValueError("输入不是 PDF；可能下载了登录页或错误页")
    binary = shutil.which("pdftotext")
    if binary:
        proc = subprocess.run([binary, "-enc", "UTF-8", str(path.resolve()), "-"],
                              check=True, capture_output=True, timeout=90)
        return proc.stdout.decode("utf-8", "replace").split("\f")
    try:
        from pypdf import PdfReader
    except ImportError as e:
        raise RuntimeError("未找到 pdftotext 或 pypdf；改用客户端可用的 PDF 阅读器逐页定位") from e
    return [page.extract_text() or "" for page in PdfReader(path).pages]


def locate(pages, codes, limit=8):
    results = {}
    ranks = {"entry": 0, "heading": 1, "mention": 2}
    for code in dict.fromkeys(c.upper() for c in codes):
        token = re.compile(rf"(?<![A-Z0-9]){re.escape(code)}(?![A-Z0-9])", re.I)
        heading = re.compile(rf"^\s*{re.escape(code)}(?=\s|[:：]|$)", re.I)
        hits = []
        for page, body in enumerate(pages, 1):
            lines = body.splitlines()
            occurrences = []
            for i, line in enumerate(lines):
                if not token.search(line):
                    continue
                kind = "heading" if heading.match(line) is not None else "mention"
                if kind == "heading":
                    # Genuine syllabus entries outrank repeated mentions in programme tables.
                    after = " ".join(lines[i+1:i+8])
                    if re.search(r"(?i)this information is for|course content|课程内容|課程內容", after):
                        kind = "entry"
                occurrences.append((i, kind))
            if occurrences:
                i, kind = min(occurrences, key=lambda hit: ranks[hit[1]])
                context = " ".join(" ".join(x.split()) for x in lines[max(0, i-1):i+5]).strip()[:360]
                hits.append({"page": page, "kind": kind, "preview": context})
        results[code] = sorted(hits, key=lambda hit: ranks[hit["kind"]])[:limit]
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, help="已从官方站下载的 PDF（不联网）")
    parser.add_argument("codes", nargs="+")
    args = parser.parse_args()
    try:
        pages = pdf_pages(args.pdf)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as e:
        parser.exit(2, f"PDF 无法提取：{e}\n")
    if not any(p.strip() for p in pages):
        parser.exit(2, "PDF 没有可提取文字；可能是扫描件，先用可用的 OCR 核对候选页。\n")
    print(json.dumps(locate(pages, args.codes), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
