#!/usr/bin/env python3
"""Compact runtime BM25 + AST-window file/symbol locator for content-scout.

Pure Python standard library, offline, zero writes, and strictly backslash-free
so sandbox/ADK wrapper scripts cannot corrupt string literals.
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import os
import time
from collections import Counter
from pathlib import Path

STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "have", "has", "was",
    "were", "are", "not", "but", "you", "your", "when", "which", "will", "would",
    "there", "their", "then", "than", "them", "into", "does", "doesn", "isn",
    "use", "using", "used", "can", "cannot", "should", "must", "may", "fix",
    "fixes", "fixed", "issue", "bug", "error", "add", "adds", "added", "support",
    "update", "updates", "updated", "new", "one", "two", "all", "any", "see",
    "name", "test", "tests", "python", "code", "file", "files", "line", "lines",
    "could", "make", "made", "get", "got", "give", "here", "only", "also",
    "http", "https", "github", "com", "true", "false", "none", "self", "cls",
}

SKIP_DIRS = {
    ".git", "__pycache__", "node_modules", ".venv", "venv", ".tox",
    ".mypy_cache", ".pytest_cache", "build", "dist", ".eggs", "site-packages",
}

MAX_FILES = 6000
MAX_FILE_BYTES = 400_000
TRIM_CHARS = "(),.:;[]" + chr(96) + chr(39) + chr(34)
QUOTE_CHARS = (chr(96), chr(34), chr(39))
NEWLINE = chr(10)


def split_identifier_subtokens(token: str) -> list[str]:
    """Split snake_case and CamelCase identifiers without regex backslashes."""
    parts: list[str] = []
    for seg in token.split("_"):
        if not seg:
            continue
        cur: list[str] = []
        for idx, ch in enumerate(seg):
            if idx > 0 and ch.isupper() and (
                seg[idx - 1].islower()
                or (idx + 1 < len(seg) and seg[idx + 1].islower() and seg[idx - 1].isupper())
            ):
                if cur:
                    parts.append("".join(cur))
                cur = [ch]
            else:
                cur.append(ch)
        if cur:
            parts.append("".join(cur))
    return parts


def tokenize(text: str, stem_simple: bool = True) -> list[str]:
    """Extract normalized subtokens and stemmed identifiers from text."""
    raw_idents: list[str] = []
    cur: list[str] = []
    for ch in text:
        if ch.isalnum() or ch == "_":
            cur.append(ch)
        else:
            if cur:
                raw_idents.append("".join(cur))
                cur = []
    if cur:
        raw_idents.append("".join(cur))

    out: list[str] = []
    for ident in raw_idents:
        candidates = [ident.lower()] + [p.lower() for p in split_identifier_subtokens(ident)]
        seen_local: set[str] = set()
        for tok in candidates:
            if len(tok) < 3 or tok in STOP_WORDS:
                continue
            if stem_simple and len(tok) > 4:
                if tok.endswith("ies"):
                    tok = tok[:-3] + "y"
                elif tok.endswith("es") and tok[:-2].endswith(("s", "x", "z", "ch", "sh")):
                    tok = tok[:-2]
                elif tok.endswith("s") and not tok.endswith("ss"):
                    tok = tok[:-1]
            if len(tok) >= 3 and tok not in STOP_WORDS and tok not in seen_local:
                seen_local.add(tok)
                out.append(tok)
    return out


def raw_identifiers(text: str) -> list[str]:
    out: list[str] = []
    cur: list[str] = []
    for ch in text:
        if ch.isalnum() or ch == "_":
            cur.append(ch)
        else:
            if cur:
                out.append("".join(cur))
                cur = []
    if cur:
        out.append("".join(cur))
    return out


def quoted_chunks(text: str) -> list[str]:
    chunks: list[str] = []
    for delim in QUOTE_CHARS:
        parts = text.split(delim)
        if len(parts) >= 3:
            chunks.extend(parts[1::2])
    return [c.strip() for c in chunks if 2 <= len(c.strip()) <= 80]


def issue_identifiers(issue: str) -> list[str]:
    found: list[str] = []
    for token in raw_identifiers(issue):
        stripped = token.strip(TRIM_CHARS)
        if len(stripped) >= 4 and (any(c.isupper() for c in stripped[1:]) or "_" in stripped):
            found.append(stripped)
    for chunk in quoted_chunks(issue):
        for token in raw_identifiers(chunk):
            if len(token) >= 4:
                found.append(token)
    dedup: list[str] = []
    seen: set[str] = set()
    for tok in found:
        low = tok.lower()
        if low not in seen:
            seen.add(low)
            dedup.append(low)
    return dedup[:25]


def extract_def_names(source: str) -> list[str]:
    """Fast line scan for class/def/async def symbols (handles async, zero AST cost)."""
    tokens: list[str] = []
    for line in source.splitlines():
        s = line.lstrip()
        if s.startswith("def "):
            rest = s[4:]
        elif s.startswith("async def "):
            rest = s[10:]
        elif s.startswith("class "):
            rest = s[6:]
        else:
            continue
        name = []
        for ch in rest:
            if ch.isalnum() or ch == "_":
                name.append(ch)
            else:
                break
        sym = "".join(name)
        if sym:
            tokens.append(sym.lower())
            tokens.extend(p.lower() for p in split_identifier_subtokens(sym) if len(p) >= 3)
    return tokens


def clean_issue_text(issue: str) -> str:
    """Strip HTML comments, markdown checklists, and URLs without regex backslashes."""
    s = issue
    while True:
        a = s.find("<!--")
        if a == -1:
            break
        b = s.find("-->", a + 4)
        if b == -1:
            s = s[:a]
            break
        s = s[:a] + " " + s[b + 3:]

    kept_lines: list[str] = []
    for line in s.splitlines():
        low = line.strip().lower()
        if low.startswith(("- [ ]", "* [ ]", "- [x]", "* [x]")):
            continue
        kept_lines.append(line)
    text = NEWLINE.join(kept_lines)
    kept = [w for w in text.split() if not w.startswith(("http://", "https://"))]
    return " ".join(kept)


def extract_traceback_hints(issue: str) -> dict[str, list[int]]:
    """Extract {lower_path_hint: [line_nums]} from tracebacks or path.py:line strings."""
    dq = chr(34)
    bslash = chr(92)
    file_prefix = "File " + dq
    strip_chars = "(),`" + chr(39) + dq
    hints: dict[str, list[int]] = {}
    for line in issue.splitlines():
        pos = line.find(file_prefix)
        if pos != -1:
            endq = line.find(dq, pos + len(file_prefix))
            if endq != -1:
                fpath = line[pos + len(file_prefix):endq].replace(bslash, "/")
                rest = line[endq + 1:]
                lpos = rest.find("line ")
                if lpos != -1:
                    digits = []
                    for ch in rest[lpos + 5:].lstrip():
                        if ch.isdigit():
                            digits.append(ch)
                        else:
                            break
                    if digits and fpath.endswith(".py"):
                        hints.setdefault(fpath.lower(), []).append(int("".join(digits)))
        for tok in line.split():
            tok_clean = tok.strip(strip_chars)
            if ".py:" in tok_clean:
                p_part, l_part = tok_clean.rsplit(".py:", 1)
                digits = []
                for ch in l_part:
                    if ch.isdigit():
                        digits.append(ch)
                    else:
                        break
                if digits:
                    hints.setdefault((p_part + ".py").lower(), []).append(int("".join(digits)))
    return hints


def resolve_root(explicit: str | None) -> Path:
    """Resolve repository workspace cleanly across Docker (/workspace) and subprocess sandboxes."""
    if explicit:
        exp_path = Path(explicit)
        if exp_path.is_dir():
            return exp_path

    candidates: list[Path] = []
    for var in ("SWEGEMMA_WORKSPACE", "WORKSPACE"):
        val = os.environ.get(var)
        if val:
            candidates.append(Path(val))
    candidates.append(Path("/workspace"))
    priority_count = len(candidates)

    for var in ("PWD", "OLDPWD"):
        val = os.environ.get(var)
        if val:
            candidates.append(Path(val))
    here = Path.cwd()
    candidates.append(here)
    for parent in list(here.parents)[:4]:
        candidates.append(parent / "workspace")
    candidates.append(here.parent)
    for parent in list(here.parents)[:4]:
        candidates.append(parent)

    def has_min_py(candidate: Path, minimum: int) -> bool:
        cnt = 0
        try:
            for p in candidate.rglob("*.py"):
                try:
                    rel = p.relative_to(candidate)
                except ValueError:
                    continue
                if any(part.startswith(".") or part in SKIP_DIRS for part in rel.parts):
                    continue
                cnt += 1
                if cnt >= minimum:
                    return True
        except OSError:
            return False
        return False

    seen: set[str] = set()
    unique: list[Path] = []
    priority_unique: list[Path] = []
    for idx, c in enumerate(candidates):
        k = str(c)
        if k not in seen:
            seen.add(k)
            unique.append(c)
            if idx < priority_count:
                priority_unique.append(c)

    for c in priority_unique:
        if c.is_dir() and has_min_py(c, 1):
            return c
    for minimum in (15, 1):
        for c in unique:
            if c.is_dir() and has_min_py(c, minimum):
                return c
    return unique[0] if unique else Path("/workspace")


def collect_sources(root: Path, include_tests: bool = False) -> dict[str, str]:
    files: dict[str, str] = {}
    if not root.is_dir():
        return files
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in SKIP_DIRS and not d.startswith(".")
        )
        rel_dir = Path(dirpath).relative_to(root)
        rel_parts_lower = {p.lower() for p in rel_dir.parts}
        if not include_tests and ("tests" in rel_parts_lower or "testing" in rel_parts_lower):
            dirnames[:] = []
            continue
        for fn in sorted(filenames):
            if fn.startswith(".") or not fn.endswith((".py", ".pyi")):
                continue
            if not include_tests and (fn.startswith("test_") or fn.endswith("_test.py")):
                continue
            full = Path(dirpath) / fn
            try:
                if full.stat().st_size > MAX_FILE_BYTES:
                    continue
                text = full.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            rel = full.relative_to(root).as_posix()
            files[rel] = text
            if len(files) >= MAX_FILES:
                return files
    return files


def bm25_scores(docs: dict[str, list[str]], query_terms: list[str], k1: float = 1.5, b: float = 0.30) -> dict[str, float]:
    if not docs or not query_terms:
        return {}
    lengths = {k: max(1, len(v)) for k, v in docs.items()}
    avgdl = sum(lengths.values()) / len(lengths)
    df: Counter[str] = Counter()
    for toks in docs.values():
        df.update(set(toks))
    n_docs = len(docs)
    q_counts = Counter(query_terms)
    out: dict[str, float] = {}
    for k, toks in docs.items():
        tf = Counter(toks)
        # Cap length normalization ratio so huge repos of tiny tutorials do not crush core modules.
        dl_ratio = min(lengths[k] / max(1.0, avgdl), 3.5)
        s = 0.0
        for term, qn in q_counts.items():
            f = tf.get(term, 0)
            if f <= 0:
                continue
            df_t = df.get(term, 0)
            idf = math.log(1.0 + (n_docs - df_t + 0.5) / (df_t + 0.5))
            s += qn * idf * (f * (k1 + 1.0)) / (f + k1 * (1.0 - b + b * dl_ratio))
        if s > 0.0:
            out[k] = s
    return out


def mentioned_boost(issue: str, paths: list[str]) -> dict[str, float]:
    low_issue = issue.lower()
    hits: dict[str, float] = {}
    for p in paths:
        low = p.lower()
        stem = low.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        dotted = low[:-3].replace("/", ".") if low.endswith(".py") else low.replace("/", ".")
        if low in low_issue:
            hits[p] = 3.0
        elif len(stem) >= 4 and dotted in low_issue:
            hits[p] = 2.5
        elif stem and (stem + ".py") in low_issue:
            hits[p] = 2.0
    return hits


def _docstring_lines_and_symbols(source: str) -> tuple[set[int], list[tuple[int, int, str]]]:
    """Return docstring line numbers plus AST class/def/top-level assignment spans."""
    doc_lines: set[int] = set()
    spans: list[tuple[int, int, str]] = []
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return doc_lines, spans

    def add_doc(body: list[ast.stmt]) -> None:
        if body and isinstance(body[0], ast.Expr):
            val = body[0].value
            if isinstance(val, ast.Constant) and isinstance(val.value, str):
                st = getattr(body[0], "lineno", 0)
                en = getattr(body[0], "end_lineno", st)
                for ln in range(st, en + 1):
                    doc_lines.add(ln)

    add_doc(tree.body)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            add_doc(node.body)
            nm = getattr(node, "name", "")
            st = getattr(node, "lineno", 1)
            en = getattr(node, "end_lineno", st)
            if nm:
                spans.append((st, en, nm))
    for stmt in tree.body:
        if isinstance(stmt, (ast.Assign, ast.AnnAssign)):
            targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
            names = [t.id for t in targets if isinstance(t, ast.Name)]
            nm = names[0] if names else "<assign>"
            st = getattr(stmt, "lineno", 1)
            en = getattr(stmt, "end_lineno", st)
            spans.append((st, en, nm))
    return doc_lines, spans


def _best_symbol_windows(
    source: str,
    terms: list[str],
    window_cap: int = 150,
    term_weights: dict[str, float] | None = None,
    anchor_hints: list[int] | None = None,
    pad_small: bool = True,
    two_windows: bool = True,
    parsed: tuple[set[int], list[tuple[int, int, str]]] | None = None,
) -> tuple[str, int, int, int, int, list[int]]:
    """Find primary + optional disjoint secondary evidence windows using AST symbols & IDF."""
    lines = source.splitlines()
    n_lines = max(1, len(lines))
    if term_weights is None:
        seen_terms: set[str] = set()
        weights: dict[str, float] = {}
        for t in terms:
            lt_term = t.lower()
            if lt_term and lt_term not in seen_terms:
                seen_terms.add(lt_term)
                weights[lt_term] = float(min(len(lt_term), 12))
            if len(weights) >= 24:
                break
    else:
        weights = term_weights

    doc_lines, spans = parsed if parsed is not None else _docstring_lines_and_symbols(source)
    term_set = set(weights.keys())
    hint_set = set(anchor_hints or [])

    scored_lines: list[tuple[float, int, int]] = []
    for idx, line in enumerate(lines, start=1):
        stripped = line.lstrip()
        if (not stripped or stripped.startswith("#")) and idx not in hint_set:
            continue
        line_toks = set(tokenize(line)) | {tok.lower() for tok in raw_identifiers(line)}
        overlap = line_toks & term_set
        score = sum(weights[t] for t in overlap)
        if idx in hint_set:
            score += 20.0
        if score <= 0.0:
            continue
        is_sig = stripped.startswith(("def ", "async def ", "class "))
        if idx in doc_lines:
            score *= 0.2
        elif is_sig:
            score *= 0.65
        scored_lines.append((score, 0 if is_sig else 1, idx))
    scored_lines.sort(key=lambda x: (-x[0], -x[1], x[2]))
    ev_lines = [ln for _, _, ln in scored_lines[:3]]
    all_ev_lines = [ln for _, _, ln in scored_lines[:30]]
    anchor = ev_lines[0] if ev_lines else (anchor_hints[0] if anchor_hints else 1)

    def span_for_anchor(anc: int, cap: int) -> tuple[str, int, int]:
        chosen: tuple[int, int, str] | None = None
        for st, en, nm in spans:
            if st <= anc <= en:
                if chosen is None or (en - st) < (chosen[1] - chosen[0]):
                    chosen = (st, en, nm)
        if chosen is not None:
            st, en, nm = chosen
            if pad_small and (en - st + 1) < 40:
                st = max(1, st - 10)
                en = min(n_lines, en + 15)
                if (en - st + 1) > cap:
                    en = min(n_lines, st + cap - 1)
            elif (en - st + 1) > cap:
                body_ev = next(
                    (
                        ln for ln in all_ev_lines
                        if st <= ln <= en and not lines[ln - 1].lstrip().startswith(("def ", "async def ", "class "))
                    ),
                    anc,
                )
                half = cap // 2
                st = max(st, min(body_ev - half, en - cap + 1))
                en = min(n_lines, st + cap - 1)
            return nm, st, en
        half = min(cap, 120) // 2
        st = max(1, min(anc - half, n_lines - min(cap, 120) + 1))
        en = min(n_lines, st + min(cap, 120) - 1)
        return "<module>", st, en

    sym1, st1, en1 = span_for_anchor(anchor, window_cap)
    st2, en2 = 0, 0
    if two_windows:
        alt = next((ln for ln in all_ev_lines if not (st1 <= ln <= en1)), 0)
        if alt:
            _, st2, en2 = span_for_anchor(alt, min(window_cap, 80))
            if st2 <= en1 and st1 <= en2:
                if alt < st1:
                    en2 = min(en2, st1 - 1)
                elif alt > en1:
                    st2 = max(st2, en1 + 1)
            if st2 > en2 or (en2 - st2 + 1) < 3:
                st2, en2 = 0, 0
    return sym1, st1, en1, st2, en2, ev_lines


def best_symbol_window(source: str, terms: list[str], window_cap: int = 150) -> tuple[str, int, int, list[int]]:
    """Find best evidence lines and enclosing AST symbol window (<= 150 lines) for ONE file."""
    sym, st, en, _, _, ev_lines = _best_symbol_windows(
        source, terms, window_cap=window_cap, pad_small=True, two_windows=False
    )
    return sym, st, en, ev_lines


def _directory_prior(path: str, low_issue: str, first_line_low: str = "") -> float:
    low = path.lower()
    if low.startswith("scripts/"):
        if any(w in low_issue for w in ("script", "release", "translate", "playwright")) or low in low_issue:
            return 1.0
        return 0.45
    if low.startswith(("docs_src/", "examples/")):
        if first_line_low and low in first_line_low:
            return 1.2
        if any(w in low_issue for w in ("doc", "docs", "tutorial", "example", "docs_src")) or low in low_issue:
            return 1.0
        return 0.72
    return 1.0


def locate(issue: str, root: Path, top: int = 12, include_tests: bool = False) -> dict:
    t0 = time.perf_counter()
    files = collect_sources(root, include_tests=include_tests)
    if not files:
        return {"files_indexed": 0, "elapsed_s": 0.0, "root": str(root), "results": []}

    cleaned = clean_issue_text(issue)
    kw = tokenize(cleaned)
    idents = issue_identifiers(cleaned)
    paths = list(files.keys())
    tb_hints = extract_traceback_hints(issue)

    path_docs = {p: tokenize(p.replace("/", " ").replace(".", " ").replace("-", " "), stem_simple=False) for p in paths}
    def_docs = {p: extract_def_names(src) for p, src in files.items()}
    code_docs = {p: tokenize(src) for p, src in files.items()}
    lit_docs = {p: [c.lower() for c in quoted_chunks(src)] for p, src in files.items()}

    q_lits = [c.lower() for c in quoted_chunks(cleaned)] + idents
    def_query = idents if idents else kw
    rankings = [
        (bm25_scores(path_docs, kw), 1.2),
        (bm25_scores(def_docs, def_query), 1.5),
        (bm25_scores(code_docs, kw), 1.2),
        (bm25_scores(lit_docs, q_lits), 1.1),
    ]

    # Fast Stage-2 AST symbol-block BM25 over top-25 whole-file candidates.
    pre: dict[str, float] = {}
    for scores, weight in rankings:
        for pos, (p, _) in enumerate(sorted(scores.items(), key=lambda kv: -kv[1]), start=1):
            pre[p] = pre.get(p, 0.0) + weight / (10.0 + pos)
    cand_paths = [p for p, _ in sorted(pre.items(), key=lambda kv: -kv[1])[:25]]
    parsed_cache: dict[str, tuple[set[int], list[tuple[int, int, str]]]] = {}
    block_docs: dict[str, list[str]] = {}
    for p in cand_paths:
        src_lines = files[p].splitlines()
        dl_set, spans = _docstring_lines_and_symbols(files[p])
        parsed_cache[p] = (dl_set, spans)
        for idx_s, (st, en, nm) in enumerate(spans):
            blk_lines = [
                src_lines[ln - 1]
                for ln in range(st, min(en, len(src_lines)) + 1)
                if ln not in dl_set
            ]
            blk_toks = tokenize(nm + " " + NEWLINE.join(blk_lines))
            if blk_toks:
                block_docs[f"{p}::{idx_s}"] = blk_toks
    blk_scores = bm25_scores(block_docs, kw + idents)
    file_best_blk: dict[str, float] = {}
    for key, sc in blk_scores.items():
        p = key.rsplit("::", 1)[0]
        if sc > file_best_blk.get(p, 0.0):
            file_best_blk[p] = sc
    if file_best_blk:
        rankings.append((file_best_blk, 1.3))

    fused: dict[str, float] = {}
    best_view: dict[str, float] = {}
    for scores, weight in rankings:
        for pos, (p, _) in enumerate(sorted(scores.items(), key=lambda kv: -kv[1]), start=1):
            contrib = weight / (10.0 + pos)
            fused[p] = fused.get(p, 0.0) + contrib
            if contrib > best_view.get(p, 0.0):
                best_view[p] = contrib

    for p, bv in best_view.items():
        fused[p] = fused.get(p, 0.0) + 2.0 * bv

    low_issue = cleaned.lower()
    issue_lines = [ln.strip().lower() for ln in issue.splitlines() if ln.strip()]
    first_line_low = issue_lines[0] if issue_lines else ""
    for p in list(fused.keys()):
        fused[p] *= _directory_prior(p, low_issue, first_line_low)

    for p, bval in mentioned_boost(cleaned, paths).items():
        fused[p] = fused.get(p, 0.0) + 0.08 * bval

    matched_tb: dict[str, list[int]] = {}
    if tb_hints:
        for p in paths:
            low_p = p.lower()
            base_p = low_p.rsplit("/", 1)[-1]
            for hint_p, lns in tb_hints.items():
                exact_suf = hint_p == low_p or hint_p.endswith("/" + low_p)
                if exact_suf or hint_p == base_p:
                    fused[p] = fused.get(p, 0.0) + (0.4 if exact_suf else 0.15)
                    matched_tb.setdefault(p, []).extend(lns)

    ordered = sorted(fused.items(), key=lambda kv: (-kv[1], kv[0]))[: max(1, top)]

    # Corpus-IDF weights for sharper line evidence anchoring.
    n_docs = max(1, len(code_docs))
    df: Counter[str] = Counter()
    for toks in code_docs.values():
        df.update(set(toks))
    term_weights: dict[str, float] = {}
    for ident in idents:
        df_t = df.get(ident, 0)
        term_weights[ident] = max(2.0, math.log(1.0 + n_docs / (df_t + 0.5))) * 1.6
    for k in set(kw):
        if k not in term_weights:
            df_t = df.get(k, 0)
            term_weights[k] = max(0.5, math.log(1.0 + (n_docs - df_t + 0.5) / (df_t + 0.5)))
    top_weights = dict(sorted(term_weights.items(), key=lambda kv: -kv[1])[:30])
    terms_for_lines = list(top_weights.keys())

    results = []
    for p, sc in ordered:
        sym, st1, en1, st2, en2, ev = _best_symbol_windows(
            files[p],
            terms_for_lines,
            term_weights=top_weights,
            anchor_hints=matched_tb.get(p),
            pad_small=True,
            two_windows=True,
            parsed=parsed_cache.get(p),
        )
        row = {
            "path": p,
            "score": round(sc, 4),
            "symbol": sym,
            "lines": f"{st1}-{en1}",
            "ev": ev,
        }
        if st2 > 0:
            row["lines2"] = f"{st2}-{en2}"
        results.append(row)

    return {
        "files_indexed": len(files),
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "root": str(root),
        "results": results,
    }


def format_compact(payload: dict) -> str:
    out = [f"# indexed {payload['files_indexed']} files in {payload['elapsed_s']:.2f}s"]
    for idx, r in enumerate(payload["results"], start=1):
        ev_s = ",".join(f"L{ln}" for ln in r["ev"]) if r["ev"] else "-"
        win_s = f"L{r['lines']}"
        if idx <= 3 and r.get("lines2"):
            win_s = f"{win_s},L{r['lines2']}"
        out.append(f"{idx:2d}. {r['score']:.4f}  {r['path']} | {r['symbol']} {win_s} | ev:{ev_s}")
    if payload["results"]:
        out.append("Tip: read_file rank 1-3 with exact Lstart-Lend (<=150 lines).")
    return NEWLINE.join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Compact runtime BM25+AST locator.")
    ap.add_argument("query_tokens", nargs="*", help="Issue text or search keywords")
    ap.add_argument("--query", default=None, help="Explicit query string")
    ap.add_argument("--query-file", default=None, help="Optional file containing query text")
    ap.add_argument("--root", default=None, help="Repository root override")
    ap.add_argument("--top", type=int, default=12, help="Max candidate paths to emit")
    ap.add_argument("--include-tests", action="store_true", help="Include tests directories")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    args = ap.parse_args(argv)

    if args.query_file:
        query = Path(args.query_file).read_text(encoding="utf-8", errors="ignore")
    elif args.query:
        query = args.query
    elif args.query_tokens:
        query = " ".join(args.query_tokens)
    else:
        query = sys.stdin.read()

    root = resolve_root(args.root)
    payload = locate(query, root, top=args.top, include_tests=args.include_tests)
    if args.json:
        print(json.dumps(payload, indent=1))
    else:
        print(format_compact(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
