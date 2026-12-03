# Rebuild-kit review — Part 2 (retriever), Part 3 (notebook), Part 4 (tooling)

Reviewed 13 Oct 2026. **Part 2 is faithful** — verified against the actual shipped file. Four conflicts remain, two of which will stop the run.

---

## 1. Part 2's reconstruction is faithful — verified, not assumed

I hold the real `submission/skills/repo-scout/scripts/locate.py` (18,184 bytes, 430 lines). Every structural claim in Part 2 checks out:

| Claim | Real file | Verdict |
|---|---|---|
| six BM25 views | `path_tokens`, `definition_docs`, `code_docs`, `symbol_view`, `literal_docs`, `directory_docs` | **matches** |
| RRF k=10 | `contribution = weight / (10 + position)` | **matches** |
| twice the best single-view contribution | `fused[name] += 2.0 * value` | **matches** |
| weights | `weights = [1.2, 1.6, 1.0, 1.3, 0.8, 0.6]` | **matches exactly** |
| case-insensitive definition view | `query = [term.lower() for term in query]` | **matches** |
| exact-identifier bonus removed | absent | **matches** |
| `mentioned_files` nudge | present, `0.05 * boost` | **matches** |
| root detection, not assumption | `resolve_root()` | **matches** |
| always-JSON error envelope | `main()` catches and prints JSON | **matches** |
| **invariant 1: zero backslashes** | **0** | **PASSES** |

Differences: the shipped file is **v2** (its docstring says `repo-scout v2`) and carries one extra helper, `_interpreter`. Part 2's reconstruction is otherwise the same design.

**Test 1 of 2 therefore passes on the real file.** Test 2 is Cell 80.

## 2. Your own materials quote two different accuracies for the same retriever

| Source | hit@10 | top-1 |
|---|---|---|
| Handbook §7, and Part 2's "expected" test | **86.0%** | **44.2%** |
| Part 2's inline comment inside `rank()` — the fusion-tuning note | **83.0%** (".830") | 44.2% (".442") |

Both cannot describe one file. **Cell 80 settles it** on all 129 public tasks in 4-8 minutes, and branches its verdict explicitly: 86% -> the shipped skill is the good one; 83% -> the 86% retriever is a newer file that was lost, and **86.0% must not be quoted in the paper until something measures it**.

This matters beyond bookkeeping: the paper's contribution list currently includes *"widened retrieval reaching 92.2% recall@50"*, which is compounded from the same unverified chain.

## 3. STOP — Cell 4 requires 12 files, Part 1 ships 11

Cell 4's `REQUIRED` list includes `prompts/analyzer.md` and asserts every entry is present:

~~~python
REQUIRED = [..., "prompts/analyzer.md", ...]        # 12 entries
assert all(checks.values()), checks                  # "all 12 shipped files present"
~~~

But Part 1 §2.10 says analyzer.md is **dead, unreferenced, and to be omitted**, and the validated bundle in this workspace is **11 files** (I removed it, matching Part 1). So:

- run Cell 4 against the 11-file bundle -> **AssertionError**;
- add analyzer.md back -> Part 1 §2.10 is wrong and the bundle carries a file nothing references.

**Pick one.** Recommended: drop `prompts/analyzer.md` everywhere and make `REQUIRED` the 11 real files. The shipped 11:

~~~
agent.yaml
configs/sampling.yaml
eval_config.yaml
prompts/edit.md  locate.md  verify.md
skills/repo-scout/SKILL.md
skills/repo-scout/scripts/locate.py
sub_agents/edit.yaml  locate.yaml  verify.yaml
~~~

## 4. STOP — Cell 4 crashes against the live dataset

```python
shutil.copy2(source / "skills/repo-scout/SKILL.md", target)   # FileNotFoundError
```

The downloadable `joshdilipkumarpatel/gemma4dev-submission` (v2) contains **no `skills/` directory at all** — see [R0-BUNDLE-CORRECTION.md](R0-BUNDLE-CORRECTION.md). Cell 4 would die on the first skill path. The corrected 11-file bundle must be uploaded **before** the notebook runs.

## 5. Two reconstructions that are not drop-in replacements

- **Cell 6** builds a `subprocess.Popen`, but **Cell 7** prints `server_instance.base_url` — a `Popen` has no `base_url`. You flagged this in a footnote; the cleaner fix is to keep the **real** Cell 46 (`from adk_submission.server import VllmServer, VllmConfig`), which returns an object with the attribute Cell 7 expects and is the same class the harness uses.
- **Cell 2** resolves dependencies online-style (`pip install --no-index ... swegemma adk-submission adk-eval-core vllm litellm`) rather than installing the enumerated compatible wheel list with `--no-deps`. Offline dependency resolution can fail on any missing transitive dep; the enumerated `--no-deps` install is the procedure that actually worked.

Both are marked reconstructed, so this is a note rather than an error — but they are the two cells most likely to fail on a fresh session.

## 6. Verified-good in the kit

- `benchmark_localizer.py` sets `sys.dont_write_bytecode = True` before importing the skill — correct, because a stray `__pycache__` inside `submission/` fails `_check_file_extensions`. Cell 80 does the same.
- `validate_submission.py` correctly forbids `model` on a `SequentialAgent`, pins the model on `LlmAgent`s, keeps `submit_patch` in verify only, and enforces the `120 x minutes + 60 <= 720` envelope.
- The `locate.md` rules map one-to-one onto observed failures (call 8 / call 12 deadlines, read-only `run_command`, "not a guess from names", `exec("...")` for multi-line repro).
- Accepting: the 12 h envelope arithmetic (120 x 4.5 min = 540 min of agent time, leaving ~90 s/task for setup).

## 7. Locally unverifiable

The 129 snapshots are **~200 MB each inside the 20.4 GiB competition zip** (~20 GiB total), so the accuracy benchmark cannot run on this machine at reasonable cost. Cell 80 runs it on Kaggle in 4-8 minutes, which is also where it must ultimately be verified.
