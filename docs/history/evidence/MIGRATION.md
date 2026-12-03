# Migration map — where the old `research/` tree went

The project was reorganised on 12 Oct 2026. Nothing was lost: **270 files were moved and 150 internal links rewritten**. Use this table if you have an old path in a note or command.

**Prefix rules** (the common cases):

| Old | New |
|---|---|
| `research/kaggle_raw/` | `evidence/` |
| `research/kaggle_raw/main_*.md` | `evidence/competition-pages/main/*.md` |
| `research/kaggle_raw/paper_*.md` | `evidence/competition-pages/paper/*.md` |
| `research/kaggle_raw/topics/` | `evidence/forum/topics/` |
| `research/kaggle_raw/sample_submission/` | `submission/reference/` |
| `research/kaggle_raw/kernels/` | `evidence/notebooks/kernels/` |
| `research/tools/` | `tools/` (wheel lists under `tools/wheel-lists/`) |
| `research/submission-fixes/` | `submission/fixes/` |
| `research/_dl/submission/` | `submission/current/` |
| `research/_dl/reranker/` | `evidence/user-datasets/reranker/` |
| `research/paper/` | `docs/paper/` |
| `research/*.md` | `docs/{competition,model,harness,literature,plan}/` |

## Full file map (forum topic JSONs omitted — all `research/kaggle_raw/topics/N.json` → `evidence/forum/topics/N.json`)

| Old | New |
|---|---|
| `research/Computational-Goal-and-Plan.md` | `docs/plan/Computational-Goal-and-Plan.md` |
| `research/Gemma4-Developer-Agent-Deep-Research.md` | `docs/competition/Gemma4-Developer-Agent-Deep-Research.md` |
| `research/gemma4.md` | `docs/model/gemma4.md` |
| `research/HARNESS-README-RESOLUTIONS.md` | `docs/competition/HARNESS-README-RESOLUTIONS.md` |
| `research/harness.md` | `docs/harness/harness.md` |
| `research/KAGGLE-NOTEBOOK-SPEC.md` | `docs/plan/KAGGLE-NOTEBOOK-SPEC.md` |
| `research/kaggle_raw/aiwiki_body.md` | `evidence/third-party/aiwiki_body.md` |
| `research/kaggle_raw/aiwiki_gemma4_agent.md` | `evidence/third-party/aiwiki_gemma4_agent.md` |
| `research/kaggle_raw/aiwiki_raw.md` | `evidence/third-party/aiwiki_raw.md` |
| `research/kaggle_raw/competition_data_files.json` | `evidence/api/competition_data_files.json` |
| `research/kaggle_raw/forum_digest.md` | `evidence/forum/digest.md` |
| `research/kaggle_raw/forum_full_digest.md` | `evidence/forum/full_digest.md` |
| `research/kaggle_raw/forum_topics.json` | `evidence/forum/topics.json` |
| `research/kaggle_raw/forum_topics_all.json` | `evidence/forum/topics_all.json` |
| `research/kaggle_raw/forum_topics_full.json` | `evidence/forum/topics_full.json` |
| `research/kaggle_raw/HARNESS_README.md` | `evidence/harness/HARNESS_README.md` |
| `research/kaggle_raw/kernels/getting_started_source.json` | `evidence/notebooks/kernels/getting_started_source.json` |
| `research/kaggle_raw/kernels/joshdilipkumarpatel__gamma-mr-not-gamer.json` | `evidence/notebooks/kernels/joshdilipkumarpatel__gamma-mr-not-gamer.json` |
| `research/kaggle_raw/kernels/joshdilipkumarpatel__just-now-v12.json` | `evidence/notebooks/kernels/joshdilipkumarpatel__just-now-v12.json` |
| `research/kaggle_raw/kernels/joshdilipkumarpatel__notebook1595ff0ab9.json` | `evidence/notebooks/kernels/joshdilipkumarpatel__notebook1595ff0ab9.json` |
| `research/kaggle_raw/kernels/joshdilipkumarpatel__notebookfd0a82216f.json` | `evidence/notebooks/kernels/joshdilipkumarpatel__notebookfd0a82216f.json` |
| `research/kaggle_raw/kernels/ryanholbrook__getting-started-gemma-4-developer-agent.json` | `evidence/notebooks/kernels/ryanholbrook__getting-started-gemma-4-developer-agent.json` |
| `research/kaggle_raw/kernels.json` | `evidence/api/kernels.json` |
| `research/kaggle_raw/leaderboard.json` | `evidence/api/leaderboard.json` |
| `research/kaggle_raw/main_abstract.md` | `evidence/competition-pages/main/abstract.md` |
| `research/kaggle_raw/main_data-description.md` | `evidence/competition-pages/main/data-description.md` |
| `research/kaggle_raw/main_Description.md` | `evidence/competition-pages/main/Description.md` |
| `research/kaggle_raw/main_Evaluation.md` | `evidence/competition-pages/main/Evaluation.md` |
| `research/kaggle_raw/main_foundational-rules.md` | `evidence/competition-pages/main/foundational-rules.md` |
| `research/kaggle_raw/main_Model Selection, Budget, and Harness Rules.md` | `evidence/competition-pages/main/Model Selection, Budget, and Harness Rules.md` |
| `research/kaggle_raw/main_Prizes.md` | `evidence/competition-pages/main/Prizes.md` |
| `research/kaggle_raw/main_rules.md` | `evidence/competition-pages/main/rules.md` |
| `research/kaggle_raw/main_Timeline.md` | `evidence/competition-pages/main/Timeline.md` |
| `research/kaggle_raw/main_Upgraded Accelerators.md` | `evidence/competition-pages/main/Upgraded Accelerators.md` |
| `research/kaggle_raw/paper_abstract.md` | `evidence/competition-pages/paper/abstract.md` |
| `research/kaggle_raw/paper_data-description.md` | `evidence/competition-pages/paper/data-description.md` |
| `research/kaggle_raw/paper_Description.md` | `evidence/competition-pages/paper/Description.md` |
| `research/kaggle_raw/paper_Evaluation.md` | `evidence/competition-pages/paper/Evaluation.md` |
| `research/kaggle_raw/paper_foundational-rules.md` | `evidence/competition-pages/paper/foundational-rules.md` |
| `research/kaggle_raw/paper_judges.md` | `evidence/competition-pages/paper/judges.md` |
| `research/kaggle_raw/paper_rules.md` | `evidence/competition-pages/paper/rules.md` |
| `research/kaggle_raw/paper_Submission Requirements.md` | `evidence/competition-pages/paper/Submission Requirements.md` |
| `research/kaggle_raw/paper_Timeline.md` | `evidence/competition-pages/paper/Timeline.md` |
| `research/kaggle_raw/paper_tracks-and-awards.md` | `evidence/competition-pages/paper/tracks-and-awards.md` |
| `research/kaggle_raw/sample_submission/adapters/main_lora/adapter_config.json` | `submission/reference/adapters/main_lora/adapter_config.json` |
| `research/kaggle_raw/sample_submission/agent.yaml` | `submission/reference/agent.yaml` |
| `research/kaggle_raw/sample_submission/configs/sampling.yaml` | `submission/reference/configs/sampling.yaml` |
| `research/kaggle_raw/sample_submission/eval_config.yaml` | `submission/reference/eval_config.yaml` |
| `research/kaggle_raw/sample_submission/prompts/analyzer.md` | `submission/reference/prompts/analyzer.md` |
| `research/kaggle_raw/sample_submission/prompts/system.md` | `submission/reference/prompts/system.md` |
| `research/kaggle_raw/sample_submission/sub_agents/code_analyzer.yaml` | `submission/reference/sub_agents/code_analyzer.yaml` |
| `research/kaggle_raw/wheelhouse_files.json` | `evidence/api/wheelhouse_files.json` |
| `research/lit_code_graphs.md` | `docs/literature/lit_code_graphs.md` |
| `research/lit_failures_benchmarks.md` | `docs/literature/lit_failures_benchmarks.md` |
| `research/lit_rl_training.md` | `docs/literature/lit_rl_training.md` |
| `research/lit_smallmodel_posttrain.md` | `docs/literature/lit_smallmodel_posttrain.md` |
| `research/lit_testtime_control.md` | `docs/literature/lit_testtime_control.md` |
| `research/ORGANIZER-NOTEBOOK-AND-ASSET-REVIEW.md` | `docs/competition/ORGANIZER-NOTEBOOK-AND-ASSET-REVIEW.md` |
| `research/paper/PAPER-DRAFT.md` | `docs/paper/PAPER-DRAFT.md` |
| `research/paper/REFERENCES.md` | `docs/paper/REFERENCES.md` |
| `research/priorart.md` | `docs/literature/priorart.md` |
| `research/PYTHON313-WHEELHOUSE-PLAN.md` | `docs/plan/PYTHON313-WHEELHOUSE-PLAN.md` |
| `research/README.md` | `README.md` |
| `research/Related-Work.md` | `docs/literature/Related-Work.md` |
| `research/submission-fixes/eval_config.yaml` | `submission/fixes/eval_config.yaml` |
| `research/submission-fixes/README.md` | `submission/fixes/README.md` |
| `research/submission-fixes/sampling.yaml` | `submission/fixes/sampling.yaml` |
| `research/tools/competition_wheel_names.txt` | `tools/wheel-lists/competition_wheel_names.txt` |
| `research/tools/example_wheel_names.txt` | `tools/wheel-lists/example_wheel_names.txt` |
| `research/tools/wheelhouse_names.txt` | `tools/wheel-lists/wheelhouse_names.txt` |
| `research/tools/wheel_compat_audit.py` | `tools/wheel_compat_audit.py` |
| `research/_dl/reranker/dataset-metadata.json` | `evidence/user-datasets/dataset-metadata.json` |
| `research/_dl/reranker/reranker_records.jsonl` | `evidence/user-datasets/reranker_records.jsonl` |
| `research/_dl/submission/agent.yaml` | `submission/current/agent.yaml` |
| `research/_dl/submission/configs/sampling.yaml` | `submission/current/configs/sampling.yaml` |
| `research/_dl/submission/eval_config.yaml` | `submission/current/eval_config.yaml` |
| `research/_dl/submission/prompts/analyzer.md` | `submission/current/prompts/analyzer.md` |
| `research/_dl/submission/prompts/edit.md` | `submission/current/prompts/edit.md` |
| `research/_dl/submission/prompts/locate.md` | `submission/current/prompts/locate.md` |
| `research/_dl/submission/prompts/system.md` | `submission/current/prompts/system.md` |
| `research/_dl/submission/prompts/verify.md` | `submission/current/prompts/verify.md` |
| `research/_dl/submission/sub_agents/code_analyzer.yaml` | `submission/current/sub_agents/code_analyzer.yaml` |
| `research/_dl/submission/sub_agents/edit.yaml` | `submission/current/sub_agents/edit.yaml` |
| `research/_dl/submission/sub_agents/locate.yaml` | `submission/current/sub_agents/locate.yaml` |
| `research/_dl/submission/sub_agents/verify.yaml` | `submission/current/sub_agents/verify.yaml` |
| `research/_dl/wheel_names.txt` | `evidence/user-datasets/user_wheel_names.txt` |
