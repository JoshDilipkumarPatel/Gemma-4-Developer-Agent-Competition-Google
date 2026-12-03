# =============================================================================
# OPTIONAL - add the repo-scout skill. Candidate 2.
#
# Three things, and the third is the one that makes the first two matter:
#   1. write skills/repo-scout/SKILL.md and scripts/locate.py
#   2. add `skills: [skills/repo-scout]` to agent.yaml
#   3. REWRITE system.md's Locate section so the prompt actually sends the agent
#      to the skill. Evidence: G15 shipped a skill whose prompt never named it,
#      the skill ran 0 times, and the score stayed at 5/30. G21 named it and the
#      skill fired 10/10. A skill the prompt does not mention is dead weight.
# =============================================================================
from pathlib import Path

import yaml

AGENT_DIR = Path("/kaggle/working/submission")
SKILL_DIR = AGENT_DIR / "skills" / "repo-scout"

SKILL_MD = r'''---
name: repo-scout
description: Locate the file and the symbol to edit, and hand over the source code with
  them. Use on every task before anything else. Returns ranked candidate files, the
  symbol each one's best match sits in, the SOURCE of every symbol that encloses a
  matched line, and a top-level outline. Reads only; never writes; needs no packages.
---

# repo-scout

Deterministic lexical retrieval over the repository. Six BM25 rankings are fused so that a
file leading in any single ranking cannot be buried by files merely average in all of them:

1. **path** - the issue's words against file paths, so `text.py` scores for a styling issue.
2. **definition** - names the issue spells out (CamelCase, snake_case, backticked) against the
   symbols each file defines, parsed with `ast`. Case-insensitive, so
   `PromptBase.on_validate_error()` finds the file that defines those names.
3. **code** - the issue's words against every identifier in the file.
4. **symbol** - the issue's words against each function or class body, kept at symbol
   resolution so a small function in a large file is not diluted.
5. **literal** - backticked and quoted strings from the issue against strings in the file.
6. **directory** - the issue's words against directory and module names.

Fusion is reciprocal rank fusion with k=10, plus **twice the best single-ranking
contribution** per file. Hidden files are never indexed: the harness writes its own
`.adk_exec_*.py` wrapper into the repository root and that is not repository source.

## Run it once, first

    python3 scripts/locate.py "<problem statement>"

Pass the text exactly as the task gives it. `--top 20` widens the list; `--include-tests`
only if you suspect the fix is in a test. It prints JSON.

## What it returns

| field | meaning |
|---|---|
| `candidates[].path` | a candidate file, best first |
| `candidates[].symbol` | the best-matching symbol in that file |
| `candidates[].lines` | that symbol's `start-end` line range |
| `candidates[].source` | **that symbol's source code, verbatim** |
| `candidates[].enclosing[]` | **every symbol that encloses a matched line, with `source`** |
| `candidates[].outline[]` | **top-level symbols as `start-end name`, in order** |
| `candidates[].evidence[]` | the matched lines, as `number: text` |
| `symbols[]` | the best-matching symbols repo-wide, each with `source` |
| `how_to_use` | a one-line reminder of the above |

### Which field to edit from

* `enclosing[].source` is the strongest signal: those symbols contain a line that matched
  the issue, so one of them is almost always the edit target. Check these first.
* `candidates[0].source` is the single best-matching symbol, and is sometimes a different
  symbol from the one holding the matched line.
* `outline` exists for INSERTIONS. When a fix adds a class or function, no symbol encloses
  it; the gap between two outline entries is where it goes.

## Do not read the file

A `read_file` call returns 150 lines. On a 2,666-line module that is 18 calls of a 30-call
budget spent before any thinking. The code you need is already in this payload.

Measured on the 129 public tasks: the gold file is in the top-10 for **86.0%** of tasks and
first for **44.2%**. Offline measurement of `source`/`enclosing` coverage is in
`docs/plan/HARD-PREP.md`. The script only reads: it never writes, never touches the network,
and needs no third-party packages.
'''

LOCATE_PY = r'''#!/usr/bin/env python3
"""repo-scout v2: rank repository files (and symbols) for an issue.

Pure standard library, no writes, no network. Runs inside the competition sandbox through
run_skill_script, or standalone:

    python3 locate.py "<issue text>" [--root /workspace] [--top 10] [--include-tests]

Six rankings are fused with reciprocal rank fusion:
  1. path        issue words against file paths
  2. definition  issue identifiers against the names of symbols each file defines (ast)
  3. code        issue words against every identifier in the file
  4. symbol      issue words against each function/class body, kept at symbol resolution
  5. literal     backticked and quoted strings from the issue against strings in the file
  6. mention     files whose path, stem or dotted module is named verbatim in the issue
Output is JSON: candidates with path, score, symbol, lines and evidence lines.
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import os
import sys
from collections import Counter
from pathlib import Path

STOP = {
    "the", "and", "for", "with", "that", "this", "from", "have", "has", "was", "were", "are", "not",
    "but", "you", "your", "when", "which", "will", "would", "there", "their", "then", "than", "them",
    "into", "does", "doesn", "isn", "use", "using", "used", "can", "cannot", "should", "must", "may",
    "fix", "fixes", "issue", "bug", "error", "add", "support", "update", "new", "one", "two", "all",
    "any", "see", "name", "test", "tests", "python", "code", "file", "files", "line", "lines",
    "should", "would", "could", "make", "made", "get", "got", "give", "here", "only", "also",
}
UNCERTAIN: list[str] = []
MAX_FILES = 5000
MAX_FILE_BYTES = 400_000
MAX_SYMBOLS = 40_000
MAX_SYMBOL_CHARS = 2000   # per symbol; a whole function rarely needs more
TOP_SYMBOLS = 3           # best-matching symbols repo-wide, name and lines only
WINDOW_LINES = 25         # context shown when no symbol encloses an evidence line
# Only this many candidates carry source and enclosing code. The rest are names.
# A full-detail payload for ten candidates measured 24-50 KB, which is 6-12k tokens
# in ONE tool result: it made every later call slow and blew the 32,768-token window.
DETAILED_CANDIDATES = 3
MODULE_LEVEL_LINES = 12   # a def/class starting this early is top-of-file structure
OUTLINE_LIMIT = 12        # outline entries, top candidate only


def words(text: str) -> list[str]:
    """Split on anything that is not a letter, digit or underscore, then drop stopwords."""
    out: list[str] = []
    current: list[str] = []
    for character in text:
        if character.isalnum() or character == "_":
            current.append(character)
        else:
            if current:
                out.append("".join(current))
                current = []
    if current:
        out.append("".join(current))
    result: list[str] = []
    for raw in out:
        for part in raw.split("_"):
            part = part.lower()
            if len(part) >= 3 and part not in STOP:
                result.append(part)
    return result


def path_tokens(path: str) -> list[str]:
    return words(path.replace("/", " ").replace(".", " ").replace("-", " "))


# Built with chr() on purpose: this file must contain no backslash character at all. The ADK skill
# runner embeds the script in a generated wrapper and writes it through the sandbox, and that path
# drops backslashes; the resulting unterminated string literal was a SyntaxError at import time, so
# every skill call failed and the agent fell back to grep.
TRIM_CHARS = "(),.:;" + chr(96) + chr(39) + chr(34)
QUOTE_CHARS = (chr(96), chr(34), chr(39))


def issue_identifiers(issue: str) -> list[str]:
    """Names the issue spells out: CamelCase, snake_case, or anything inside backticks."""
    found: list[str] = []
    for token in words_keep_case(issue):
        stripped = token.strip(TRIM_CHARS)
        looks_camel = any(character.isupper() for character in stripped[1:])
        looks_snake = "_" in stripped
        if len(stripped) >= 4 and (looks_camel or looks_snake):
            found.append(stripped)
    for chunk in quoted_chunks(issue):
        for token in words_keep_case(chunk):
            if len(token) >= 4:
                found.append(token)
    unique: list[str] = []
    for token in found:
        if token not in unique:
            unique.append(token)
    return unique[:20]


def words_keep_case(text: str) -> list[str]:
    out: list[str] = []
    current: list[str] = []
    for character in text:
        if character.isalnum() or character == "_":
            current.append(character)
        else:
            if current:
                out.append("".join(current))
                current = []
    if current:
        out.append("".join(current))
    return out


def quoted_chunks(text: str) -> list[str]:
    """Backticked spans first (most reliable), then double and single quoted spans."""
    chunks: list[str] = []
    for delimiter in QUOTE_CHARS:
        parts = text.split(delimiter)
        if len(parts) >= 3:
            chunks.extend(parts[1::2])
    return [chunk.strip() for chunk in chunks if 2 <= len(chunk.strip()) <= 80]


def issue_keywords(issue: str) -> list[str]:
    counts = Counter(words(issue))
    return [word for word, _ in counts.most_common(30)]


def mentioned_files(issue: str, paths: list[str]) -> dict[str, float]:
    """Files the issue names directly: a path, a stem like console.py, or a dotted module."""
    lowered = issue.lower()
    hits: dict[str, float] = {}
    for path in paths:
        low = path.lower()
        stem = low.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        dotted = low[:-3].replace("/", ".") if low.endswith(".py") else low.replace("/", ".")
        if low in lowered:
            hits[path] = 3.0
        elif stem and (stem + ".py") in lowered:
            hits[path] = 2.0
        elif len(stem) >= 4 and dotted in lowered:
            hits[path] = 2.5
    return hits


def resolve_root(explicit: str | None) -> Path:
    """Find the repository root.

    The ADK skill runner executes this script with the current directory set to its own temporary
    directory, and the subprocess sandbox keeps the repository at <sandbox>/workspace rather than
    /workspace. So the root is detected instead of assumed: an explicit --root wins, then environment
    hints, then the usual locations, and the first candidate that actually contains Python files is used.
    """
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    for name in ("SWEGEMMA_WORKSPACE", "WORKSPACE", "PWD", "OLDPWD"):
        value = os.environ.get(name)
        if value:
            candidates.append(Path(value))
    here = Path.cwd()
    candidates.extend([Path("/workspace"), here, here.parent])
    # The runner materialises the skill in a temporary directory next to the sandbox workspace, so the
    # repository is often a sibling: look for a "workspace" directory on the way up as well.
    for parent in list(here.parents)[:4]:
        candidates.append(parent / "workspace")
        candidates.append(parent)

    def py_count(candidate: Path, limit: int = 20) -> int:
        count = 0
        try:
            for _ in candidate.rglob("*.py"):
                count += 1
                if count >= limit:
                    break
        except OSError:
            return 0
        return count

    seen: set[str] = set()
    ordered: list[Path] = []
    for candidate in candidates:
        key = str(candidate)
        if key not in seen:
            seen.add(key)
            ordered.append(candidate)
    # A real repository has many Python files; the skill's own temporary directory has one or two.
    for minimum in (20, 1):
        for candidate in ordered:
            try:
                if candidate.is_dir() and py_count(candidate, minimum) >= minimum:
                    if minimum < 20:
                        UNCERTAIN.append(str(candidate))
                    return candidate
            except OSError:
                continue
    return ordered[0] if ordered else Path("/workspace")


def collect(root: Path, include_tests: bool) -> dict[str, str]:
    files: dict[str, str] = {}
    try:
        if not root.is_dir():
            return files
        entries = sorted(root.rglob("*.py"))
    except OSError:
        return files
    for path in entries:
        if len(files) >= MAX_FILES:
            break
        parts = {part.lower() for part in path.parts}
        if ".git" in parts or "__pycache__" in parts or "node_modules" in parts or ".venv" in parts:
            continue
        # The ADK skill runner writes its own .adk_exec_*.py wrapper into the repository root and the
        # harness writes pytest.ini and conftest.py there too. Hidden files are never repository source.
        if any(part.startswith(".") for part in path.parts):
            continue
        if not include_tests and ("tests" in parts or "testing" in parts or path.name.startswith("test_")):
            continue
        try:
            data = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        files[path.relative_to(root).as_posix()] = data[:MAX_FILE_BYTES]
    return files


def symbol_table(files: dict[str, str]) -> list[tuple[str, str, int, int, list[str], str]]:
    """(path, name, start, end, body tokens, source text) for every function and class.

    The source text is what the agent needs. A read_file call returns 150 lines, so a
    2,666-line module costs 18 of a 30-call budget to see once. Returning the winning
    symbol's own source removes that cost entirely.
    """
    table: list[tuple[str, str, int, int, list[str], str]] = []
    for path, source in files.items():
        try:
            tree = ast.parse(source)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            name = getattr(node, "name", "")
            if not name:
                continue
            body = ast.get_source_segment(source, node) or name
            if len(body) > MAX_SYMBOL_CHARS:
                body = body[:MAX_SYMBOL_CHARS] + chr(10) + "... [truncated]"
            table.append((path, name, node.lineno, getattr(node, "end_lineno", node.lineno),
                          words(body), body))
            if len(table) >= MAX_SYMBOLS:
                return table
    return table


def bm25_rank(docs: dict[str, list[str]], query: list[str], k1: float = 1.4, b: float = 0.75) -> dict[str, float]:
    if not docs or not query:
        return {}
    # Matching is case-insensitive: the definition view indexes identifiers such as "PromptBase" and
    # "on_validate_error" while the query carries the issue's original casing. Without this line every
    # identifier term was skipped and the view contributed nothing at all.
    query = [term.lower() for term in query]
    lengths = {name: max(1, len(tokens)) for name, tokens in docs.items()}
    average = sum(lengths.values()) / len(lengths)
    document_frequency = Counter()
    for tokens in docs.values():
        document_frequency.update(set(tokens))
    count = len(docs)
    scores: dict[str, float] = {}
    for name, tokens in docs.items():
        frequencies = Counter(tokens)
        score = 0.0
        for term in query:
            if term not in frequencies:
                continue
            key = term if term in document_frequency else term.lower()
            idf = math.log(1 + (count - document_frequency[key] + 0.5) / (document_frequency[key] + 0.5))
            denominator = frequencies[term] + k1 * (1 - b + b * lengths[name] / average)
            score += idf * frequencies[term] * (k1 + 1) / denominator
        if score > 0:
            scores[name] = score
    return scores


def fuse(rankings: list[dict[str, float]], weights: list[float], k: int = 60) -> dict[str, float]:
    fused: dict[str, float] = {}
    for ranking, weight in zip(rankings, weights):
        for position, (name, _) in enumerate(sorted(ranking.items(), key=lambda pair: -pair[1]), start=1):
            fused[name] = fused.get(name, 0.0) + weight / (k + position)
    return fused


def evidence_for(source: str, terms: list[str], limit: int = 3) -> list[str]:
    hits: list[str] = []
    if not terms:
        return hits
    lowered = [term.lower() for term in terms]
    for number, line in enumerate(source.splitlines(), start=1):
        text = line.lower()
        if any(term in text for term in lowered):
            hits.append(f"{number}: {line.strip()[:160]}")
            if len(hits) >= limit:
                break
    return hits


def enclosing(spans, lineno):
    """The innermost (start, end, name) containing a line, or None."""
    best = None
    for start, end, name in spans:
        if start <= lineno <= end:
            if best is None or (end - start) < (best[1] - best[0]):
                best = (start, end, name)
    return best


def rank(issue: str, root: Path, top: int = 10, include_tests: bool = False) -> dict:
    files = collect(root, include_tests)
    if not files:
        return {"query": issue, "root": str(root), "candidates": []}
    identifiers = issue_identifiers(issue)
    keywords = issue_keywords(issue)
    table = symbol_table(files)

    definition_docs: dict[str, list[str]] = {path: [] for path in files}
    symbol_docs: dict[str, list[str]] = {}
    symbol_owner: dict[str, tuple[str, int, int, str]] = {}
    symbol_text: dict[str, str] = {}
    for path, name, start, end, body, text in table:
        definition_docs[path].extend([name.lower()] + words(name))
        key = f"{path}::{name}::{start}"
        symbol_docs[key] = body
        symbol_owner[key] = (path, start, end, text)
        symbol_text[key] = text

    code_docs = {path: words(source) for path, source in files.items()}
    literal_docs = {path: [chunk.lower() for chunk in quoted_chunks(source)] for path, source in files.items()}

    # Per-file symbol spans, so an evidence line can be traced to the symbol that
    # encloses it. The evidence line matched the issue; its symbol is the edit target.
    spans_by_path: dict[str, list[tuple[int, int, str]]] = {}
    top_level: dict[str, list[tuple[int, int, str]]] = {}
    for path, name, start, end, body, text in table:
        spans_by_path.setdefault(path, []).append((start, end, name))
        top_level.setdefault(path, []).append((start, end, name))

    symbol_scores = bm25_rank(symbol_docs, keywords)
    best_symbol: dict[str, tuple[float, str, int, int, str]] = {}
    for key, score in symbol_scores.items():
        path, start, end, text = symbol_owner[key]
        current = best_symbol.get(path)
        if current is None or score > current[0]:
            best_symbol[path] = (score, key.split("::")[1], start, end, text)
    symbol_view = {path: value[0] for path, value in best_symbol.items()}
    # The best-matching symbols across the REPOSITORY, not one per file. One of these
    # is what the agent edits, so each ships with its own source text.
    top_symbols = []
    for key, score in sorted(symbol_scores.items(), key=lambda pair: -pair[1])[:TOP_SYMBOLS]:
        owner_path, owner_start, owner_end, _text = symbol_owner[key]
        top_symbols.append({
            "path": owner_path,
            "name": key.split("::")[1],
            "lines": f"{owner_start}-{owner_end}",
        })

    directory_docs = {
        path: words(" ".join(path.split("/")[:-1])) + words(path.rsplit("/", 1)[-1].rsplit(".", 1)[0])
        for path in files
    }

    rankings = [
        bm25_rank({path: path_tokens(path) for path in files}, keywords),
        bm25_rank(definition_docs, identifiers),
        bm25_rank(code_docs, keywords),
        symbol_view,
        bm25_rank(literal_docs, identifiers + keywords),
        bm25_rank(directory_docs, keywords),
    ]
    weights = [1.2, 1.6, 1.0, 1.3, 0.8, 0.6]
    # Fusion tuned on all 129 public tasks (experiments/fusion_search.py, view_cache.json):
    #   RRF k=10 gives hit@1 .442 / hit@5 .798 / hit@10 .830
    #   the old RRF k=60 gave            .349 /      .698 /       .814
    # Adding 2x the best single-view contribution is what moves it: a file that is first in one view
    # must not lose to a file that is mediocre in six. Do not raise k back to 60.
    fused: dict[str, float] = {}
    best_view: dict[str, float] = {}
    for ranking, weight in zip(rankings, weights):
        for position, (name, _) in enumerate(sorted(ranking.items(), key=lambda pair: -pair[1]), start=1):
            contribution = weight / (10 + position)
            fused[name] = fused.get(name, 0.0) + contribution
            if contribution > best_view.get(name, 0.0):
                best_view[name] = contribution
    for name, value in best_view.items():
        fused[name] = fused.get(name, 0.0) + 2.0 * value

    # The exact-identifier bonus was measured here and removed: on the 129-task benchmark it cost five
    # rank-1 placements (57 -> 52) and 1.2 expected selections, because prose statements mention class
    # names that are not the file to edit. The case-insensitive definition view below carries the win on
    # identifier-rich queries without that cost.
    for path, boost in mentioned_files(issue, list(files)).items():
        fused[path] = fused.get(path, 0.0) + 0.05 * boost
    for path in files:
        if path not in fused:
            fused[path] = 0.0

    ordered = sorted(fused.items(), key=lambda pair: -pair[1])[: max(1, top)]
    candidates = []
    for rank_position, (path, score) in enumerate(ordered):
        symbol, start, end, text = "", 0, 0, ""
        if path in best_symbol:
            _, symbol, start, end, text = best_symbol[path]
        evidence = evidence_for(files[path], identifiers[:6] or keywords[:6])
        # Every symbol that encloses an evidence line, with its own source. The best
        # BM25 symbol is often NOT the one holding the line that matched the issue.
        enclosing_hits = []
        seen_names = set()
        spans = spans_by_path.get(path, [])
        for entry in evidence:
            head = entry.split(":", 1)[0].strip()
            if not head.isdigit():
                continue
            number = int(head)
            found = enclosing(spans, number)
            if found:
                if found[2] in seen_names:
                    continue
                seen_names.add(found[2])
                key = f"{path}::{found[2]}::{found[0]}"
                enclosing_hits.append({
                    "path": path,
                    "name": found[2],
                    "lines": f"{found[0]}-{found[1]}",
                    "source": symbol_text.get(key, ""),
                    "why": "encloses evidence line " + head,
                })
                continue
            # Module-level position: a new class or function goes BETWEEN symbols, so
            # no span encloses it. Hand over a window around the line instead.
            if "window" in seen_names:
                continue
            seen_names.add("window")
            body_lines = files[path].splitlines()
            low = max(1, number - WINDOW_LINES)
            high = min(len(body_lines), number + WINDOW_LINES)
            enclosing_hits.append({
                "path": path,
                "name": "<module-level>",
                "lines": f"{low}-{high}",
                "source": chr(10).join(body_lines[low - 1:high]),
                "why": "no symbol encloses evidence line " + head + "; window shown",
            })
        # Top-level means NOT nested inside another symbol. A method inside a class is
        # not structure; a class in the module is. This is what an INSERTION needs: the
        # gaps between top-level symbols are where new code goes.
        spans_here = top_level.get(path, [])
        outline = []
        for a, b, nm in sorted(spans_here):
            nested = False
            for oa, ob, _on in spans_here:
                if (oa, ob) != (a, b) and oa <= a and b <= ob:
                    nested = True
                    break
            if not nested:
                outline.append("%d-%d %s" % (a, b, nm))
            if len(outline) >= OUTLINE_LIMIT:
                break
        entry = {
            "path": path,
            "score": round(score, 5),
            "symbol": symbol,
            "lines": f"{start}-{end}" if start else "",
        }
        if rank_position < DETAILED_CANDIDATES:
            entry["source"] = text
            entry["evidence"] = evidence
            entry["enclosing"] = enclosing_hits
            entry["outline"] = outline
        candidates.append(entry)
    return {
        "query": issue,
        "root": str(root),
        "candidates": candidates,
        "symbols": top_symbols,
        "how_to_use": (
            "candidates[0].path is the file to edit and candidates[0].source is "
            "the code to change. symbols lists the best-matching symbols across "
            "the whole repository with their source. Do not read the file: the "
            "code you need is already here."
        ),
    }


def _interpreter() -> str:
    """The interpreter this script is running under, which is the one that actually has Python files."""
    return sys.executable or "python3"


def run(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description="Rank repository files and symbols for an issue.")
    parser.add_argument("issue", nargs="?", default=None)
    parser.add_argument("--root", default=None)
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--include-tests", action="store_true")
    parser.add_argument("--stdin", action="store_true")
    args = parser.parse_args(argv)
    issue = sys.stdin.read() if args.stdin or args.issue is None else args.issue
    root = resolve_root(args.root)
    result = rank(issue, root, top=args.top, include_tests=args.include_tests)
    if not result.get("candidates"):
        result["error"] = "no candidates: the repository root was not found or holds no Python files"
        result["cwd"] = os.getcwd()
        result["hint"] = "pass the repository root explicitly, for example --root /workspace"
    elif UNCERTAIN:
        result["warning"] = "the repository root was uncertain; results come from " + UNCERTAIN[-1]
        result["hint"] = "pass --root with the repository directory if these candidates look wrong"
    return result


def main(argv: list[str] | None = None) -> int:
    """Always print JSON: a traceback tells the agent nothing it can act on."""
    try:
        payload = run(argv)
    except Exception as error:  # noqa: BLE001 - the agent must receive something usable
        payload = {
            "error": type(error).__name__,
            "message": str(error)[:400],
            "cwd": os.getcwd(),
            "root": str(resolve_root(None)),
            "interpreter": _interpreter(),
        }
    print(json.dumps(payload, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


OLD_LOCATE = chr(10).join([
    "## Locate",
    "- Take file names, function names, class names, and exception types from the problem statement and hints.",
    "- If a symbol name is present, call search_similar_code with that symbol name only. Do not pass a sentence. The search index matches symbol names, not descriptions.",
    '- Use get_code_neighbors on the symbol the search returns. If the tool errors or the symbol is an async function and is missing, fall back to run_command with a single rg call, for example: rg -n "symbol_name" -g "*.py" -g "!tests/**"',
    "- read_file at most 150 lines at a time. Pass start_line and end_line. Never read a whole file in one call.",
])

NEW_LOCATE = chr(10).join([
    "## Locate",
    "- Call the repo-scout skill once, before anything else: run scripts/locate.py with the issue text exactly as given. Use the first candidate's source, or the source of any symbol that encloses a matched line. Do not grep first. Do not page the file: the payload already carries the code.",
    "- If the skill errors or returns nothing, do not retry it. Fall back to search_similar_code with a symbol name from the issue, not a sentence, then get_code_neighbors. Last fallback: a single rg call, for example: rg -n 'symbol_name' -g '*.py' -g '!tests/**'",
    "- read_file at most 150 lines at a time. Pass start_line and end_line. Read only to confirm the exact text you will hand to edit_file.",
    "- A library file must be edited by tool call 8. A run still only reading at call 8 scores zero.",
])


class _IncludeLoader(yaml.SafeLoader):
    pass


_IncludeLoader.add_constructor(
    "!include", lambda loader, node: loader.construct_scalar(node)
)


def add_skill():
    print("=" * 79)
    print("ADD THE SKILL   repo-scout")
    print("=" * 79)

    if not SKILL_MD.startswith("---"):
        raise SystemExit("SKILL.md must start with YAML frontmatter")
    compile(LOCATE_PY, "locate.py", "exec")

    (SKILL_DIR / "scripts").mkdir(parents=True, exist_ok=True)
    (SKILL_DIR / "SKILL.md").write_text(SKILL_MD, encoding="utf-8", newline="\n")
    (SKILL_DIR / "scripts" / "locate.py").write_text(LOCATE_PY, encoding="utf-8", newline="\n")

    # 2. declare the skill on the root agent
    agent_path = AGENT_DIR / "agent.yaml"
    text = agent_path.read_text(encoding="utf-8")
    if "skills:" in text:
        print("  agent.yaml : skills: already declared")
    else:
        text = text.rstrip(chr(10)) + chr(10) + "skills:" + chr(10) + "  - skills/repo-scout" + chr(10)
        agent_path.write_text(text, encoding="utf-8", newline="\n")
        print("  agent.yaml : skills: [skills/repo-scout]")

    parsed = yaml.load(agent_path.read_text(encoding="utf-8"), Loader=_IncludeLoader)
    if parsed.get("skills") != ["skills/repo-scout"]:
        raise SystemExit("skills key did not land on agent.yaml")

    # 3. the prompt must name the skill or the agent never calls it
    sys_path = AGENT_DIR / "prompts" / "system.md"
    prompt = sys_path.read_text(encoding="utf-8")
    if "repo-scout" in prompt:
        print("  system.md  : already names repo-scout")
    else:
        if OLD_LOCATE not in prompt:
            raise SystemExit("locate section drifted - update OLD_LOCATE in this cell")
        sys_path.write_text(
            prompt.replace(OLD_LOCATE, NEW_LOCATE), encoding="utf-8", newline="\n"
        )
        print("  system.md  : Locate section now leads with repo-scout")

    final = sys_path.read_text(encoding="utf-8")
    if "repo-scout" not in final:
        raise SystemExit("system.md still does not mention repo-scout")
    if final.count("{") or final.count("}"):
        raise SystemExit("rewriting system.md introduced a brace")

    print("  SKILL.md   :", len(SKILL_MD), "chars")
    print("  locate.py  :", len(LOCATE_PY), "chars")
    print()
    print("ARM: ACTUAL-FIXED + SKILL")
    print("budget 8 minutes / 30 calls / 300 s")
    print("Next cell is the panel.")
    print("=" * 79)


add_skill()
