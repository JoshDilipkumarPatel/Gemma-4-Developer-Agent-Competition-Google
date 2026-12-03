"""Build G37-locked snapshot-grounded training & OOD validation JSONL datasets."""

from __future__ import annotations

import ast
import hashlib
import json
import tarfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

from mle_pipeline.contracts import (
    CANARY_HOLDOUT_IDS,
    G37_SYSTEM_MD,
    OOD_HOLDOUT_REPOS,
    WindowSpec,
)
from mle_pipeline.patch_parser import (
    PatchHunk,
    build_read_file_response,
    ensure_unique_old_string,
    format_read_file_observation,
    is_protected_path,
    parse_patch_hunks,
)


@dataclass(frozen=True)
class BuildStats:
    total_tasks: int
    snapshots_scanned: int
    positive_rows: int
    contrastive_rows: int
    skipped_unmatched: int
    skipped_ambiguous: int
    train_rows: int
    eval_indomain_rows: int
    eval_ood_requests_rows: int
    multiturn_rows: int = 0


def read_files_from_tgz_stream(raw_stream, wanted_paths: set[str]) -> dict[str, str]:
    """Stream a compressed .tgz tar archive once to extract only wanted_paths."""
    normalized = {p.lstrip("./"): p for p in wanted_paths}
    found: dict[str, str] = {}
    if not normalized:
        return found

    with tarfile.open(fileobj=raw_stream, mode="r|gz") as tf:
        for member in tf:
            if not member.isfile():
                continue
            rel = member.name.replace("\\", "/").lstrip("./")
            if rel in normalized:
                fh = tf.extractfile(member)
                if fh is not None:
                    found[normalized[rel]] = fh.read().decode("utf-8", errors="replace")
                if len(found) == len(normalized):
                    break
    return found


def assign_split(instance_id: str, repo: str, indomain_holdout_ids: set[str]) -> str:
    """Assign strictly separated train / eval_indomain / eval_ood_requests split."""
    if repo in OOD_HOLDOUT_REPOS:
        return "eval_ood_requests"
    if instance_id in CANARY_HOLDOUT_IDS or instance_id in indomain_holdout_ids:
        return "eval_indomain"
    return "train"


def select_chronological_fastapi_holdout(tasks: list[dict], count: int = 10) -> set[str]:
    """Hold out the newest FastAPI tasks chronologically to prevent temporal leakage."""
    fast = [t for t in tasks if t.get("repo") == "fastapi/fastapi"]
    fast.sort(key=lambda t: (t.get("created_at") or "", t["instance_id"]))
    return {t["instance_id"] for t in fast[-count:]}


def _enclosing_symbol_name(source_text: str, target_line: int) -> str:
    """Find innermost class/function enclosing target_line, or '<module>' cleanly."""
    try:
        tree = ast.parse(source_text)
    except SyntaxError:
        return "<module>"
    best_span = 10**9
    best_name = "<module>"
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            st = getattr(node, "lineno", 1)
            en = getattr(node, "end_lineno", st)
            nm = getattr(node, "name", "")
            if nm and st <= target_line <= en and (en - st) < best_span:
                best_span = en - st
                best_name = nm
    return best_name


def _format_user_prompt(task: dict) -> str:
    return (
        f"You are evaluating a software engineering task for repository {task.get('repo')}.\n\n"
        f"Problem Statement:\n{(task.get('problem_statement') or '').strip()[:700]}"
    )


def _compact_symbol_hint(
    problem_statement: str,
    filepath: str,
    symbol_name: str = "<module>",
    hunk: Optional[PatchHunk] = None,
) -> str:
    """Create a varied, symbol-grounded diagnosis (<80 words) avoiding memorized boilerplate."""
    first_line = (problem_statement or "").strip().splitlines()[0] if problem_statement else ""
    first_line = first_line[:120].strip()
    if hunk is not None:
        old_lines = set(hunk.old_string.splitlines())
        new_lines = [ln.strip() for ln in hunk.new_string.splitlines() if ln.strip() and ln not in old_lines]
        delta_hint = new_lines[0][:80] if new_lines else "update existing logic"
        return (
            f"Target is {symbol_name} in {filepath} for issue '{first_line}'. "
            f"Apply minimal change introducing: {delta_hint}."
        )
    return f"Inspect {symbol_name} in {filepath} against '{first_line}' and update the matching lines."


def _build_positive_record(
    task: dict,
    hunk: PatchHunk,
    source_text: str,
    split: str,
    window_spec: WindowSpec,
) -> Optional[dict]:
    """Create one HARNESS_README-faithful (read_file -> edit_file) training/eval row."""
    read_payload = build_read_file_response(
        source_text=source_text,
        filepath=hunk.filepath,
        focus_substring=hunk.old_string,
        spec=window_spec,
    )
    if hunk.old_string not in str(read_payload["content"]):
        return None

    user_prompt = _format_user_prompt(task)
    symbol_name = _enclosing_symbol_name(source_text, hunk.old_start_line)

    read_call_args = {
        "filepath": hunk.filepath,
        "start_line": int(read_payload["start_line"]),
        "end_line": int(read_payload["end_line"]),
    }
    edit_call_args = {
        "filepath": hunk.filepath,
        "old_string": hunk.old_string,
        "new_string": hunk.new_string,
        "allow_multiple": False,
    }

    return {
        "instance_id": task["instance_id"],
        "repo": task.get("repo"),
        "split": split,
        "mode": "edit_from_read",
        "filepath": hunk.filepath,
        "symbol_name": symbol_name,
        "changed_lines": hunk.changed_lines,
        "messages": [
            {"role": "system", "content": G37_SYSTEM_MD},
            {"role": "user", "content": user_prompt},
            {
                "role": "assistant",
                "tool_calls": [
                    {"type": "function", "function": {"name": "read_file", "arguments": read_call_args}}
                ],
            },
            {
                "role": "tool",
                "name": "read_file",
                "content": format_read_file_observation(read_payload),
            },
        ],
        "target_thought": _compact_symbol_hint(
            task.get("problem_statement") or "", hunk.filepath, symbol_name=symbol_name, hunk=hunk
        ),
        "target_tool_call": {
            "type": "function",
            "function": {"name": "edit_file", "arguments": edit_call_args},
        },
        "target_content": "",
        # Raw fields preserved for direct unit assertions without parsing tool arguments.
        "verify": {
            "read_window_content": read_payload["content"],
            "old_string": hunk.old_string,
            "new_string": hunk.new_string,
        },
    }


def _build_contrastive_record(
    task: dict,
    distractor_path: str,
    distractor_source: str,
    gold_path: str,
    split: str,
    window_spec: WindowSpec,
) -> dict:
    """Create a negative rejection row: distractor read_file -> read_file on true target / grep."""
    read_payload = build_read_file_response(
        source_text=distractor_source,
        filepath=distractor_path,
        focus_substring=None,
        spec=window_spec,
    )
    user_prompt = (
        f"You are evaluating a software engineering task for repository {task.get('repo')}.\n\n"
        f"Problem Statement:\n{(task.get('problem_statement') or '').strip()[:700]}"
    )

    return {
        "instance_id": task["instance_id"],
        "repo": task.get("repo"),
        "split": split,
        "mode": "reject_distractor_edit",
        "filepath": distractor_path,
        "gold_filepath": gold_path,
        "messages": [
            {"role": "system", "content": G37_SYSTEM_MD},
            {"role": "user", "content": user_prompt},
            {
                "role": "assistant",
                "tool_calls": [
                    {
                        "type": "function",
                        "function": {
                            "name": "read_file",
                            "arguments": {
                                "filepath": distractor_path,
                                "start_line": int(read_payload["start_line"]),
                                "end_line": int(read_payload["end_line"]),
                            },
                        },
                    }
                ],
            },
            {
                "role": "tool",
                "name": "read_file",
                "content": format_read_file_observation(read_payload),
            },
        ],
        "target_thought": (
            f"{distractor_path} does not implement the requested defect logic. "
            f"Do not force an edit here; inspect {gold_path} instead."
        ),
        "target_tool_call": {
            "type": "function",
            "function": {
                "name": "read_file",
                "arguments": {"filepath": gold_path, "start_line": 1, "end_line": 150},
            },
        },
        "target_content": "",
    }


def _build_multiturn_records(
    task: dict,
    hunk: PatchHunk,
    source_text: str,
    pos_rec: dict,
    split: str,
    window_spec: WindowSpec,
) -> list[dict]:
    """Build multi-turn trajectory steps (FileEditError recovery, py_compile verify, and clean stop)."""
    records: list[dict] = []
    symbol_name = pos_rec.get("symbol_name") or "<module>"
    read_payload = build_read_file_response(
        source_text=source_text,
        filepath=hunk.filepath,
        focus_substring=hunk.old_string,
        spec=window_spec,
    )
    st = int(read_payload["start_line"])
    en = int(read_payload["end_line"])
    base_msgs = list(pos_rec["messages"])
    edit_tc = pos_rec["target_tool_call"]

    # 1. FileEditError recovery -> re-read bounded 40-line region instead of repeating broken edit_file
    stale_old = "\n".join(line.strip() for line in hunk.old_string.splitlines()[:2]) or hunk.old_string[:24]
    records.append({
        "instance_id": task["instance_id"],
        "repo": task.get("repo"),
        "split": split,
        "mode": "recover_read_after_edit_error",
        "filepath": hunk.filepath,
        "messages": base_msgs[:2] + [
            {
                "role": "assistant",
                "tool_calls": [
                    {
                        "type": "function",
                        "function": {
                            "name": "edit_file",
                            "arguments": {
                                "filepath": hunk.filepath,
                                "old_string": stale_old,
                                "new_string": hunk.new_string,
                                "allow_multiple": False,
                            },
                        },
                    }
                ],
            },
            {
                "role": "tool",
                "name": "edit_file",
                "content": json.dumps(
                    {
                        "status": "error",
                        "error_type": "FileEditError",
                        "error_message": "Failed to replace: old_string not found. Read exact lines verbatim before retrying.",
                    }
                ),
            },
        ],
        "target_thought": (
            f"edit_file failed on {hunk.filepath} because old_string was not verbatim. "
            f"Read lines {st}-{en} around {symbol_name} first instead of repeating the failed edit."
        ),
        "target_tool_call": {
            "type": "function",
            "function": {
                "name": "read_file",
                "arguments": {"filepath": hunk.filepath, "start_line": st, "end_line": en},
            },
        },
        "target_content": "",
    })

    # 2. Verify syntax immediately after a successful edit_file (-S skips cutlass .pth noise)
    after_edit_msgs = base_msgs + [
        {"role": "assistant", "tool_calls": [edit_tc]},
        {
            "role": "tool",
            "name": "edit_file",
            "content": json.dumps(
                {"status": "ok", "filepath": hunk.filepath, "occurrences": 1, "strategy": "exact"}
            ),
        },
    ]
    py_compile_cmd = f"python3 -S -m py_compile {hunk.filepath}"
    records.append({
        "instance_id": task["instance_id"],
        "repo": task.get("repo"),
        "split": split,
        "mode": "verify_after_edit",
        "filepath": hunk.filepath,
        "messages": after_edit_msgs,
        "target_thought": f"Edit landed in {hunk.filepath}. Run -S syntax check before proceeding.",
        "target_tool_call": {
            "type": "function",
            "function": {"name": "run_command", "arguments": {"command": py_compile_cmd}},
        },
        "target_content": "",
    })

    # 3. Clean no-tool-call termination once verification exits 0 (eliminates runaway loops)
    after_verify_msgs = after_edit_msgs + [
        {
            "role": "assistant",
            "tool_calls": [
                {"type": "function", "function": {"name": "run_command", "arguments": {"command": py_compile_cmd}}}
            ],
        },
        {
            "role": "tool",
            "name": "run_command",
            "content": json.dumps({"status": "ok", "stdout": "", "stderr": "", "exit_code": 0}),
        },
    ]
    records.append({
        "instance_id": task["instance_id"],
        "repo": task.get("repo"),
        "split": split,
        "mode": "stop_after_verify",
        "filepath": hunk.filepath,
        "messages": after_verify_msgs,
        "target_thought": f"{hunk.filepath} compiled cleanly with exit 0. Reply concisely without calling more tools.",
        "target_tool_call": None,
        "target_content": f"Applied minimal fix to {symbol_name} in {hunk.filepath} and verified syntax exit 0.",
    })
    return records


def build_datasets(
    competition_zip: Path,
    tasks_jsonl: Path,
    reranker_jsonl: Optional[Path],
    output_dir: Path,
    max_changed_lines: int = 25,
    include_contrastive: bool = True,
    include_multiturn: bool = True,
) -> BuildStats:
    """Stream all snapshots once and write train / eval splits + manifest with SHA-256 hashes."""
    tasks = [json.loads(line) for line in tasks_jsonl.read_text(encoding="utf-8").splitlines() if line.strip()]
    indomain_holdout_ids = select_chronological_fastapi_holdout(tasks, count=10)

    rerank_by_id: dict[str, dict] = {}
    if reranker_jsonl and reranker_jsonl.is_file():
        for line in reranker_jsonl.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                rerank_by_id[rec["instance_id"]] = rec

    rows_by_split: dict[str, list[dict]] = {
        "train": [],
        "eval_indomain": [],
        "eval_ood_requests": [],
    }
    canary_prompts: list[dict] = []

    snapshots_scanned = 0
    positive_rows = 0
    contrastive_rows = 0
    multiturn_rows = 0
    skipped_unmatched = 0
    skipped_ambiguous = 0
    window_spec = WindowSpec()

    with zipfile.ZipFile(competition_zip, "r") as zf:
        snap_names = {n for n in zf.namelist() if n.startswith("snapshots/") and n.endswith(".tgz")}
        for task in tasks:
            iid = task["instance_id"]
            repo = task.get("repo", "")
            snap_member = f"snapshots/{iid}.tgz"
            if snap_member not in snap_names:
                continue

            parsed_hunks = parse_patch_hunks(task.get("patch") or "")
            if not parsed_hunks:
                continue

            # Keep files with bounded hunks so the edit remains surgical.
            wanted_files = {h.filepath for h in parsed_hunks if h.changed_lines <= max_changed_lines}
            distractor_path: Optional[str] = None
            gold_primary = parsed_hunks[0].filepath
            if include_contrastive and iid in rerank_by_id:
                gold_set = set(rerank_by_id[iid].get("gold") or [])
                for cand in rerank_by_id[iid].get("candidates") or []:
                    if cand not in gold_set and not is_protected_path(cand):
                        distractor_path = cand
                        wanted_files.add(cand)
                        break

            if not wanted_files:
                continue

            snapshots_scanned += 1
            with zf.open(snap_member) as stream:
                extracted = read_files_from_tgz_stream(stream, wanted_files)

            split = assign_split(iid, repo, indomain_holdout_ids)
            task_added_positive = False

            for h in parsed_hunks:
                if h.changed_lines > max_changed_lines:
                    continue
                src = extracted.get(h.filepath)
                if src is None:
                    skipped_unmatched += 1
                    continue
                unique_hunk = ensure_unique_old_string(src, h, max_lines=max_changed_lines)
                if unique_hunk is None:
                    skipped_ambiguous += 1
                    continue
                rec = _build_positive_record(task, unique_hunk, src, split, window_spec)
                if rec is None:
                    skipped_unmatched += 1
                    continue
                rows_by_split[split].append(rec)
                positive_rows += 1
                task_added_positive = True

                if include_multiturn:
                    mt_rows = _build_multiturn_records(task, unique_hunk, src, rec, split, window_spec)
                    rows_by_split[split].extend(mt_rows)
                    multiturn_rows += len(mt_rows)

                # Populate NB8 offline vLLM canary set from held-out splits only.
                if split != "train" and len(canary_prompts) < 16:
                    canary_prompts.append(rec)

            # Pair contrastive negative only on training tasks with validated gold source.
            if (
                include_contrastive
                and split == "train"
                and task_added_positive
                and distractor_path
                and distractor_path in extracted
            ):
                neg = _build_contrastive_record(
                    task=task,
                    distractor_path=distractor_path,
                    distractor_source=extracted[distractor_path],
                    gold_path=gold_primary,
                    split=split,
                    window_spec=window_spec,
                )
                rows_by_split[split].append(neg)
                contrastive_rows += 1

    output_dir.mkdir(parents=True, exist_ok=True)
    artifacts: dict[str, dict[str, object]] = {}

    for split_name, split_rows in rows_by_split.items():
        out_path = output_dir / f"{split_name}.jsonl"
        payload = "\n".join(json.dumps(r, ensure_ascii=False) for r in split_rows) + ("\n" if split_rows else "")
        out_path.write_text(payload, encoding="utf-8")
        artifacts[split_name] = {
            "file": out_path.name,
            "rows": len(split_rows),
            "sha256": hashlib.sha256(payload.encode("utf-8")).hexdigest(),
        }

    canary_path = output_dir / "canary_prompts.jsonl"
    canary_payload = "\n".join(json.dumps(r, ensure_ascii=False) for r in canary_prompts) + (
        "\n" if canary_prompts else ""
    )
    canary_path.write_text(canary_payload, encoding="utf-8")
    artifacts["canary_prompts"] = {
        "file": canary_path.name,
        "rows": len(canary_prompts),
        "sha256": hashlib.sha256(canary_payload.encode("utf-8")).hexdigest(),
    }

    manifest = {
        "schema_version": "g37_locked_v3" if include_multiturn else "g37_locked_v2",
        "total_tasks": len(tasks),
        "snapshots_scanned": snapshots_scanned,
        "positive_rows": positive_rows,
        "contrastive_rows": contrastive_rows,
        "multiturn_rows": multiturn_rows,
        "skipped_unmatched": skipped_unmatched,
        "skipped_ambiguous": skipped_ambiguous,
        "ood_holdout_repos": sorted(OOD_HOLDOUT_REPOS),
        "canary_holdout_ids": sorted(CANARY_HOLDOUT_IDS),
        "indomain_fastapi_holdout_ids": sorted(indomain_holdout_ids),
        "artifacts": artifacts,
    }
    (output_dir / "data_contract_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )

    return BuildStats(
        total_tasks=len(tasks),
        snapshots_scanned=snapshots_scanned,
        positive_rows=positive_rows,
        contrastive_rows=contrastive_rows,
        multiturn_rows=multiturn_rows,
        skipped_unmatched=skipped_unmatched,
        skipped_ambiguous=skipped_ambiguous,
        train_rows=len(rows_by_split["train"]),
        eval_indomain_rows=len(rows_by_split["eval_indomain"]),
        eval_ood_requests_rows=len(rows_by_split["eval_ood_requests"]),
    )


def validate_dataset_invariants(output_dir: Path) -> dict[str, int]:
    """Enforce zero data leakage, 100% verbatim substring, and protected-path guards."""
    splits: dict[str, list[dict]] = {}
    for name in ("train", "eval_indomain", "eval_ood_requests"):
        p = output_dir / f"{name}.jsonl"
        assert p.is_file(), f"Missing split file: {p}"
        splits[name] = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]

    train_ids = {r["instance_id"] for r in splits["train"]}
    indomain_ids = {r["instance_id"] for r in splits["eval_indomain"]}
    ood_ids = {r["instance_id"] for r in splits["eval_ood_requests"]}

    assert not (train_ids & indomain_ids), f"Train/indomain ID leak: {train_ids & indomain_ids}"
    assert not (train_ids & ood_ids), f"Train/OOD ID leak: {train_ids & ood_ids}"
    assert not (indomain_ids & ood_ids), f"Indomain/OOD ID leak: {indomain_ids & ood_ids}"

    # Verify zero OOD repo or canary holdout presence in train.
    for r in splits["train"]:
        assert r["repo"] not in OOD_HOLDOUT_REPOS, f"OOD repo leaked into train: {r['repo']}"
        assert r["instance_id"] not in CANARY_HOLDOUT_IDS, f"Canary leaked into train: {r['instance_id']}"

    total_checked = 0
    for split_rows in splits.values():
        for r in split_rows:
            total_checked += 1
            assert not is_protected_path(r["filepath"]), f"Protected path leaked: {r['filepath']}"
            mode = r["mode"]
            if mode == "stop_after_verify":
                assert r["target_tool_call"] is None, "stop_after_verify must not emit a tool call"
                assert isinstance(r.get("target_content"), str) and r["target_content"].strip(), (
                    "stop_after_verify requires non-empty target_content"
                )
                continue

            tc = r["target_tool_call"]
            assert isinstance(tc, dict) and "function" in tc, f"Missing target_tool_call for mode={mode}"
            fn = tc["function"]
            args = fn["arguments"]
            if mode == "edit_from_read":
                assert fn["name"] == "edit_file"
                assert args["old_string"].strip(), "Empty old_string"
                assert args["old_string"] != args["new_string"], "No-op edit"
                window = r["verify"]["read_window_content"]
                assert args["old_string"] in window, "old_string absent from read_file window!"
            elif mode == "reject_distractor_edit":
                assert fn["name"] == "read_file"
                assert args["filepath"] != r["filepath"]
            elif mode == "recover_read_after_edit_error":
                assert fn["name"] == "read_file"
                assert args["filepath"] == r["filepath"]
                assert 1 <= int(args["start_line"]) <= int(args["end_line"])
            elif mode == "verify_after_edit":
                assert fn["name"] == "run_command"
                assert "-m py_compile" in args["command"]
                assert r["filepath"] in args["command"]
            else:
                raise AssertionError(f"Unknown dataset mode: {mode}")

    return {
        "train_rows": len(splits["train"]),
        "eval_indomain_rows": len(splits["eval_indomain"]),
        "eval_ood_requests_rows": len(splits["eval_ood_requests"]),
        "total_verified": total_checked,
    }
