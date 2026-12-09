"""Check local official-archive handoff integrity; does not certify source content."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit


def check_handoff(index_file, required_sessions=()):
    index = index_file.resolve()
    rows = json.loads(index.read_text(encoding="utf-8"))["archives"]
    result = {}
    if not rows:
        raise ValueError("档案清单为空")
    for row in rows:
        name, session = row["file"], row["academic_session"]
        match = re.fullmatch(r"(20\d\d)/(\d\d)", session)
        if not match or (int(match[1]) + 1) % 100 != int(match[2]) or session in result:
            raise ValueError(f"无效或重复的学年：{session}")
        url = urlsplit(row["source"])
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            raise ValueError(f"{session} 缺少可复核的 HTTPS 原始出处")
        if Path(name).name != name or Path(name).suffix.lower() != ".pdf":
            raise ValueError("档案文件名必须为本目录 PDF，不接受路径")
        pdf = index.parent / name
        if pdf.resolve().parent != index.parent:
            raise ValueError(f"{session} 路径离开档案目录")
        with pdf.open("rb") as stream:
            if not stream.read(8).startswith(b"%PDF-"):
                raise ValueError(f"{session} 不是 PDF")
            stream.seek(0)
            if hashlib.file_digest(stream, "sha256").hexdigest() != row["sha256"].lower():
                raise ValueError(f"{session} 档案校验值不一致")
        result[session] = {"path": str(pdf.resolve()), "source": row["source"]}
    for session in required_sessions:
        if session not in result:
            raise ValueError(f"未交接 {session} 原件")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--require", action="append", default=[])
    args = parser.parse_args()
    try:
        result = check_handoff(args.manifest, args.require)
    except (OSError, ValueError, KeyError, TypeError) as e:
        parser.exit(2, f"档案交接未通过：{e}\n")
    print(json.dumps({"status": "integrity_checked_only", "archives": result}, ensure_ascii=False, indent=2))
