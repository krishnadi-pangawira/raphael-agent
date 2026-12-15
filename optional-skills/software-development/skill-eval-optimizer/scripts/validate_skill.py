#!/usr/bin/env python3
import sys
import re
from pathlib import Path

def validate(skill_dir):
    p = Path(skill_dir).resolve()
    skill_md = p / "SKILL.md"
    if not skill_md.exists():
        print(f"FAIL: Missing {skill_md}")
        return False

    content = skill_md.read_text(encoding="utf-8")
    if not content.startswith("---"):
        print("FAIL: SKILL.md must start with ---")
        return False

    match = re.search(r"^---\n(.*?)\n---\n", content, re.DOTALL)
    if not match:
        print("FAIL: Cannot parse YAML frontmatter boundaries")
        return False

    fm = match.group(1)
    name_m = re.search(r"^name:\s*([^\s#]+)", fm, re.MULTILINE)
    desc_m = re.search(r"^description:\s*[\"']?(.*?)[\"']?$", fm, re.MULTILINE)

    if not name_m:
        print("FAIL: Missing 'name' field")
        return False
    if not desc_m:
        print("FAIL: Missing 'description' field")
        return False

    name = name_m.group(1).strip()
    desc = desc_m.group(1).strip()

    if len(desc) > 60:
        print(f"WARN: Description is {len(desc)} chars (ideal <= 60 chars for index window): '{desc}'")
    else:
        print(f"PASS: Description length ({len(desc)} chars) within 60 char budget.")

    print(f"OK: Skill '{name}' passed structural checks.")
    return True

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: validate_skill.py <path-to-skill-dir>")
        sys.exit(1)
    success = validate(sys.argv[1])
    sys.exit(0 if success else 1)
