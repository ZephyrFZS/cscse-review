#!/usr/bin/env bash
# Operator-side only. The destination must be a new directory outside the repo.
set -euo pipefail
repo=$(cd "$(dirname "$0")/../../../.." && pwd -P)
case_id=${1:?case ID}
group=${2:?A, B or C}
dest=${3:?new workspace path}
[[ "$case_id" =~ ^(E0[1-6]|E01-negative|P4)$ && "$group" =~ ^[ABC]$ ]] || exit 2
src="$repo/docs/v2/evals/datasets/$case_id/agent_input"
[[ -d "$src" ]] || exit 2
parent=$(cd "$(dirname "$dest")" && pwd -P)
[[ "$parent/" != "$repo/"* ]] || { echo 'Choose a destination outside the repository' >&2; exit 2; }
mkdir -m 700 "$dest"
mkdir "$dest/input" "$dest/output"
if [[ "$case_id" != E06 ]]; then
    cp -R "$src/materials" "$dest/input/"
fi
if [[ "$group" != A ]]; then
    skills="$dest/.agents/skills"
    mkdir -p "$skills"
    temp=$(mktemp -d)
    if [[ "$group" == B ]]; then
        pin=f072f1259367f37c9c14671fdc0f5db7d4baaf04
        git -C "$repo" archive --prefix=cscse-review/ "$pin" SKILL.md README.md LICENSE agents/openai.yaml reference.md templates.md course-sources.md qs300-course-sources.md examples.md scripts/case.example.yaml scripts/check_consistency.py scripts/fetch_unsw_handbook.py scripts/build_review_docx.py | tar -xf - -C "$skills"
    else
        python3 "$repo/scripts/package_skill.py" "$temp/skill.zip"
        unzip -q "$temp/skill.zip" -d "$skills"
    fi
fi
echo "$dest"
