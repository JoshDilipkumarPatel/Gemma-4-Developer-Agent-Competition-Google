#!/usr/bin/env python3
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


def issue_identifiers(issue: str) -> list[str]:
    """Names the issue spells out: CamelCase, snake_case, or anything inside backticks."""
    found: list[str] = []
    for token in words_keep_case(issue):
        stripped = token.strip("`'\"(),.:;")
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
    for delimiter in ("`", '"', "'"):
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
        # The ADK writes its executor wrapper into the root as a dotfile
        # holding the issue text in sys.argv. It beats every
        # real source file, so it is never an answer.
        if path.name.startswith("."):
            continue
        if not include_tests and ("tests" in parts or "testing" in parts or path.name.startswith("test_")):
            continue
        try:
            data = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        files[str(path.relative_to(root)).replace("\\", "/")] = data[:MAX_FILE_BYTES]
    return files


def symbol_table(files: dict[str, str]) -> list[tuple[str, str, int, int, list[str]]]:
    """(path, symbol name, start line, end line, body tokens) for every function and class."""
    table: list[tuple[str, str, int, int, list[str]]] = []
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
            table.append((path, name, node.lineno, getattr(node, "end_lineno", node.lineno), words(body)))
            if len(table) >= MAX_SYMBOLS:
                return table
    return table


def bm25_rank(docs: dict[str, list[str]], query: list[str], k1: float = 1.4, b: float = 0.75) -> dict[str, float]:
    if not docs or not query:
        return {}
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


def rank(issue: str, root: Path, top: int = 10, include_tests: bool = False) -> dict:
    files = collect(root, include_tests)
    if not files:
        return {"query": issue, "root": str(root), "candidates": []}
    identifiers = issue_identifiers(issue)
    keywords = issue_keywords(issue)
    table = symbol_table(files)

    definition_docs: dict[str, list[str]] = {path: [] for path in files}
    symbol_docs: dict[str, list[str]] = {}
    symbol_owner: dict[str, tuple[str, int, int]] = {}
    for path, name, start, end, body in table:
        definition_docs[path].extend(words(name))
        key = f"{path}::{name}::{start}"
        symbol_docs[key] = body
        symbol_owner[key] = (path, start, end)

    code_docs = {path: words(source) for path, source in files.items()}
    literal_docs = {path: [chunk.lower() for chunk in quoted_chunks(source)] for path, source in files.items()}

    symbol_scores = bm25_rank(symbol_docs, keywords)
    best_symbol: dict[str, tuple[float, str, int, int]] = {}
    for key, score in symbol_scores.items():
        path, start, end = symbol_owner[key]
        current = best_symbol.get(path)
        if current is None or score > current[0]:
            best_symbol[path] = (score, key.split("::")[1], start, end)
    symbol_view = {path: value[0] for path, value in best_symbol.items()}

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
    for path, boost in mentioned_files(issue, list(files)).items():
        fused[path] = fused.get(path, 0.0) + 0.05 * boost
    for path in files:
        if path not in fused:
            fused[path] = 0.0

    ordered = sorted(fused.items(), key=lambda pair: -pair[1])[: max(1, top)]
    candidates = []
    for path, score in ordered:
        symbol, start, end = "", 0, 0
        if path in best_symbol:
            _, symbol, start, end = best_symbol[path]
        candidates.append(
            {
                "path": path,
                "score": round(score, 5),
                "symbol": symbol,
                "lines": f"{start}-{end}" if start else "",
                "evidence": evidence_for(files[path], identifiers[:6] or keywords[:6]),
            }
        )
    return {"query": issue, "root": str(root), "candidates": candidates}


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
