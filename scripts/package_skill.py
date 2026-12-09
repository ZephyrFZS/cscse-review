"""Build a reproducible end-user ZIP, using explicit runtime dependencies only."""
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "SKILL.md", "LICENSE", "VERSION", "agents/openai.yaml",
    "reference.md", "course-sources.md", "qs300-course-sources.md", "templates.md", "examples.md",
    "references/workflow.md", "references/case-schema.md", "references/exceptions.md",
    "references/fuzzy-target.md", "references/client-adapters.md", "references/quickstart.md",
    "scripts/case.example.yaml", "scripts/case.complete.example.yaml", "scripts/build_review_docx.py", "scripts/case_validate.py",
    "scripts/check_consistency.py", "scripts/fetch_unsw_handbook.py", "scripts/locate_course_pdf.py", "scripts/check_course_archives.py",
)


def build(output):
    with ZipFile(output, "x") as archive:
        for name in FILES:
            info = ZipInfo("cscse-review/" + name)
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (ROOT / name).read_bytes(), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
