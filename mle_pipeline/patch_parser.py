"""Unified diff parsing, protected-path filtering, and 150-line read_file windowing."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Optional

from mle_pipeline.contracts import PROTECTED_EXACT_NAMES, WindowSpec

_DIFF_PATH_RE = re.compile(r"^(?:\+\+\+ b/|--- a/)(.+)$")


@dataclass(frozen=True)
class PatchHunk:
    """Single contiguous unified-diff hunk anchored in an existing source file."""

    filepath: str
    old_string: str
    new_string: str
    old_start_line: int

    @property
    def changed_lines(self) -> int:
        return max(len(self.old_string.splitlines()), len(self.new_string.splitlines()))


def is_protected_path(filepath: str) -> bool:
    """Return True if HARNESS_README §8.2 strips or resets this path during grading."""
    if not filepath or filepath.strip() == "/dev/null":
        return True
    norm = filepath.replace("\\", "/").lstrip("./")
    if not norm or norm == "dev/null":
        return True
    parts = norm.split("/")
    basename = parts[-1]
    if basename in PROTECTED_EXACT_NAMES or basename.endswith(".pth"):
        return True
    if any(part in {"tests", "test", "testing"} for part in parts[:-1]):
        return True
    if basename.startswith("test_") or basename.endswith("_test.py"):
        return True
    return False


def parse_patch_hunks(patch_text: str) -> list[PatchHunk]:
    """Extract existing-file hunks from a unified diff, skipping deleted/new/test paths."""
    if not patch_text:
        return []

    hunks: list[PatchHunk] = []
    current_file: Optional[str] = None
    skip_current = True
    is_new_file = False
    old_start = 1
    old_lines: list[str] = []
    new_lines: list[str] = []
    in_hunk = False

    def flush() -> None:
        nonlocal old_lines, new_lines, in_hunk
        if in_hunk and current_file and not skip_current and not is_new_file:
            old_s = "\n".join(old_lines)
            new_s = "\n".join(new_lines)
            if old_s.strip() and old_s != new_s:
                hunks.append(
                    PatchHunk(
                        filepath=current_file,
                        old_string=old_s,
                        new_string=new_s,
                        old_start_line=old_start,
                    )
                )
        old_lines = []
        new_lines = []
        in_hunk = False

    for line in patch_text.splitlines():
        if line.startswith("diff --git "):
            flush()
            current_file = None
            skip_current = True
            is_new_file = False
            continue

        if line.startswith("--- "):
            flush()
            is_new_file = line.strip() == "--- /dev/null"
            continue

        if line.startswith("+++ "):
            m = _DIFF_PATH_RE.match(line)
            path = m.group(1) if m else ""
            if path == "/dev/null" or not path:
                current_file = None
                skip_current = True
            else:
                current_file = path
                skip_current = is_protected_path(path)
            continue

        if line.startswith("@@ ") and current_file is not None:
            flush()
            m_pos = re.search(r"-(\d+)(?:,\d+)?", line)
            old_start = int(m_pos.group(1)) if m_pos else 1
            in_hunk = True
            continue

        if not in_hunk or skip_current or is_new_file:
            continue

        if line.startswith("-"):
            old_lines.append(line[1:])
        elif line.startswith("+"):
            new_lines.append(line[1:])
        elif line.startswith(" "):
            old_lines.append(line[1:])
            new_lines.append(line[1:])

    flush()
    return hunks


def ensure_unique_old_string(source_text: str, hunk: PatchHunk, max_lines: int = 25) -> Optional[PatchHunk]:
    """Expand context outward if needed so old_string matches exactly once in source_text."""
    if not hunk.old_string:
        return None

    hits = source_text.count(hunk.old_string)
    if hits == 1:
        return hunk if hunk.changed_lines <= max_lines else None
    if hits == 0:
        return None

    # Expand 1 line above/below around first matching line range matching hunk.old_start_line.
    src_lines = source_text.splitlines()
    old_lines = hunk.old_string.splitlines()
    new_lines = hunk.new_string.splitlines()
    n_old = len(old_lines)

    # Locate candidate index closest to unified diff header offset.
    best_idx: Optional[int] = None
    best_dist = 10**9
    for idx in range(0, len(src_lines) - n_old + 1):
        if src_lines[idx : idx + n_old] == old_lines:
            dist = abs((idx + 1) - hunk.old_start_line)
            if dist < best_dist:
                best_dist = dist
                best_idx = idx

    if best_idx is None:
        return None

    lo = best_idx
    hi = best_idx + n_old
    for pad in range(1, 5):
        cand_lo = max(0, lo - pad)
        cand_hi = min(len(src_lines), hi + pad)
        prefix = src_lines[cand_lo:lo]
        suffix = src_lines[hi:cand_hi]
        cand_old = "\n".join(prefix + old_lines + suffix)
        cand_new = "\n".join(prefix + new_lines + suffix)
        if max(len(cand_old.splitlines()), len(cand_new.splitlines())) > max_lines:
            break
        if source_text.count(cand_old) == 1:
            return PatchHunk(
                filepath=hunk.filepath,
                old_string=cand_old,
                new_string=cand_new,
                old_start_line=cand_lo + 1,
            )
    return None


def build_read_file_response(
    source_text: str,
    filepath: str,
    focus_substring: Optional[str] = None,
    spec: WindowSpec = WindowSpec(),
) -> dict[str, object]:
    """Simulate swegemma's read_file tool JSON with 150-line / 10,000-char caps."""
    lines = source_text.splitlines()
    total_lines = len(lines)
    if total_lines == 0:
        return {
            "status": "ok",
            "filepath": filepath,
            "content": "",
            "start_line": 1,
            "end_line": 0,
            "total_lines": 0,
            "is_truncated": False,
        }

    if focus_substring and focus_substring in source_text:
        idx = source_text.find(focus_substring)
        target_start = source_text[:idx].count("\n")
        target_end = target_start + len(focus_substring.splitlines())
        target_mid = (target_start + target_end) // 2
        start_zero = max(0, target_mid - spec.max_lines // 2)
        if start_zero > target_start:
            start_zero = max(0, target_start - 10)
    else:
        start_zero = 0

    end_zero = min(total_lines, start_zero + spec.max_lines)
    if end_zero - start_zero < spec.max_lines and end_zero == total_lines:
        start_zero = max(0, total_lines - spec.max_lines)

    # Enforce HARNESS_README §6.2 10,000-char cap cleanly on line boundaries.
    selected: list[str] = []
    char_count = 0
    for line in lines[start_zero:end_zero]:
        added = len(line) + (1 if selected else 0)
        if selected and char_count + added > spec.max_chars:
            break
        if not selected and len(line) > spec.max_chars:
            selected.append(line[: spec.max_chars])
            break
        selected.append(line)
        char_count += added

    end_line = start_zero + len(selected)
    content = "\n".join(selected)
    is_truncated = end_line < total_lines or start_zero > 0

    return {
        "status": "ok",
        "filepath": filepath,
        "content": content,
        "start_line": start_zero + 1,
        "end_line": end_line,
        "total_lines": total_lines,
        "is_truncated": is_truncated,
    }


def format_read_file_observation(payload: dict[str, object]) -> str:
    """Serialize read_file JSON payload cleanly matching tool responses."""
    return json.dumps(payload, ensure_ascii=False)
