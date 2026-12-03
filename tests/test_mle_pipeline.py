"""Unit & contract tests for the G37-locked snapshot-grounded MLE pipeline."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(r"C:\Users\joshp\OneDrive\Desktop\Gamma 4 Comp")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mle_pipeline.contracts import (
    CANARY_HOLDOUT_IDS,
    G37_SAMPLING_YAML,
    OOD_HOLDOUT_REPOS,
    WindowSpec,
    assert_promotion_ready,
)
from mle_pipeline.dataset_builder import assign_split, validate_dataset_invariants
from mle_pipeline.patch_parser import (
    PatchHunk,
    build_read_file_response,
    ensure_unique_old_string,
    is_protected_path,
    parse_patch_hunks,
)


def test_is_protected_path_blocks_tests_and_runner_configs():
    assert is_protected_path("tests/test_app.py")
    assert is_protected_path("src/pkg/foo_test.py")
    assert is_protected_path("pytest.ini")
    assert is_protected_path("conftest.py")
    assert is_protected_path("/dev/null")
    assert not is_protected_path("fastapi/routing.py")
    assert not is_protected_path("docs_src/sse/tutorial001.py")


def test_parse_patch_hunks_ignores_tests_and_new_files():
    patch = """diff --git a/fastapi/routing.py b/fastapi/routing.py
--- a/fastapi/routing.py
+++ b/fastapi/routing.py
@@ -10,3 +10,3 @@ def route():
     x = 1
-    return x
+    return x + 1
diff --git a/tests/test_routing.py b/tests/test_routing.py
--- a/tests/test_routing.py
+++ b/tests/test_routing.py
@@ -1,2 +1,3 @@
 def test_route():
+    assert True
diff --git a/fastapi/new_mod.py b/fastapi/new_mod.py
--- /dev/null
+++ b/fastapi/new_mod.py
@@ -0,0 +1,2 @@
+def new_fn():
+    return 42
"""
    hunks = parse_patch_hunks(patch)
    assert len(hunks) == 1
    assert hunks[0].filepath == "fastapi/routing.py"
    assert "-    " not in hunks[0].old_string
    assert "return x" in hunks[0].old_string
    assert "return x + 1" in hunks[0].new_string


def test_ensure_unique_old_string_disambiguates_repeated_block():
    src = "\n".join(
        [
            "def first():",
            "    return None",
            "",
            "def target_fn():",
            "    flag = True",
            "    return None",
        ]
    )
    ambiguous = PatchHunk(
        filepath="pkg/mod.py",
        old_string="    return None",
        new_string="    return 1",
        old_start_line=6,
    )
    resolved = ensure_unique_old_string(src, ambiguous, max_lines=15)
    assert resolved is not None
    assert src.count(resolved.old_string) == 1
    assert "flag = True" in resolved.old_string


def test_build_read_file_response_honors_dual_truncation_cap():
    lines = [f"line_{i} = {i}" for i in range(1, 301)]
    src = "\n".join(lines)
    target = "line_210 = 210"
    resp = build_read_file_response(src, "pkg/big.py", focus_substring=target, spec=WindowSpec())
    assert resp["status"] == "ok"
    assert target in str(resp["content"])
    assert int(resp["end_line"]) - int(resp["start_line"]) + 1 <= 60
    assert len(str(resp["content"])) <= 2_600
    assert resp["is_truncated"] is True


def test_split_assignment_isolates_ood_and_canaries():
    assert assign_split("requests_7205", "psf/requests", set()) == "eval_ood_requests"
    assert assign_split("rich_3470", "Textualize/rich", set()) == "eval_indomain"
    assert assign_split("fastapi_9999", "fastapi/fastapi", {"fastapi_9999"}) == "eval_indomain"
    assert assign_split("fastapi_100", "fastapi/fastapi", {"fastapi_9999"}) == "train"


def test_g37_sampling_preserves_thinking_level_medium():
    assert "thinking_level: medium" in G37_SAMPLING_YAML
    assert "thinking_budget: 2048" in G37_SAMPLING_YAML


def test_promotion_gates_fail_closed():
    passing = {
        "vllm_logit_delta_max": 0.25,
        "vllm_gemma4_tool_parse_rate": 1.0,
        "vllm_restart_determinism": 1.0,
        "edit_old_string_verbatim": 1.0,
        "cohort_delta_tasks": 3.0,
        "median_sec_per_call": 19.5,
    }
    assert_promotion_ready(passing)

    failing = dict(passing, vllm_logit_delta_max=0.0)
    with pytest.raises(ValueError, match="vllm_logit_delta_max"):
        assert_promotion_ready(failing)


def test_validate_dataset_invariants_catches_substring_mismatch(tmp_path: Path):
    for name in ("eval_indomain", "eval_ood_requests"):
        (tmp_path / f"{name}.jsonl").write_text("", encoding="utf-8")
    bad_row = {
        "instance_id": "fastapi_1",
        "repo": "fastapi/fastapi",
        "split": "train",
        "mode": "edit_from_read",
        "filepath": "fastapi/app.py",
        "target_tool_call": {
            "type": "function",
            "function": {
                "name": "edit_file",
                "arguments": {"filepath": "fastapi/app.py", "old_string": "MISSING", "new_string": "Y"},
            },
        },
        "verify": {"read_window_content": "def f(): pass", "old_string": "MISSING", "new_string": "Y"},
    }
    (tmp_path / "train.jsonl").write_text(json.dumps(bad_row) + "\n", encoding="utf-8")
    with pytest.raises(AssertionError, match="absent from read_file window"):
        validate_dataset_invariants(tmp_path)


def test_validate_dataset_invariants_supports_multiturn_and_rejects_bad_stop(tmp_path: Path):
    from mle_pipeline.dataset_builder import _build_multiturn_records, _enclosing_symbol_name

    source = "\n".join(
        [
            "def first_fn():",
            "    return 1",
            "",
            "def compute_total(items):",
            "    total = 0",
            "    for x in items:",
            "        total += x",
            "    return total",
        ]
    )
    assert _enclosing_symbol_name(source, 7) == "compute_total"

    hunk = PatchHunk(
        filepath="pkg/calc.py",
        old_string="        total += x",
        new_string="        total += int(x)",
        old_start_line=7,
    )
    pos_row = {
        "instance_id": "calc_1",
        "repo": "owner/calc",
        "split": "train",
        "mode": "edit_from_read",
        "filepath": "pkg/calc.py",
        "symbol_name": "compute_total",
        "messages": [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": "Fix calc"},
            {"role": "assistant", "tool_calls": [{"type": "function", "function": {"name": "read_file", "arguments": {"filepath": "pkg/calc.py"}}}]},
            {"role": "tool", "name": "read_file", "content": source},
        ],
        "target_tool_call": {
            "type": "function",
            "function": {
                "name": "edit_file",
                "arguments": {"filepath": "pkg/calc.py", "old_string": "        total += x", "new_string": "        total += int(x)"},
            },
        },
        "verify": {"read_window_content": source, "old_string": "        total += x", "new_string": "        total += int(x)"},
    }
    task_eval = {
        "instance_id": "calc_2",
        "repo": "owner/calc",
        "problem_statement": "Cast items to int in compute_total",
    }
    pos_eval = dict(pos_row, instance_id="calc_2", split="eval_indomain")
    mt_rows = _build_multiturn_records(
        task=task_eval,
        hunk=hunk,
        source_text=source,
        pos_rec=pos_eval,
        split="eval_indomain",
        window_spec=WindowSpec(),
    )
    assert [r["mode"] for r in mt_rows] == [
        "recover_read_after_edit_error",
        "verify_after_edit",
        "stop_after_verify",
    ]
    assert mt_rows[-1]["target_tool_call"] is None
    assert "compute_total" in mt_rows[-1]["target_content"]
    assert "apply minimal verbatim edit_file." not in mt_rows[0]["target_thought"]

    neg_row = {
        "instance_id": "calc_2",
        "repo": "owner/calc",
        "split": "eval_indomain",
        "mode": "reject_distractor_edit",
        "filepath": "pkg/other.py",
        "target_tool_call": {
            "type": "function",
            "function": {"name": "read_file", "arguments": {"filepath": "pkg/calc.py"}},
        },
    }
    (tmp_path / "train.jsonl").write_text(json.dumps(pos_row) + "\n", encoding="utf-8")
    (tmp_path / "eval_indomain.jsonl").write_text(
        "\n".join(json.dumps(r) for r in ([neg_row] + mt_rows)) + "\n", encoding="utf-8"
    )
    (tmp_path / "eval_ood_requests.jsonl").write_text("", encoding="utf-8")
    inv = validate_dataset_invariants(tmp_path)
    assert inv["train_rows"] == 1
    assert inv["eval_indomain_rows"] == 4
    assert inv["total_verified"] == 5

    # stop_after_verify must fail closed if a tool call is attached.
    bad_stop = dict(
        mt_rows[-1],
        instance_id="calc_1",
        target_tool_call={"type": "function", "function": {"name": "submit_patch", "arguments": {}}},
    )
    (tmp_path / "train.jsonl").write_text(json.dumps(bad_stop) + "\n", encoding="utf-8")
    with pytest.raises(AssertionError, match="must not emit a tool call"):
        validate_dataset_invariants(tmp_path)


def test_v3_and_canary_notebooks_parse_ast_and_enforce_parity():
    import ast
    from mle_pipeline.generate_v3_notebook import build_notebook
    from mle_pipeline.generate_vllm_canary_notebook import build_canary_notebook

    nb_v3 = build_notebook()
    v3_src = "\n".join("".join(c["source"]) for c in nb_v3["cells"] if c["cell_type"] == "code")
    for cell in nb_v3["cells"]:
        if cell["cell_type"] == "code":
            ast.parse("".join(cell["source"]))
    assert "sf_ids[:len(sp_ids)] == sp_ids" in v3_src
    assert "f_ids[:len(p_ids)] != p_ids" in v3_src
    assert "n_lang_layers - 16" in v3_src
    assert "r=8," in v3_src
    assert "lora_alpha=8," in v3_src
    assert "MAX_SEQ_LEN = 3584 if IS_L4" in v3_src
    assert "best_eval_loss < init_eval_loss" in v3_src
    assert "submission_v3.zip" in v3_src
    assert "submission_v3_d3critic.zip" in v3_src

    nb_c = build_canary_notebook()
    c_src = "\n".join("".join(c["source"]) for c in nb_c["cells"] if c["cell_type"] == "code")
    for cell in nb_c["cells"]:
        if cell["cell_type"] == "code":
            ast.parse("".join(cell["source"]))
    assert "multiturn_zero_replacement_char" in c_src
    assert "multiturn_zero_tag_leak" in c_src
    assert "multiturn_error_recovery" in c_src
    assert "multiturn_clean_stop" in c_src
    assert "v3_edit_lora" in c_src

    from mle_pipeline.generate_colab_v3_1_notebook import build_colab_notebook

    nb_colab = build_colab_notebook()
    colab_src = "\n".join("".join(c["source"]) for c in nb_colab["cells"] if c["cell_type"] == "code")
    for cell in nb_colab["cells"]:
        if cell["cell_type"] == "code":
            ast.parse("".join(cell["source"]))
    assert '"edit_from_read": 260' in colab_src
    assert '"stop_after_verify": 110' in colab_src
    assert "r=16," in colab_src
    assert "lora_alpha=16," in colab_src
    assert "n_lang_layers - 16" in colab_src
    assert "submission_v3_1_d3critic.zip" in colab_src
    assert "submission_v3_1_b3pub.zip" in colab_src
    assert "edit_lora_v3_1.zip" in colab_src
