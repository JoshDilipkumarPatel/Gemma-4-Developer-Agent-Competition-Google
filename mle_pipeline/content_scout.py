"""Materialize and validate the compact runtime BM25+AST content-scout skill."""

from __future__ import annotations

from pathlib import Path

LOCATE_SOURCE_PATH = Path(__file__).resolve().with_name("locate_script.py")

CONTENT_SCOUT_SKILL_MD = """---
name: content-scout
description: Fast offline runtime BM25 and AST window locator over /workspace returning compact candidate paths and <=150-line ranges under 1 KB. Use once before broad grepping.
---

# content-scout

Pure-stdlib BM25 + AST line-range locator over repository Python files (including `docs_src/`). Returns compact one-line entries (`score`, `path`, `symbol`, `Lstart-Lend`) so you can inspect the target cleanly with one bounded `read_file` call without triggering history compaction.

## How to call

Call `run_skill_script` once with key identifiers, error text, or summary keywords from the issue:

- `skill_name`: `content-scout`
- `file_path`: `scripts/locate.py`
- `args`: `["--top", "12", "<key symbols and words from issue>"]`

If running via shell inside `/workspace`, run directly with `python3` — never create scratch files inside `/workspace` to pass the query.

## How to act on output

1. Open rank 1 to 3 using `read_file` with the exact `start_line` and `end_line` printed (`<= 150` lines).
2. If rank 1 does not match the behavior, fall back once to `git grep -n "<exact_symbol>"` and stop locating.
3. Never call `content-scout` more than twice per task.
"""


def get_locate_script_text() -> str:
    """Load the backslash-free runtime locator script text."""
    text = LOCATE_SOURCE_PATH.read_text(encoding="utf-8")
    if chr(92) in text:
        raise ValueError("locate_script.py must stay strictly backslash-free")
    compile(text, str(LOCATE_SOURCE_PATH), "exec")
    return text


def validate_skill_texts(skill_md: str, locate_py: str) -> None:
    """Enforce zero-backslash, zero-brace, frontmatter, and AST compilation checks."""
    if not skill_md.startswith("---\nname: content-scout\n"):
        raise ValueError("SKILL.md must begin with content-scout YAML frontmatter")
    for label, txt in (("SKILL.md", skill_md), ("locate.py", locate_py)):
        if chr(92) in txt:
            raise ValueError(f"{label} contains forbidden backslash character")
    if "{" in skill_md or "}" in skill_md:
        raise ValueError("SKILL.md contains braces that ADK may try to interpolate")
    compile(locate_py, "locate.py", "exec")


def write_content_scout_skill(skill_root: Path) -> dict[str, int]:
    """Write `skills/content-scout/SKILL.md` and `scripts/locate.py` atomically."""
    locate_py = get_locate_script_text()
    validate_skill_texts(CONTENT_SCOUT_SKILL_MD, locate_py)

    scripts_dir = skill_root / "scripts"
    scripts_dir.mkdir(parents=True, exist_ok=True)
    skill_md_path = skill_root / "SKILL.md"
    locate_path = scripts_dir / "locate.py"

    skill_md_path.write_text(CONTENT_SCOUT_SKILL_MD, encoding="utf-8", newline="\n")
    locate_path.write_text(locate_py, encoding="utf-8", newline="\n")
    return {
        "skill_md_bytes": len(skill_md_path.read_bytes()),
        "locate_py_bytes": len(locate_path.read_bytes()),
    }
