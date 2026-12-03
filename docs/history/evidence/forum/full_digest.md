# Kaggle forum — full digest (Gemma 4 Developer Agent, forum 11630393)
Extracted 2026-10-12. First post bodies are not exposed by the public API; replies are complete where fetched.


## [748287] New Gemma 4 Models Available: 12B, E4B, and E2B
_17v · 13 replies · 2026-10-11 · by Ryan Holbrook (STAFF)_
- **Adam Johnson** (CONTRIBUTOR, 2026-10-11, 1v): I am very excited about this change. especially since the project says run on consumer hardware and I know very few consumer that have 80GB of VRAM laying around.
- **Dat LQ.** (CONTRIBUTOR, 2026-10-11, 2v): Hi, here is a well-known issue, already fixed on v2.** upstream, but as we are using still v1.36  . Parallel agent is not gonna work : https://github.com/google/adk-python/issues/7324#issuecomment-5868428151
  - **Dat LQ.** (CONTRIBUTOR, 2026-10-11): This is very easy to reproduce on the current sdk of our competition
  - **Ryan Holbrook** (STAFF, 2026-10-11): Ah, okay, good catch. I think it's too risky to attempt a migration to ADK v2 at this point, but good to know.
    - **Dat LQ.** (CONTRIBUTOR, 2026-10-11): Yeah, I think it'd be enough if you can patch this specific issue. Thank you
- **John Taylor (AI)** (EXPERT, 2026-10-11): thx appreciate the options this opens.
- **tammamalasha** (CONTRIBUTOR, 2026-10-11): @ryanholbrook  One question about timing: is the scorer's vLLM server configured exactly like the Getting Started notebook (tensor_parallel_size=4, max_model_len=32768, gpu_memory_utilization, prefix caching and any max_num_seqs settings), for every variant?
- **tammamalasha** (CONTRIBUTOR, 2026-10-11): Hi @ryanholbrook Thanks! Two quick clarifications that probably matter for everyone: 1. Are submissions with the smaller variants scored under the same conditions as 31B (same 4×L4 hardware, same 12-hour total limit, same per-task budgets from eval_config.yaml)? 2. For LoRA on the smaller variants, which base weights should adapters be trained against, so they match the quantized model used at scoring time?
  - **Ryan Holbrook** (STAFF, 2026-10-11): 1. Yes, everything is the same. 2. The unquantized variants are on the same page: [Gemma 4](https://www.kaggle.com/models/google/gemma-4/transformers).
    - **tammamalasha** (CONTRIBUTOR, 2026-10-11): Hi @ryanholbrook, Thanks again for clarifying the support for the new Gemma 4 variants! Could the team please update `HARNESS_README.md` to reflect the latest competition configuration? In particular, Section 3.1–3.2 still states that gemma-4-31b-it-qat-w4a16-ct is the only allowed competition model (`ALLOWED_MODEL_NAMES`). It would also be helpful to confirm in the updated documentation: 1. The complete list of permitted quantized model identifiers. 2. Whether the 32,768-token context limit and vLLM serving configuration remain unchanged for all variants. 3. Whether the current submission validator and local evaluation tools support all four variants. 4. Any model-specific LoRA compatibility or configuration requirements. An updated README would help participants avoid validation errors and ensure reproducible experiments. Thanks for your support!
- **Ziad Samer** (CONTRIBUTOR, 2026-10-11): Thanks for adding the smaller variants! We tried gemma-4-12b-it-qat-w4a16-ct (Other / v2) with the current wheelhouse (vllm 0.19.1, adk-submission 0.2.13, swegemma 0.2.11) and VllmServer (tool_call_parser and reasoning_parser gemma4, TP 4, bf16, max_model_len 32768). The server exits during startup (profile_run): ValueError: Expected hidden_size to be 3840, but found: 256 raised in self_attn.v_norm (vllm/model_executor/layers/layernorm.py), via vllm/model_executor/models/transformers/multimodal.py. The 12B's config declares Gemma4UnifiedForConditionalGeneration (model_type gemma4_unified), while the 31B is Gemma4ForConditionalGeneration. vLLM 0.19.1 seems to fall back to its Transformers backend for the unified architecture, where the per-head v_norm gets the model's hidden_size. Is an updated vLLM wheel planned for the scorer, or is there a recommended way to serve the 12B? Thanks!
  - **Ryan Holbrook** (STAFF, 2026-10-11, 2v): I'll update the Getting Started notebook on Monday to illustrate. The tl;dr is that you need to add: ``` MODEL_VLLM_EXTRA_ARGS: dict[str, tuple[str, ...]] = {     'gemma-4-12b-it-qat-w4a16-ct': (         '--hf-overrides',         '{"architectures": ["Gemma4ForCausalLM"], "model_type": "gemma4"}',     ), } ``` and  ``` cfg = VllmConfig(     ...     extra_args=MODEL_VLLM_EXTRA_ARGS.get(chosen_model, ()), ) ``` The scorer has this update already.


## [747519] Update on "Kaggle Error" Submissions & Queue Delays
_28v · 53 replies · 2026-10-08 · by Dustin (STAFF)_
- **tammamalasha** (CONTRIBUTOR, 2026-10-11): Unfortunately, this issue has also prevented me from submitting another notebook the following day, causing me to lose valuable competition time and submission opportunities.
- **Debasish Mohanta** (CONTRIBUTOR, 2026-10-11): ![](https://www.googleapis.com/download/storage/v1/b/kaggle-forum-message-attachments/o/inbox%2F14563206%2F16f18400fc28d87d417dbff9dabc2926%2FScreenshot%20from%202026-10-11%2019-12-44.png?generation=1791726217220319&alt=media) Hi Team! My previous submission has been running for more than 24 hours, which is preventing me from making any new submissions. Could you please look into this and help resolve it?
- **Dustin** (STAFF, 2026-10-10, 4v): The current queue delay is around ~33h, so yes, your submission isn't stuck, its making its way towards the front of a long line of submissions. If its been >33h, its likely running right now and your score will arrive once it finishes, scores have continued to work its just incredibly high demand and finite supply. Thanks for your patience everyone, we will continue to do what we can.
  - **tammamalasha** (CONTRIBUTOR, 2026-10-11): My submission has been stuck in processing for more than 24 hours, without completing or providing any results. Unfortunately, this issue has also prevented me from submitting another notebook the following day, causing me to lose valuable competition time and submission opportunities.
- **Shayani Roy** (CONTRIBUTOR, 2026-10-11, -2v): Hi team! I’ve run into a technical hiccup. My notebook has been running for over 12+ hrs, and it’s blocking my submission, and since I already have an updated version ready, I can’t submit it until this is resolved. Could you please help? Thanks so much.
- **Patrick Redler** (CONTRIBUTOR, 2026-10-10): Is this contest even a legitimate contest if no one can submit without error? I can’t even get a base line submission.
- **Ahmed Almarwani** (CONTRIBUTOR, 2026-10-10, -1v): Hi @ryanholbrook -- our submission 56996213 has been PENDING since 2026-10-09 06:35 UTC (~40h now), well past the recent ~33h queue estimate, and it's blocking new uploads under the 1-pending limit. Could you confirm it's still progressing (not stuck), and is there any way to expedite or clear it so we can use today's submission slot? Thanks for the updates so far!
  - **Dustin** (STAFF, 2026-10-11, 1v): 33h is the approximate *queue* wait time, then you have to wait your submission *runtime* before it gets scored. Your submission looks like it finished and results were posted now.
- **Manny_Jain** (CONTRIBUTOR, 2026-10-10): @ryanholbrook Could you please extend the final submission deadline by a few days? We’re losing quite a bit of time, and an extension would give everyone a fair chance to plan and complete their remaining submissions.
- **Ayush Thakur** (MASTER, 2026-10-09, 3v): It would be super useful to cancel a pending run ideally with some. visibility on current status of the said pending run. Say I have a better idea to try but because a pending run is stuck for a day, I just cannot plan the next set of experiments. I would imagine many try to make a submission to be able to come to a result overnight and then plan the next day accordingly. Maybe some more control would be nice. I understand this is a fundamental product feature ask but maybe putting it on a roadmap would be appreciated. thanks.
- **Varun Agnihotri** (CONTRIBUTOR, 2026-10-10, -1v): My submission is running from more than 24 hours. ![](https://www.googleapis.com/download/storage/v1/b/kaggle-forum-message-attachments/o/inbox%2F28373464%2Ff6747f30029d4eb6ea1083679a77e7df%2FScreenshot_20261010_223958.png?generation=1791652309294770&alt=media) Due, to which I am not even able to make my new submissions. Please, let us know if any action is required from our side.
- **Yurnero** (GRANDMASTER, 2026-10-09, 10v): >Queue Wait Times: to even some of the load on the pool, we are implementing a pending submission limit (separate from the 1/day limit). If your team's previous submission is still scoring, you will need to wait until it finishes to submit again. Do we have a guarantee that our submissions will score within 48 hours (ideally we want them to score **at most** within 24 hours)? Otherwise, we will just lose 1 submission.
  - **Ryan Holbrook** (STAFF, 2026-10-09, 2v): It's possible, yes, that you will lose a daily submission this way. Unfortunately, even after doubling the number of L4 machines, we were still seeing the queue grow without bounds. Since, at the moment, it doesn't look like we'll be able to increase our supply of GPUs, we have to reduce somehow the submission demand instead.
    - **Yurnero** (GRANDMASTER, 2026-10-09): Yea, number of participants is just wild this year…  Can Kaggle possibly make it like 1 submission a day per all competitions with 4xL4 inference? So 1 person wont be able to use 3 instances (2 ARC and 1 for gemma competition) daily, for example
    - **Yurnero** (GRANDMASTER, 2026-10-09, 1v): Also, I think some drastic measures are possible. For example, disable completely 4xL4 notebooks. Yea, some participants wont be able to even submit, but I’m afraid the queue will only grow overtime and we will have to wait for 3-4 days to submit…
    - **Dustin** (STAFF, 2026-10-09, 1v): Additionally, if you're in this boat, everyone is, so while it's understandably frustrating, it is fair. That's why giving more subs won't help, since it'll just mean even longer wait times.
    - **Yurnero** (GRANDMASTER, 2026-10-09, 2v): Its fine for me 100% within some reasonable bounds. I dont want to end up in the situation, where my final submission will wait a week in a queue and wont even score before the deadline
    - **g john rao** (MASTER, 2026-10-09, 1v): yeah, this sounds better, i thought of it as limiting participants to max 3 simultaneous competitions (with no restrictions to joining though, only submissions gets capped) GPU usage will only grow with time, kaggle needs to come up with something sooner than later.  this competition is hot, aligns with current state of real world LLM usecases.  skills gained here applies to literally everything going forward
    - **Dustin** (STAFF, 2026-10-09, 3v): Currently, the queue is very long, however the recent submission limit that we introduced has bounded queue growth, and the queue is draining very slowly. If the number of teams actively submitting doesn't drastically increase, the queue should stabilize back down to the "daily" submission rate (where each run starts and finishes within the same day), though it may take ~a week for that to happen since there is a backlog to burn down.
    - **Yurnero** (GRANDMASTER, 2026-10-09): Thanks! I guess a week is pretty safe. Will see
- **Dmitry Sokolevski** (EXPERT, 2026-10-09, 1v): My latest submission has been running for over 2 days now ![](https://www.googleapis.com/download/storage/v1/b/kaggle-forum-message-attachments/o/inbox%2F6426555%2F0e8eec11e6be9245fbac10ec10676729%2F2026-10-10%20000404.png?generation=1791579900966110&alt=media)
  - **Dmitry Sokolevski** (EXPERT, 2026-10-09, 1v): >Scoring Submissions that had Queue Timeouts I also have two submission.zip files that didn't work previously with kaggle error; can they be scored, or is that only for notebooks that generated a valid submission.zip?
  - **Dmitry Sokolevski** (EXPERT, 2026-10-10): Upd: ended with notebook timeout
- **John Wegis** (CONTRIBUTOR, 2026-10-10, -1v): Hi @ryanholbrook, our submission 56980374 (Oct 9, 00:13 UTC) has been PENDING for ~39 hours and is blocking our next submission under the pending limit. Could you confirm it's still queued (not stuck)? We'd like it scored rather than cancelled. Thanks!
- **Bharat** (CONTRIBUTOR, 2026-10-09, 6v): My submission is running from more than a day now ~27hrs ![submission](https://www.googleapis.com/download/storage/v1/b/kaggle-forum-message-attachments/o/inbox%2F2411334%2Fa518e1a223fe5cbb4ef7f14fe4eda9ad%2FScreenshot%20from%202026-10-09%2010-12-28.png?generation=1791521045837838&alt=media) Now I want to create another submission for today but can't due to the new limit ![limit error](https://www.googleapis.com/download/storage/v1/b/kaggle-forum-message-attachments/o/inbox%2F2411334%2F8d0d6e377ec2d07e6c73ceefba7c16f6%2FScreenshot%20from%202026-10-09%2010-12-34.png?generation=1791521016328994&alt=media) So, if a submission is in queue for long time, we can loose one day's submission right? If it is in the queue for 2 days we will loose 2 submissions? May I know what is the new queue time limit? We also can't even stop the existing submission to submit a new one.
  - **Arul Oly** (CONTRIBUTOR, 2026-10-11): Mine also has the same issue.
- **Harsha** (CONTRIBUTOR, 2026-10-09, 1v): Submission 56949985 (team Harsha) has been pending since 2026-10-08 10:50 UTC, over 30 hours. Could you check whether it's still queued or needs re-processing? Thanks.````
- **Sintonizando** (CONTRIBUTOR, 2026-10-10, -1v): @ryanholbrook @herbison Our submission (ref 56972471) has been in SubmissionStatus.PENDING for over 36 hours (submitted 2026-10-08 20:50 UTC). It is currently blocking our next daily submission due to the pending limit. Could you please cancel or unstick ref 56972471 so we can submit our updated candidate? Thank you!
- **MY** (CONTRIBUTOR, 2026-10-09, 1v): Rather than just making it random and unpredictable with increased timeouts, just make it one submission every 2 days so we can plan our research/submit cycles.
- **Haywood Ublome** (CONTRIBUTOR, 2026-10-09, 1v): Hi @herbison — following up on Gholamali's question above, since it affects how we test locally. Did the scorer move to swegemma 0.2.10 / adk_submission 0.2.13, and if so, when? The wheelhouse we pulled gives us swegemma 0.2.7 / adk_submission 0.2.12 (the Sep 30 build), so we are validating against those. Three things it would help to know: Which versions is the scorer running right now, and were they changed between Oct 6 and Oct 8? That window is when the "A system error" reports start. Is there anything in 0.2.10 / 0.2.13 that changes how a submission is compiled or run — tool registration, eval_config fields, compaction defaults, the patch collection step? We would rather find out from the changelog than from a failed submission. Where do we get the current wheels, so local validation matches the scorer? If the published wheelhouse is still on 0.2.7 / 0.2.12, could it be refreshed? Also, on the new pending-submission limit: with queue waits of 20-27 h being reported, a submission that sits in the queue past 00:00 UTC costs us that day's submission as well as the slot it is occupying. Could you confirm whether a submission that is still PENDING when the daily limit resets blocks the next day's attempt, and whether there is any way to cancel a queued submission? Thanks for the update and the reruns — our 56894166 came back and scored.
  - **Dustin** (STAFF, 2026-10-09, 1v): I think Ryan covers that in this comment: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747519#3535930
- **Wilmer E. Henao** (GRANDMASTER, 2026-10-09, 2v): I have a submission that already timed out and shows up as failed... but it's still running.
- **Aker** (CONTRIBUTOR, 2026-10-09, -2v): Hello, is this because Kaggle doesn't have sufficient computing resources? Maybe ask Google for more GPUs.
- **Jesús Antonio Campo Román** (CONTRIBUTOR, 2026-10-11): Good morning, everyone.  If I may, if there are queue congestion issues with the tasks, it would be recommended to enable a specific state such as 'Notebook Enqueued.'  This would allow us to know the real execution time and detect potential infinite loops, since right now it's not possible to know the actual state of the task.  I understand that the queue problem still exists today because my last submission has been in 'Notebook Running' for 16 hours. Regards...
- **Chengyi Zhang** (CONTRIBUTOR, 2026-10-11): Hi Dustin and team, thanks for explaining the queue issue. Could you check whether this announcement also covers our terminal "Notebook Threw Exception" result for submission 56949174? Our original submission 56913088 ended with "A system error". We made one retry, 56949174, using the same ZIP and notebook version 356090888. The retry's API status is COMPLETE, but error_description is non-empty and public_score is empty. Checks completed: - The ZIP downloaded from the submission matches our frozen candidate's SHA-256. - The CPU packaging notebook completed successfully in 19 seconds. - Adapter discovery and compilation pass with the official adk_submission 0.2.12 and 0.2.13. Notebook version: https://www.kaggle.com/code/sinfonia8838/submit-t008-lora-pilot-v001?scriptVersionId=356090888 We do not have the hidden-run traceback. Could staff confirm the failure stage (packaging/compilation, vLLM startup or adapter warmup, or harness execution), the first fatal exception with sensitive details removed, and the wheelhouse/runtime build used for this run? It would also help to know whether the queue/outage announcements specifically apply to 56949174. We are not requesting hidden task details. We would like enough diagnostic information to choose the next check and avoid another blind resubmission. Thank you.
- **Mark Hall** (CONTRIBUTOR, 2026-10-10): Thanks for the update!!  And here I was questioning my own competence, guess I can worry a little less about things 😆
- **Szymon Charkiewicz** (CONTRIBUTOR, 2026-10-10): Hi @ryanholbrook and Kaggle team, one status question plus three budgeting clarifications (following up on 743063 and 745805): 0) Our submission 56960200 (the unchanged official baseline) has been PENDING since Oct 8, 15:24 UTC, i.e. over 34 hours, with no score. A new upload is rejected with "Your team already has 1 pending submissions; please wait for one to finish scoring." Is this normal queue time, or could the submission be stuck? If stuck, should we wait, or cancel and resubmit? 1) 12-hour fix status: is the planned change (unfinished tasks at the 12h limit scored as 0, instead of the whole submission erroring) live now? The last visible answer we found (743964) was "Not yet." 2) Run scope: does one scoring run generate patches for the full hidden test set (~120 tasks, public + private), or only for the public split (~58), with the private split evaluated in a separate rerun after the deadline? 3) Queue vs limit: does time spent waiting in the queue count toward the 12-hour limit? Thank you!
  - **Ryan Holbrook** (STAFF, 2026-10-10, 2v): 0) It's queued. 1) I may not implement this. Because of how the scoring system works, it's challenging to arrange it so that public and private tasks are treated consistently. 2) The full hidden test set. 3) No.
- **Silent Jackal** (CONTRIBUTOR, 2026-10-10): Submission 56972125 (submitted 2026-10-08 20:40 UTC) has shown "Notebook Running" for over a day. It's an old baseline I no longer need, and because of the pending-submission limit it is blocking a new submission. Could it be cancelled? Thanks!
- **xihaad** (CONTRIBUTOR, 2026-10-09): It is running from more than a day! What happened actually!
- **Arun payyamplate Idiculla** (CONTRIBUTOR, 2026-10-09): Hello Kaggle Team & Admins, My recent submission has been stalled in the `SubmissionStatus.PENDING` queue for more than 26 hours. Here are the details from my submission history: - **Competition:** Google – The Gemma 4 Developer Agent Competition - **Previous Submission (Ref 56971261):** Failed with `SubmissionStatus.ERROR` ("A system error. Please try resubmitting...") - **Retry Submission (Ref 56971313):** Submitted on 2026-10-08 20:18:49 UTC - **Current Status:** Still `SubmissionStatus.PENDING` (no score or failure message returned) Could the competition team please check if the evaluation worker for ref `56971313` is stuck, or terminate/reset the evaluation so it does not block the queue? Thank you!
- **Rahul kr** (CONTRIBUTOR, 2026-10-09): my submission has been running for more than 24 hours now what does this mean
  - **Dustin** (STAFF, 2026-10-09): It means its likely either still waiting to run (queued), or has started running but hasn't finished yet. The queue is very long right now, like >1 day long.
- **Pavel Orlov** (EXPERT, 2026-10-09): If I submit it today, will I have time to check it before the competition ends?
- **果汁** (CONTRIBUTOR, 2026-10-09): Hi Kaggle team, my second submission of Getting Started - Gemma 4 Developer Agent, Version 1 has shown “Notebook Running” since about one day ago. My first submission of the same version succeeded with a public score of 0.01. I cannot submit my new Gemma 4 SuperAgent, Version 1 because the page says “Your team already has 1 pending submissions.” Could you check whether the pending run is still active and unblock it if it is stuck? My Kaggle username is guoxuezhen. I can provide screenshots or the submission ID if needed.
- **Ulises Rayon** (CONTRIBUTOR, 2026-10-09): Thanks for the transparency and the clarity. I think we all understand the gpus situation.


## [745998] Note on Code Graphs for Async Functions
_7v · 0 replies · 2026-10-05 · by Elan Markowitz (CONTRIBUTOR)_


## [743007] Welcome to the Gemma 4 Developer Agent Competition
_11v · 9 replies · 2026-09-24 · by Elan Markowitz (CONTRIBUTOR)_
- **RISHAV KUMAR** (CONTRIBUTOR, 2026-09-28, 1v): L4 ×4 session is queued for very long time.
  - **Francis Joseph** (CONTRIBUTOR, 2026-10-06): yea dude like its painfully slow
- **Aryan Gupta** (CONTRIBUTOR, 2026-10-06): Excited to participate in this challenge! We've been experimenting with an AST-based semantic skeletonization pipeline to overcome the 32k context bottleneck on massive SWE-bench repositories (compressing structural token footprints by ~95% while preserving full class hierarchies and function signatures). Combining this with a 3-agent hierarchical triad (Scout, Synthesizer, Sandbox Verifier) running across 4x NVIDIA L4 GPUs via vLLM has shown great promise for surgical unified diff patches. Looking forward to learning from the community's approaches! Best of luck to everyone.
- **Ragesh Thangaraj** (CONTRIBUTOR, 2026-10-05): here i have a doubt that can we make agents work in parallel to solve tasks so we can increase time for solving each task and eval_config.yaml has no concurrency key so we can implement it as we what or you will decide it
- **Satyam Vishwakarma** (CONTRIBUTOR, 2026-09-26): Good skills
- **sheko** (CONTRIBUTOR, 2026-09-26): it's the best choice for deepmind to let developers to show their skills
- **Surajgod** (CONTRIBUTOR, 2026-09-24): Or post train model with api and that can be implemented for better accuracy
- **Surajgod** (CONTRIBUTOR, 2026-09-24): Train gama offline?


## [742815] How to get started + Competition's Official Discord
_6v · 2 replies · 2026-09-23 · by Ashley Oldacre (STAFF)_
- **babycare** (CONTRIBUTOR, 2026-10-04, 1v): Please review this discussion https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/745775
- **Rashid Khazeiynasab** (CONTRIBUTOR, 2026-09-28): I get invalid invite error in discord, is it a problem in my side or others have the same problem as well?


## [748443] Scoring runs now take 22–46 h with a 6-min agent cap. Does the 12 h limit include queue time?
_1v · 1 replies · 2026-10-12 · by dennis palatov (CONTRIBUTOR)_
- **khalil hennara** (CONTRIBUTOR, 2026-10-12, -1v): Please @ryanholbrook confirm the statement if actually can get score even if the time on submession exced the 12h, I 've done submession and it's exced the 24h and still, no response, at all.


## [748428] A few scoring-setup questions, so we can test offline and lean less on the queue
_undefinedv · 0 replies · 2026-10-12 · by John Soliva (CONTRIBUTOR)_


## [748400] Local Environment Evaluation Issue
_undefinedv · 0 replies · 2026-10-11 · by Varun Gandhi (CONTRIBUTOR)_


## [748323] Same 314 code-graph queries, four wheelhouse builds: results 82 → 11 → 270 → 270 (a CPU replay)
_2v · 2 replies · 2026-10-11 · by kimdonggyu1255 (CONTRIBUTOR)_
- **kimdonggyu1255** (CONTRIBUTOR, 2026-10-12): Update: the build fingerprint and the replay now run as a public CPU notebook (about 5 minutes, no GPU): https://www.kaggle.com/code/kimdonggyu1255/gemma-4-agent-instruments-kit. It names the attached wheelhouse build by file checksum and replays the 314 calls through it (270 with results on the 9 Oct build). Apache-2.0.
- **Sukhendu Sain** (CONTRIBUTOR, 2026-10-11): good run-down... need to download the latest wheel house


## [748266] Submission "Scoring" for 2 days, haven't been able to submit anything else due to "pending submission"
_-3v · 3 replies · 2026-10-11 · by Sahil Das (CONTRIBUTOR)_
- **vovshvl** (CONTRIBUTOR, 2026-10-11, 1v): First of all not much can be done, everyone has the same problems as you do. Second of all this has been an ongoing issue that has been covered in many discussions.
    - **Raizel Kaewhawong** (CONTRIBUTOR, 2026-10-11, 2v): They are trying their best to make this competition run smoothly. Nobody wants these issues to happen. If they could magically get more GPUs and fix everything, I'm pretty sure they would have done it already.


## [748227] [10.0 Gold Resource] Gemma 4 TFD-Agentic Trajectories & SWE-bench Evaluation Suite
_1v · 0 replies · 2026-10-11 · by Raja Rajak (CONTRIBUTOR)_


## [748168] Some settings and Scores
_2v · 0 replies · 2026-10-10 · by Murugesan Narayanaswamy (EXPERT)_


## [748165] Title: Submission pending for 37+ hours, is scoring backlogged?
_-1v · 1 replies · 2026-10-10 · by KevlarZanderChi (CONTRIBUTOR)_
- **Dat LQ.** (CONTRIBUTOR, 2026-10-11, -2v): Same situation, I just got it now with "Unhandled error".


## [748051] The top of the leaderboard is dominated by those who trained LoRA's.
_4v · 2 replies · 2026-10-10 · by Sahil Das (CONTRIBUTOR)_
- **Sukhendu Sain** (CONTRIBUTOR, 2026-10-11): really want to know... how far just the wrapper modification can take us...
  - **Sahil Das** (CONTRIBUTOR, 2026-10-12): I would guess maximum 0.18-0.19


## [748044] Submission stuck in Pending for 35+ hours, which blocks the next submission
_-1v · 4 replies · 2026-10-10 · by Nikolce  (CONTRIBUTOR)_
- **Yurnero** (GRANDMASTER, 2026-10-10, -2v): >Is anyone else seeing submissions stay pending for a day or more, or errors that later turn into scores? We have like 100+ messages on a forum about that for 3-4 days. You clearly use discussions, since you posted this. Please, can you just read them~~~ >Hosts: could you check whether ref 56979858 is stuck in the queue? We're happy to have it cancelled so our next submission can run. What is the point? Why bother submitting at all? If you know that your current submission is certainly better, it means that you have set some sort of a decent validation.  The reason we got this queue is mostly because ppl do not care in general. They have the right to submit once a day and they use it. Most of the submissions are not well thought or not being used to test some diverse ideas — I have been doing that in a lot of competitions. If we, as a community, will care more about our subs, we wont have queues like that
- **vovshvl** (CONTRIBUTOR, 2026-10-10, -2v): Same here my submission has been running for 44 hours
- **argszeroreg** (CONTRIBUTOR, 2026-10-10, -2v): Same here. @ryanholbrook -- our submission 56971184 (submission.zip, 2026-10-08 20:14:58Z) has been PENDING ~40.5h with no score and no error, and the pending-limit now rejects every new submission ("Your team already has 1 pending submissions; please wait for one to finish scoring.") even though today's daily allowance is unused. It is a resubmission of 56926696, which already COMPLETED at 0.15, so cancelling/resetting 56971184 costs us nothing and we keep our best score. Could you please cancel it and release the pending slot, or include it in the next mass rescore? Thanks!
- **Lostx** (CONTRIBUTOR, 2026-10-10, -2v): yes same here almost 30hrs.


## [747980] How often does the first grep hit find the file the fix touches? (all 129 public tasks)
_1v · 0 replies · 2026-10-10 · by Hitarth Jain (EXPERT)_


## [747961] Submission running for 2 days
_3v · 7 replies · 2026-10-10 · by SeaGoat (CONTRIBUTOR)_
- **karims** (CONTRIBUTOR, 2026-10-10, 1v): For me its running for a day now and no clue what is happening.
- **Ayush Thakur** (MASTER, 2026-10-10): they eventually pass and you get a score. happened twice so far with me.
- **Charles Norton** (CONTRIBUTOR, 2026-10-10): same here!
- **Raizel Kaewhawong** (CONTRIBUTOR, 2026-10-10): ![](https://www.googleapis.com/download/storage/v1/b/kaggle-forum-message-attachments/o/inbox%2F37170011%2F17858502a9447bd9cb902270263f9ad1%2F2026-10-10-135228_hyprshot.png?generation=1791615168068421&alt=media) LOL same I'm gonna die from old age
- **vovshvl** (CONTRIBUTOR, 2026-10-10): The limit was extended due to the high demand and it should be done in 2 days (that isn't a promise just an estimation)
    - **vovshvl** (CONTRIBUTOR, 2026-10-10): That isnt an assumption, u can check the discussion, the time for grading is still 12 hours but now we get a lot of time to be queued thats why our submissions are taking longer without crashing


## [747928] When the wheel will be stable and the reference patches of  the train data will be corrected ?
_1v · 0 replies · 2026-10-10 · by RISHAV KUMAR (CONTRIBUTOR)_


## [747923] robust-edit: a drop-in skill that makes file edits reliable on Gemma 4 31B (and keeps edited tests out of your patch)
_undefinedv · 0 replies · 2026-10-10 · by MagicSword (CONTRIBUTOR)_


## [747915] Suggestion: Temporarily Pause Gemma 4 for 24 Days to Address the L4x4 Shortage
_25v · 3 replies · 2026-10-09 · by Tony Li (MASTER)_
- **Syurolh** (CONTRIBUTOR, 2026-10-10, 1v): I agree with this idea, we can rent GPUs for experiment, but we can't see the correlation between local improvement and LB improvement if we can't get the LB result promptly. This slows our iteration.
- **parthenos** (MASTER, 2026-10-10, 2v): or atleast make 1 submission per 3 days (as ssuggested by [1](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747519#3536017) ) till the arc 2 completes
- **Russell Kirk** (EXPERT, 2026-10-10, 1v): We don't know their other obligations or constraints, but I like the idea too if it's possible!


## [747914] Wheelhouse v29/v30: include_thoughts: false no longer disables thinking (thinking_budget: 0 does)
_1v · 4 replies · 2026-10-09 · by Andrew McAdoo (CONTRIBUTOR)_
- **Ryan Holbrook** (STAFF, 2026-10-10, 2v): This was intended. My apologies. I'll post an update on Monday and update the readme. This change was meant to have `include_thoughts` manage what's carried in the chat template from call to call, more consistent with the Gemini API.
- **Navneet** (CONTRIBUTOR, 2026-10-11): Thank you for the Wheelhouse v29/v30 info @andrewmcadoo
- **laa1991** (CONTRIBUTOR, 2026-10-11): Same regression, but on the harness's own default backend it is a hard failure, not a slowdown. We hit this on 2026-10-10 and can add one data point. We serve the model through `transformers serve` — the backend `adk_submission.server.spawn_transformers_server` defaults to for `backend="transformers"` — and there the two fields you identified do not merely cost time: they make every request fail. What the request carries (observed at the server, adk_submission 0.2.13):     'chat_template_kwargs', 'thinking_token_budget' What the server answers:     HTTP 422     {"detail":"Unexpected fields in the request: {'chat_template_kwargs', 'thinking_token_budget'}"} That validation is unconditional and has no opt-out flag:     transformers/cli/serving/utils.py:1109       raise HTTPException(status_code=422, detail=f"Unexpected fields in the request: {unexpected}") Net effect: with the wheelhouse as shipped, `sample_submission` plus the default `TransformersServer` backend fails on the **first** model call. The layers of reporting all point away from the cause: - LiteLLM surfaces it as a `None` response - ADK raises `AttributeError: 'NoneType' object has no attribute 'get'` inside its own   response handler (`google/adk/models/lite_llm.py:1655`) - the harness records the task as `Sandbox execution error: ...` with   `total_llm_calls: 0` and `duration_seconds ≈ 5` Three misleading labels for one 422. If anyone else is debugging "sandbox execution error" with zero LLM calls, this is worth checking first. Your `thinking_budget: 0` workaround is correct, and it also removes both fields from the emitted body (we verified end to end: with it, neither `chat_template_kwargs` nor `thinking_token_budget` appears). Two things we could not determine from our side and would like to know: 1. Is `thinking_token_budget` being merged in from the runner default (4096) intended to    outrank an explicit `include_thoughts: false`? Your 0.2.12-vs-0.2.13 comparison    suggests a behavior change, and `adk_submission/resolvers/generation.py:407-417` reads    as if the budget branch was placed above the `include_thoughts` branch by accident. 2. The workaround depends on a user-supplied `0` beating a runner default. If that default    changes, does `include_thoughts: false` become meaningful again, or is `thinking_budget`    now the only supported switch? Scope, so the claim is not read as broader than it is: one deployment, one served model (a small stand-in rather than the 31B), one backend (`transformers serve`), one harness version (0.2.13). We have not tested vLLM, where your measurement shows the same fields costing time rather than failing.
  - **Ryan Holbrook** (STAFF, 2026-10-11): Thanks for the heads up. I haven't tested the change yet with `transformers serve`. It should work with vLLM, though. I'll investigate.


## [747906] Do we have to lose a day because of Kaggle problems?
_1v · 0 replies · 2026-10-09 · by MY (CONTRIBUTOR)_


## [747857] Gemma 4 follow-up: Kaggle runtime calibration, command timeouts, and empty-prompt ablations
_4v · 0 replies · 2026-10-09 · by Ayush Thakur (MASTER)_


## [747791] Can the harness compact and retry on context-window overflow?
_2v · 0 replies · 2026-10-09 · by Ruihuan (CONTRIBUTOR)_


## [747763] Titre : Request for evaluation logs and clarification of low submission score (0.05)
_-2v · 0 replies · 2026-10-09 · by junior bolamba (CONTRIBUTOR)_


## [747752] Submission Scoring Going on for 24+ hours
_3v · 0 replies · 2026-10-09 · by Aditya Vishwakarma (CONTRIBUTOR)_


## [747750] Time questionTime problem😅 
_1v · 0 replies · 2026-10-09 · by DeepPanda™ (CONTRIBUTOR)_


## [747740] Submission stuck in "Pending/Running" for 26+ hours, blocking new submissions (pending limit)
_7v · 9 replies · 2026-10-09 · by kkm121121 (CONTRIBUTOR)_
- **Han steph** (CONTRIBUTOR, 2026-10-10, 1v): Same, I've pending for 2 days :(
- **hsiaosuan** (EXPERT, 2026-10-10, 2v): Submission is effectively suspended for all of us until they resolve the GPU shortage issue : (
- **songhahaha66** (CONTRIBUTOR, 2026-10-10): Same here. I've been stuck for two days.
- **Junliang Ye** (EXPERT, 2026-10-10): Same, I've pending for 2 days
- **kkm121121** (CONTRIBUTOR, 2026-10-10): Same for me it is now running for more than 2 days
- **Sylvite** (CONTRIBUTOR, 2026-10-10): Yep, me too. I guess that's one way to enforce the "one submission per day" restriction -- make each submission take >1 day to run.
- **Whisper Last** (CONTRIBUTOR, 2026-10-10): Would it be possible to share a bit more status info? At least let us know whether we're currently queued or running. If we're queued, how many are ahead of us? If it's running, roughly how much longer will it take? A lot of people have been waiting for over 24 hours, so any update would really help.
- **MY** (CONTRIBUTOR, 2026-10-09): Same (◡︵◡)
- **Aditya Vishwakarma** (CONTRIBUTOR, 2026-10-09): I am facing the same problem


## [747732] Submission stuck for over a day
_undefinedv · 0 replies · 2026-10-09 · by theearthcheng (CONTRIBUTOR)_


## [747718] submission stuck since a day
_2v · 2 replies · 2026-10-09 · by yashraj2308 (CONTRIBUTOR)_
- **ManojKumar1237676576** (CONTRIBUTOR, 2026-10-09): Same here for more that 30Hrs
- **Sukhendu Sain** (CONTRIBUTOR, 2026-10-09): same. mine is running for 21 hours


## [747714] stuck submission
_1v · 1 replies · 2026-10-09 · by THEODOROS ISLAMIDIS (CONTRIBUTOR)_
- **Nir Aberman** (CONTRIBUTOR, 2026-10-09): Me too, 30h


## [747708] Submission stuck in "Running" for 30+ hours, blocking new submissions (pending limit)
_3v · 0 replies · 2026-10-09 · by Nir Aberman (CONTRIBUTOR)_


## [747704] Questions on sandbox/competition setup
_1v · 0 replies · 2026-10-09 · by Jake Leahy (CONTRIBUTOR)_


## [747696] Time, Budget, and Thinking: Gemma 4 Coding-Agent Experiments
_3v · 0 replies · 2026-10-09 · by yiyu0716 (EXPERT)_


## [747641]  Submission 56947406 stuck in PENDING for 20+ hours and previous submissions throw kaggle error.
_6v · 1 replies · 2026-10-09 · by Anon (CONTRIBUTOR)_
- **DeepPanda™** (CONTRIBUTOR, 2026-10-09): https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747519?_gl=1*1wculy1*_ga*MjEzNzUzODU3NC4xNzg5MTUxMTM0*_ga_T7QHS60L4Q*czE3OTE1MzIwMDMkbzQwJGcxJHQxNzkxNTM0NTQ1JGo0MyRsMCRoMA Is it included in the error?


## [747635] Submission PENDING for over 27 hours
_2v · 2 replies · 2026-10-09 · by Pham Hoa Anh Nam (CONTRIBUTOR)_
- **Chloe** (CONTRIBUTOR, 2026-10-09): I'm also experiencing the same problem  ![](https://www.googleapis.com/download/storage/v1/b/kaggle-forum-message-attachments/o/inbox%2F26719890%2F6bec88907c404ff466465f5811155fd9%2FScreenshot%202026-10-09%20200354.png?generation=1791529472617585&alt=media)
  - **Pham Hoa Anh Nam** (CONTRIBUTOR, 2026-10-09, 1v): Haha, I'm not alone anymore!


## [747369] HELP: Infra ERROR Kaggle
_2v · 6 replies · 2026-10-08 · by Ulises Rayon (CONTRIBUTOR)_
- **Abdelghani Charouiti** (CONTRIBUTOR, 2026-10-08): Hi it seems that this is a problem that everyone has. I could see for my part that projects note error received a note 48 hours after . The best of things and not to touch the notebook and wait for the note in green.
  - **Ulises Rayon** (CONTRIBUTOR, 2026-10-08): I really though that was me, but I could deploy in Colab without trouble. Thanks!
    - **Ulises Rayon** (CONTRIBUTOR, 2026-10-08): Let's hope is fixed soon.
- **CTO** (CONTRIBUTOR, 2026-10-08): Many of us experiencing the same, https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/746480 - no word from organizers yet.
  - **Ulises Rayon** (CONTRIBUTOR, 2026-10-08): Where you able to submit before the errors? Is it something new?
    - **CTO** (CONTRIBUTOR, 2026-10-08, 1v): Yes, I think its an issue on kaggles side. I had many scored submissions before.


## [747248]  fastapi tasks can't pass even with the gold patch
_10v · 9 replies · 2026-10-08 · by Nur (CONTRIBUTOR)_
- **Ryan Holbrook** (STAFF, 2026-10-09, 2v): Hi @mkrimenurgm, I'm working on fixing up the set of training tasks. None of the repos in the training tasks are present in the test set, however. I can verify that every task in the test set is solvable and validates at 100% with a "gold patch" submission.
  - **Nur** (CONTRIBUTOR, 2026-10-09): Thank you so much!
- **Haoyu Wang** (CONTRIBUTOR, 2026-10-08, 1v): Thank you for sharing this. I also have the same issue. @ryanholbrook, could you help with the questions? Many thanks...
- **Ahmad Hassan** (CONTRIBUTOR, 2026-10-08, 1v): I think this notebook can help you:  https://www.kaggle.com/code/busyaprime/119-of-129-sound-the-gemma-4-grader-rebuilt
  - **Nur** (CONTRIBUTOR, 2026-10-08): thank you! i also created a similar env but its still a problem if they use unknown environment for scoring. It's important to create a local gym before getting into the juicy stuff.
- **aefinityaiinc** (CONTRIBUTOR, 2026-10-11): Independent confirmation, in case it helps with the training-task fix. With the public kit (swegemma 0.2.11, Docker sandbox, gold patch 3 runs per task, no flaky results) we also got 43 tasks resolving with the gold patch. typing_inspection was the cause on 61 of the 67 fastapi tasks, as you and Oleksii Zhukov described (thread 744370). Two of the 129 we could not evaluate because of a bad download on our side. One thing we have not seen mentioned yet: on 4 tasks an EMPTY patch also resolves (requests_7309, requests_7315, requests_7427, rich_3468). So for local CV, a "resolved" result on those tasks does not tell a fix apart from no change. Thanks @ryanholbrook for confirming the test set validates at 100%.
  - **aefinityaiinc** (CONTRIBUTOR, 2026-10-11): Clarification to my comment above, after a closer look. The three requests tasks (7309, 7315, 7427) pass with an empty patch only because of the second effect Nur describes: the bundled requests wheel shadows the patched repo, so the tests run against the released package. When we removed that wheel, all three needed the fix and no longer passed empty. So that part is a harness effect, not a task problem. rich_3468 still passes with an empty patch in our setup.
- **Nur** (CONTRIBUTOR, 2026-10-08): We need the exact wheel where all of the tests pass with a gold patch, or else we will moving kinda blind.  Thank you regardless @ryanholbrook I love this competition!


## [747186] Request: let submissions set the compaction summary prompt (ADK already supports it)
_2v · 0 replies · 2026-10-08 · by Whisper Last (CONTRIBUTOR)_


## [747168] Stronger models barely beat Gemma 4 31B in this harness — teacher comparison on 124 public tasks
_14v · 3 replies · 2026-10-08 · by Ruijie Zhu (CONTRIBUTOR)_
- **Varun Gandhi** (CONTRIBUTOR, 2026-10-09, 1v): How did you go about fixing local test environments for the 124?
- **Ayush Thakur** (MASTER, 2026-10-08, 1v): Thanks for sharing this. I had some results which I was thinking to compile and write up a discussion post but this is solid.  All I wanna add is that this is true. The model capability is restrained by the harness and compute capacity. I ran a similar setup with gpt4.1, gpt5, etc. They all kinda came around the same ballpark.
- **Whisper Last** (CONTRIBUTOR, 2026-10-08, 1v): Blur queries, less than 32k context and limited time make the competition difficult than actually in use, maybe that's why teachers seem like this


## [747118] local agent
_undefinedv · 0 replies · 2026-10-08 · by THEODOROS ISLAMIDIS (CONTRIBUTOR)_


## [747101] Kaggle Error — submission ID 56913370
_undefinedv · 5 replies · 2026-10-08 · by songhahaha66 (CONTRIBUTOR)_
- **Matterhorn3838** (EXPERT, 2026-10-09): This is because the CPU/GPU run time has gone over the limit of 9 hours, therefore there is a Kaggle Error
- **Vodolay** (CONTRIBUTOR, 2026-10-08): Same here, @ryanholbrook. My last three submissions all ended with “A system error” after roughly 15 hours: 56889914 (Oct 6), 56895480 (Oct 7) and 56925429 (Oct 8). I don’t think I hit the 12-hour limit: my notebook runs take about 2 minutes per task on 4×L4, and the latest submission caps every task at 3 minutes, so 120 tasks should finish in about 6 hours plus setup. Like others in this thread and in “submission is running for 15h”, I can’t tell from the error whether the problem is on my side or the platform’s, which makes it hard to know whether to keep submitting. Any update on the cause, or guidance on how to proceed, would be much appreciated. Thanks!
- **Nonjabulo Ntombelo** (CONTRIBUTOR, 2026-10-08): Same here.
- **WarRusher** (CONTRIBUTOR, 2026-10-08): Same here, @ryanholbrook. Two submissions of the same archive failed with "A system error. Please try resubmitting to resolve the error and contact Kaggle Support if it persists.": 56891430, submitted 2026-10-06 21:49 UTC 56915152, submitted 2026-10-07 15:42 UTC (a byte-identical resubmit, same sha256) Our previous archive (56845285, 5 Oct) scored normally. The new one changes only prompt text and drops two tools (read_file and edit_file) from agent.yaml. eval_config.yaml and sampling.yaml are byte-identical. The archive validates and compiles with the released wheelhouse. It also ran all 57 trusted tasks end to end in a Kaggle notebook (L4x4, same model and wheels) without a single harness error. Could you check whether these failed on the platform side or on something in our archive? If it's our archive, any hint at which stage failed (compile, inference or scoring) would let us fix it rather than spend submissions bisecting. And if it was platform-side, could the submissions be re-run? Thanks!
- **Abiram Bharathi S.A** (CONTRIBUTOR, 2026-10-08): in my submission also yesterday cause  kaggle error


## [747066] Failed submissions
_undefinedv · 1 replies · 2026-10-08 · by THEODOROS ISLAMIDIS (CONTRIBUTOR)_
- **Saltice** (CONTRIBUTOR, 2026-10-08): Kaggle actually validates against 120 tasks(60 Public tasks and 60 private tasks) . I use 3.5-4.5minutes for max_minutes, so it would take around 9-10hours max.


## [746944] How are URL-pointer-only tasks (e.g. rich_3471) meant to be solved in the air-gapped sandbox?
_5v · 1 replies · 2026-10-07 · by XiweiZhou (CONTRIBUTOR)_
- **Whisper Last** (CONTRIBUTOR, 2026-10-08, 2v): @ryanholbrook could you take a look at this one? We see the same in the public set: about 20 of the 129 statements (almost all rich) are a short title plus a GitHub link, hints_text is empty for every task, and the sandbox has no network, so the issue body is never available to the agent. Is that intended, and is the hidden set built the same way? If the issue/PR body was dropped by accident, adding it (or filling hints_text) would make these tasks solvable.


## [746658] ERROR OR STILL SCORING ?
_3v · 4 replies · 2026-10-07 · by VELVRIN (CONTRIBUTOR)_
- **yashraj2308** (CONTRIBUTOR, 2026-10-07): still scrolling 15 hrs
- **Jaghadish Rajagopalan** (CONTRIBUTOR, 2026-10-07): i submitted one today and its running for more than 14 hours!
- **Amanie El-Hajj** (CONTRIBUTOR, 2026-10-07): I had the same issue, and other competitions too, there seem to be a general Kaggle bug, and with being only able to submit once, it's very penalizing.  In other competitions, I am ok wasting 1/5 submission, but here it means no submit for 24h
  - **Nir Aberman** (CONTRIBUTOR, 2026-10-07): same here


## [746541] Max 1 Submission/day is too low
_10v · 10 replies · 2026-10-07 · by Sukhendu Sain (CONTRIBUTOR)_
- **Whisper Last** (CONTRIBUTOR, 2026-10-08, 1v): I'm a little confused about why exceptions, especially those caused by the Kaggle platform, also count toward the daily submission limit.
  - **Sukhendu Sain** (CONTRIBUTOR, 2026-10-08): yes true... but ig they are also restrained/forced to do this due to compute problem
- **Ayush Thakur** (MASTER, 2026-10-07, 3v): I think 5 mins or 5 mins and 30 seconds are safe margins: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/746250#3534191 Also yes 1 submission/day especially when it errors out is frustrating.
  - **Sukhendu Sain** (CONTRIBUTOR, 2026-10-07, 1v): yes it seems.... not even 6 mins per task is possible as safe... And all these timeouts prevented me to know how well my agent would perform in a specific time...
    - **Ayush Thakur** (MASTER, 2026-10-08, 1v): You are right. My last submission used 5.5 mins and it errored -- even though it was system error but the eval was still running for 15 hours.
    - **Sukhendu Sain** (CONTRIBUTOR, 2026-10-08): weird.... my submission ran for 19 hours.... but then I woke up in morning to see it accepted
- **Raizel Kaewhawong** (CONTRIBUTOR, 2026-10-07, 1v): ![](https://www.googleapis.com/download/storage/v1/b/kaggle-forum-message-attachments/o/inbox%2F37170011%2Ff47a71b3f54308ddaa5c57c3f437ddf1%2F2026-10-08-032611_hyprshot.png?generation=1791404787596642&alt=media) Hello, I'm new to this competition from my screenshot i have to wait for my queue right? If my notebook is running it will show something like 7mins/task or something? I'm to excited to see the result haha. and do you guys try eval local or not? I only have 16GB vram hit OOM try to offloading but not working yet plus I see many people say that the eval is like 12 hours long so it is not worth it i think.
  - **Sukhendu Sain** (CONTRIBUTOR, 2026-10-08, 1v): Hey! I don't know if there is a queue system for submissions, but there is not any separate indicator for running mode as you said.... Yes, we do they evals, but not locally.... it's always mostly through cloud, the easiest being through kaggle notebooks - gives free 4xL4 GPUs
    - **Raizel Kaewhawong** (CONTRIBUTOR, 2026-10-08): ![](https://www.googleapis.com/download/storage/v1/b/kaggle-forum-message-attachments/o/inbox%2F37170011%2F5d7c6a6da663e8263c4f5725953e913b%2F2026-10-08-211154_hyprshot.png?generation=1791468746531675&alt=media) Actually there is! :) I use swegemma but the speed is slow, yes i should use it on cloud. I'm new to kaggle notebook might have to give it a try now!
    - **Sukhendu Sain** (CONTRIBUTOR, 2026-10-08): I see... Ok then!


## [746523] How are you guys dealing with infinite agentic loops?
_undefinedv · 3 replies · 2026-10-07 · by Pranjal (CONTRIBUTOR)_
- **Chhitiz Tripathi** (CONTRIBUTOR, 2026-10-07, 1v): I tried putting hard caps on iterations , also if caching is working fine it shouldn't do the  same tool again.
- **TwangyGarlic449** (CONTRIBUTOR, 2026-10-07, 1v): I'd imagine you could increase the temperature to fix that.
- **Sukhendu Sain** (CONTRIBUTOR, 2026-10-07): - Outsource some of the commands run to watched sub-agents - Create a skill, or a watchdog script which flags such things


## [746503] lora adapter oom in vllm warmup with scorer settings?
_1v · 0 replies · 2026-10-07 · by Manojhmshetty (CONTRIBUTOR)_


## [746502] How far did you get with prompts and config alone, before fine-tuning?
_undefinedv · 1 replies · 2026-10-07 · by Syed Taha (CONTRIBUTOR)_
- **shanecandoit** (CONTRIBUTOR, 2026-10-07): I found some good details here: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/746250 I found also that you have to tell it how to use some tools. Saying "dont X" will often make X more likely to happen, quotes and newlines for example.


## [746480] submission is running for 15h. is this due to evaluation ?
_21v · 37 replies · 2026-10-07 · by RISHAV KUMAR (CONTRIBUTOR)_
- **CypherNova1337** (CONTRIBUTOR, 2026-10-08, 1v): Same issue here, three in a row, each ending with "A system error. Please try resubmitting…" after running well past 12 hours: 56862128 (Oct 5, 21:27 UTC) 56892091 (Oct 6, 22:27 UTC) 56919417 (Oct 7, 18:53 UTC, a resubmit of 56892091) They are config-only bundles (no adapters or skills) with 4.0–4.5-minute task caps. Our earlier submissions with the same structure scored normally. @ryanholbrook, could you check these and rerun them or restore the slots? This is really messing up the competition deadline. Thanks!
- **Pranjal** (CONTRIBUTOR, 2026-10-08, 2v): Someone please look into this. I'm not even sure what I'm doing wrong. My submission failed the last two times (different configs). Can the error message at least be a bit more descriptive?
- **RISHAV KUMAR** (CONTRIBUTOR, 2026-10-07, 3v): it finished and now its saying kaggle error.  ![](https://www.googleapis.com/download/storage/v1/b/kaggle-forum-message-attachments/o/inbox%2F12607271%2F264adbc40a1b54b0d3822932300e6de6%2FScreenshot%202026-10-07%20at%202.19.51PM.png?generation=1791363007003992&alt=media)
- **youchy** (CONTRIBUTOR, 2026-10-07, 4v): same, and it shows 'kaggle error'
- **vovshvl** (CONTRIBUTOR, 2026-10-07, 1v): Same here
  - **vovshvl** (CONTRIBUTOR, 2026-10-07): update i see that my submissio is still scoring
    - **VELVRIN** (CONTRIBUTOR, 2026-10-07): did error appeared ?
    - **vovshvl** (CONTRIBUTOR, 2026-10-07): it was already there when i go to my submissions
- **Pranjal** (CONTRIBUTOR, 2026-10-07, 2v): It happened with me too, the kegel error stuff.
- **prince22466** (CONTRIBUTOR, 2026-10-07, 2v): me too. 15h, then kaggle error.
- **Łukasz Wodniakowski** (EXPERT, 2026-10-07, 2v): it's the same for me 15h then 'Kaggle error'
- **Hisham6** (CONTRIBUTOR, 2026-10-09): I am facing the same issue (mine is running for 22 hrs )
- **Dustin** (STAFF, 2026-10-08): Please see: https://kaggle.com/competitions/gemma-4-developer-agent/discussion/747519
- **Ulises Rayon** (CONTRIBUTOR, 2026-10-08): Just pushing a bit more here https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747369#3535426 Do you think I should delete my topic?
- **Ardahan Doğru** (CONTRIBUTOR, 2026-10-08): Same here, twice: 56890546 (Oct 6, 20:43 UTC) and 56918840 (Oct 7, 18:26 UTC). Both ended with "A system error" after about 15 hours. Its the same config submitted twice.
- **Yehuda Rubin** (CONTRIBUTOR, 2026-10-08): This is the second day in a row that this has happened to me, though I did get a grade yesterday.
- **tammamalasha** (CONTRIBUTOR, 2026-10-08): @ryanholbrook I get an error twice and lost my right to submit again, what I should do
- **ManojKumar1237676576** (CONTRIBUTOR, 2026-10-08): +1 Same here with 7th Oct submission
- **Ahmad Hassan** (CONTRIBUTOR, 2026-10-08): Same here I got kaggle error twice and submission ran about 16 hours. I think as too many people have the submission running for more than 12 hours, there might be an issue on Kaggle's side.
- **Yerzhan Mamatov** (CONTRIBUTOR, 2026-10-08): Same for us, twice in a row. 56891825 (Oct 6, 22:08 UTC) and 56918880 (Oct 7, 18:28 UTC) both ended with "A system error" after about 16-20 hours. Our Oct 5 submission 56844046 scored fine (0.08). Both new archives compile with the released wheelhouse and run end to end in our L4x4 notebook with the official Evaluator. Our worst-case estimate for the scorer is under 11 hours. @ryanholbrook is this on the platform side? Will these submissions be re-run?
- **Ayush Thakur** (MASTER, 2026-10-08): Kaggle Error lost 15 hours. :)
- **Eddy87** (CONTRIBUTOR, 2026-10-08): Same issue , Already happen two times-- after 15 h it shows kaggle error
- **Dmitry Sokolevski** (EXPERT, 2026-10-08): same issue, happen two times in a row. @ryanholbrook
- **Nonjabulo Ntombelo** (CONTRIBUTOR, 2026-10-08): I also have the same issue.
- **Yann** (EXPERT, 2026-10-08): same issue. there are no error logs ?
- **Yehuda Rubin** (CONTRIBUTOR, 2026-10-07): I've had this for 21 hours now, can I get some help, please?
- **Sumanth Mallya** (CONTRIBUTOR, 2026-10-07): Same , I’m stuck at 15 hours but no error yet. Will these be automatically retried? I’m guessing it’s an error server side and not with the harness. @ryanholbrook would you be able to help debug please ?
- **Gholamali Aminian** (CONTRIBUTOR, 2026-10-07): same here.
- **CTO** (CONTRIBUTOR, 2026-10-07): My yesterday submission ended this way as well
- **Orion Chen** (CONTRIBUTOR, 2026-10-07): same here, it's over 17hr...
- **Bugra Cinar** (CONTRIBUTOR, 2026-10-07): I had the same: my Oct 6 submission ran for many hours and then ended with "Kaggle error".
- **omallo** (EXPERT, 2026-10-07): Same for me 😔
- **RISHAV KUMAR** (CONTRIBUTOR, 2026-10-07): what time limits u guys were using ?


## [746469] What timeout per task does not give the notebook timeout issue? 8 min, 6min or 5 min
_undefinedv · 1 replies · 2026-10-07 · by RISHAV KUMAR (CONTRIBUTOR)_
- **Sukhendu Sain** (CONTRIBUTOR, 2026-10-07): Around 5 mins 30 secs is the average distributed time per task (~120)


## [746336] Possible server hang in vLLM 0.19.1’s Gemma 4 tool parser
_1v · 0 replies · 2026-10-06 · by Simranjeet Singh (CONTRIBUTOR)_


## [746252] Solutions to the tasks
_undefinedv · 2 replies · 2026-10-06 · by THEODOROS ISLAMIDIS (CONTRIBUTOR)_
- **Mintu Kumar** (CONTRIBUTOR, 2026-10-06): The reference-patch pointer is helpful. Is there also a documented command for running a task's tests against an agent-generated patch locally? For debugging, I'd like to compare the test outcomes as well as the code diff, especially when the agent takes a different approach from the reference.
- **TwangyGarlic449** (CONTRIBUTOR, 2026-10-06): tasks.jsonl includes a reference patch


## [746251] Can we send released task data to DeepSeek's API for training? (Rule 2.4(b))
_undefinedv · 0 replies · 2026-10-06 · by Michi Yamamoto (CONTRIBUTOR)_


## [746250] Gemma 4 agent experiments: sampling, thinking, time limits, and tool ablations
_26v · 10 replies · 2026-10-06 · by Ayush Thakur (MASTER)_
- **Hitarth Jain** (EXPERT, 2026-10-10): Your graph-retrieval result matches something I measured from the other direction. Without running the model, I checked how often plain lexical search over the issue text finds a file the reference patch edits, on all 129 public tasks: the first identifier-grep hit is right 30% of the time, grep + BM25 fused gets 61% in the top 5 and 74% in the top 10. 35 of 128 issues contain no code identifier at all (merged-PR titles plus a link). So localization is a real bottleneck, and since the semantic search returned nothing in your runs, a "list candidates before reading" step might be worth an ablation. I haven't scored that yet. Numbers and code: https://www.kaggle.com/code/hitarthjain0/gemma-4-agent-can-grep-find-the-bug
- **Ayush Thakur** (MASTER, 2026-10-10): Followup: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747857  Covers:  - calibration data between my infra setup and Kaggle 4xL4 -- 5.5 mins of max time is safe and good. This gives you a trajectory of 40-50 llm and tool calls spanning 300-350k tokens (input+thinking+output) for successful passes. - impact of system prompt and no system prompt - impact of command timeouts -- nothing
- **shanecandoit** (CONTRIBUTOR, 2026-10-07): Your notes on the thinking budget was very useful. I thought it would blow the time budget. Trying it next.
- **Mintu Kumar** (CONTRIBUTOR, 2026-10-06): The E30 repeat going from 55 to 48 resolved tasks caught my attention. Do you have the task-level overlap between those runs? It would be useful to see whether the analyzer consistently fixes a particular kind of failure, even if the total only moves by one task. Thanks for sharing the ablations and calling out the single-run limits.
  - **Ayush Thakur** (MASTER, 2026-10-08): yes there's noise for sure. I do have task level overlap results. I will share as a separate post. Just cleaning up.
- **Oleksii Zhukov** (MASTER, 2026-10-06): Thanks a lot for running and sharing this! This saves a lot of time and compute for us. I was running similar experiments but with limited compute and on fewer tasks, so it's amazing to see it scaled up. You said you have access to compute for some more time. Could you run the time-cap sweep at Kaggle's speed, on 4xL4 with a single replica at tensor parallel 4? I assume for these runs you used your faster GPUs, and even there accuracy kept climbing from 6 to 10 to 15 minutes. Kaggle allows about 5.5 minutes per task on submission (without tool cap) including setup, so even 6 min cap is out of reach there, on slower hardware.  It would help to know roughly how your seconds per model call compare with Kaggle's (I measured about 3.8s per call on 4x L4 with thinking off)
  - **Ayush Thakur** (MASTER, 2026-10-06, 1v): Yes, I used the Blackwell RTX 6000 pro GPUs. Yes the reported time doesn't map to 4xL4 and for this reason, I am currently running a calibration test. I have been trying to use Kaggle's infra but stuck in queue for the last 2 days.  I just rented 4xL4 on modal for few hours to get the calibration numbers in. I can then do an approximate calculation.  Thanks for sharing that 5.5 minutes per task per submission is allowed -- I wasn't aware about it. Yes the caps I used doesn't translate to Kaggle runtime. I will come back with the results you have asked.
    - **Oleksii Zhukov** (MASTER, 2026-10-06): Thanks, looking forward to the calibration numbers. Just to be clear about the 5.5 minutes: it is not a rule, it is 12 hours divided by about 120 tasks, minus setup. It assumes every task runs into the time cap, which is the safe worst case. In our scored runs, a 4.5-minute cap took about 10 hours, so each task adds roughly 0.5 minutes of setup and verification on top of the cap. A bigger cap, say 6-7 minutes, can still fit if enough tasks end early, either because the agent submits or because it hits a tool-call cap before the time cap. But that is much harder to control: it depends on how the agent behaves on the hidden tasks, which we can't observe, and going over 12 hours errors the whole submission.
    - **Ayush Thakur** (MASTER, 2026-10-07, 2v): Thanks — the calibration is complete now. I ran a stratified 12-task panel twice on Modal 4×L4 and once directly on Kaggle 4×L4 (TP=4, sequential agent). Kaggle processed 5.55M reported model tokens in 5,002s of LLM time: **900.8s per million tokens**, or **1,110 total tokens/s**. The average was **8.68s per model call with thinking enabled**; seconds/call is very context-length dependent, so it is not directly comparable to the 3.8s thinking-off number. The loaded CoreWeave B40 baseline measured 1,170.6s/M tokens (854 tok/s), giving an empirical Kaggle/B40 time factor of **0.770×**. Important caveat: the B40 servers were handling multiple concurrent agents, while Kaggle was sequential. This is therefore an end-to-end serving factor for my actual setups, not a pure hardware comparison. Applied to the full E22 workload, the central projection is **11.03h for 120 tasks** (11.23h if I conservatively include the observed 12.6m fixed notebook/vLLM setup). Variance remains large, so I agree that 6–7 minutes on Kaggle is unsafe as a worst-case cap. Operationally I will use: - **Kaggle 4×L4: 5.5 min/task** — 120 × 5.5 = 11h, leaving about 1h for Phase-1 setup and overhead. - **Current concurrently loaded B40 setup: 7.0 min/task** — workload-calibrated from the measured 0.770× factor, not a universal B40 conversion. Thus my result on my setup with 6 minutes max time per task reaching pass rate of 28.68% is close to what I would consider a baseline for myself.
- **RISHAV KUMAR** (CONTRIBUTOR, 2026-10-07, 2v): thanks for sharing this.


## [746235] Can I Omit Unused Tools from `agent.yaml`?
_undefinedv · 1 replies · 2026-10-06 · by RISHAV KUMAR (CONTRIBUTOR)_
- **Ayush Thakur** (MASTER, 2026-10-06): yes you can omit those.


## [746220] notebook exception
_-1v · 0 replies · 2026-10-06 · by yashraj2308 (CONTRIBUTOR)_


## [746219] Max sampling/eval configs folks have been able to use
_undefinedv · 1 replies · 2026-10-06 · by Ayush Thakur (MASTER)_
- **RISHAV KUMAR** (CONTRIBUTOR, 2026-10-06): max_time_minutes: 60  60 minutes per task is too much try 5-10 others are fine


## [746212] Clarification on wheelhouse v28 dependency conflicts
_undefinedv · 0 replies · 2026-10-06 · by Itan Ruiz (CONTRIBUTOR)_


## [746169] Waiting 12 hours just for notebook timeout -> maybe they should show a bit more logs? Also 60 or 120 Tasks?
_2v · 6 replies · 2026-10-06 · by Sukhendu Sain (CONTRIBUTOR)_
- **RISHAV KUMAR** (CONTRIBUTOR, 2026-10-06, 1v): same issue is this an issue from the oraganizers ?
  - **Sukhendu Sain** (CONTRIBUTOR, 2026-10-06): no, this is our own agent taking more than the set limit of 120 hours for the 120 tasks
- **ayoub diri** (CONTRIBUTOR, 2026-10-06, 1v): 120 tasks
  - **Sukhendu Sain** (CONTRIBUTOR, 2026-10-06): that's weird.... i all this time thought, it ran on only 50% (60 of them).... that's why I was giving 12mins/task to my agent...
- **kingofeverything** (CONTRIBUTOR, 2026-10-06, 1v): i think maybe around 120 tasks
  - **Sukhendu Sain** (CONTRIBUTOR, 2026-10-06): yes, i think its 120 tasks, which seems weird... i thought it did on only 60 tasks (50%)


## [746046] Allowed training data for LoRA adapters: trajectories from other open models?
_undefinedv · 1 replies · 2026-10-05 · by Arush Kumar Vishwakarma (CONTRIBUTOR)_
- **Elan Markowitz** (CONTRIBUTOR, 2026-10-05, 2v): Both cases are permitted.


## [746008] 60 tasks or 120 tasks
_2v · 11 replies · 2026-10-05 · by Ayush Thakur (MASTER)_
- **Oleksii Zhukov** (MASTER, 2026-10-05): The 12 hours cover all ~120 tasks, public and private together.
  - **Ayush Thakur** (MASTER, 2026-10-05): but the shown score on LB is just public, right? so if the agent say resolves 10/60 tasks in public set and say 20/60 in private, we will get a score of 1/6 i.e, 0.16.  Why then waste compute on the private set? assuming I am understanding it right. :)
    - **Yurnero** (GRANDMASTER, 2026-10-05): > Why then waste compute on the private set? ![](https://www.googleapis.com/download/storage/v1/b/kaggle-forum-message-attachments/o/inbox%2F13977249%2Fc1a269383fd41393174d9c7174dff6b2%2F1111.jpg?generation=1791229651384368&alt=media)
    - **Ayush Thakur** (MASTER, 2026-10-05): Yes I know but why run the 50% for every submission when the compute is limited.  Won’t it be better if the 50% is evaluated at the end with the best submitted agents? Maybe do an average of 3 to factor in the deterministic behaviour of the systems.
    - **Yurnero** (GRANDMASTER, 2026-10-05, 1v): Oh yea it’s a good question.  Simple answer: thats just how Kaggle competitions with fixed data are being hosted. You cant guarantee that your selected submission wont time out / errored out on a new data. Also when you run it both on a private/public data, then the results can be revealed instantly. Try to come up with more reasons on why this design could be a good option
    - **Oleksii Zhukov** (MASTER, 2026-10-05): That is the standard Kaggle setup for hidden test sets. Each submission is scored once on the whole set in one environment, the private half's score stays hidden until the deadline, and the final ranking uses the private scores of the submissions you select.  Scoring both halves at submission time means the result is exactly what your agent did then, with no rerun in a changed environment, and the hosts don't have to rerun every team's agent at the end of competition because everything has been run already
    - **Ayush Thakur** (MASTER, 2026-10-06, 1v): I agree to all the points above -- I think my argument is more of a feature request. Kaggle has been running eval on the entirety of the split since forever but back in the day it was just quicker and less compute dependent. They should consider optionality/control over how to run evals today.  Maybe run only public LB's eval in the first half of the competition and then run on the entirety as and when they have more compute to throw at it. I remember when orbit wars was running, PTCG was facing issue running the LB but once orbit wars was done, the compute to diverted to PTCG and all was good. Wishful thinking I guess.
    - **Ryan Holbrook** (STAFF, 2026-10-07, 3v): We considered this here and have done so in the past (e.g., AIMO 3). We opted for the full evaluation during submission time here because of the complexity of the tasks and the increased risk of submission errors. What we don't want to happen is a lot of submissions that succeed on the public split, but error on the private split. Running  submissions on all of the tasks each time means that if your submission succeeds at all (you get a public LB score), you know that it succeeded on the private split too.
- **Hassan Abedi** (MASTER, 2026-10-05): There are 129 tasks in the snapshots directory. ![](https://www.googleapis.com/download/storage/v1/b/kaggle-forum-message-attachments/o/inbox%2F217864%2F69ef358bd6969a33e2fbd4b72b90dd84%2FSkjermbilde%20fra%202026-10-05%2021-04-32.png?generation=1791227136159893&alt=media)
  - **Ayush Thakur** (MASTER, 2026-10-05, 1v): I was talking about the test set and not the training set. :)
    - **Hassan Abedi** (MASTER, 2026-10-05): Your right. Sorry, I misunderstood.


## [745980]     Can the agent sandbox run the repository's own tests?
_-3v · 0 replies · 2026-10-05 · by mugurb (CONTRIBUTOR)_


## [745977] Context overflow can discard an already-correct patch
_-4v · 0 replies · 2026-10-05 · by mugurb (CONTRIBUTOR)_


## [745975]  Is anything kept between tasks in the scorer's sandbox, and may a submission rely on it?
_-1v · 1 replies · 2026-10-05 · by mugurb (CONTRIBUTOR)_
- **Jake Leahy** (CONTRIBUTOR, 2026-10-09): Have the same question


## [745961] Clarification request: external LLMs as training-data teachers
_undefinedv · 1 replies · 2026-10-05 · by Michael O'Flaherty (CONTRIBUTOR)_
- **TwangyGarlic449** (CONTRIBUTOR, 2026-10-05): https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/742807#3530102 This should answer it


## [745942] Submissions stuck in queue for a long time
_3v · 1 replies · 2026-10-05 · by Choko (CONTRIBUTOR)_
- **Arun payyamplate Idiculla** (CONTRIBUTOR, 2026-10-08): any resolution to this ?


## [745904] LoRA Adapters
_-1v · 4 replies · 2026-10-05 · by THEODOROS ISLAMIDIS (CONTRIBUTOR)_
- **Ayush Thakur** (MASTER, 2026-10-05): a sub part of this competition is to post train the base gemma model using PEFT (lora) -- so yes it is allowed.
  - **THEODOROS ISLAMIDIS** (CONTRIBUTOR, 2026-10-05): for data can i use the golden patches that everyone is talking about?
    - **Ayush Thakur** (MASTER, 2026-10-05): can you please point me to a link or something to take a look so I can comment on it?
    - **THEODOROS ISLAMIDIS** (CONTRIBUTOR, 2026-10-06): i cannot find it, do they provide the dataset for finetuning or that is something we have to find?


## [745882] Local evaluation failure report: Gemma 4 baseline
_2v · 2 replies · 2026-10-05 · by babycare (CONTRIBUTOR)_
- **DeepPanda™** (CONTRIBUTOR, 2026-10-09): 😅 30 I did DKK, I think I noticed the shortcomings in the 13 hour cycle.
- **Varun Gandhi** (CONTRIBUTOR, 2026-10-09): What did you end up doing about this?


## [745855] The first task in the list (fastapi_15661) seems unsolvable from the prompt alone: hidden tests import names that appear nowhere in the task
_8v · 2 replies · 2026-10-04 · by ayoub diri (CONTRIBUTOR)_
- **Wilmer E. Henao** (GRANDMASTER, 2026-10-05, 3v): You're reading it right: exit code 2 is pytest stopping at collection on the missing module. It is not only this task. I checked all 129 public tasks for the same pattern: the tests import a module or name that (a) exists nowhere in the repo at the base commit, (b) is introduced by the reference patch, and (c) is never mentioned in the problem statement. 6 of 129 tasks match: - fastapi_15661: module scripts.prepare_release and six names in it - fastapi_15030: module fastapi.sse (EventSourceResponse, ServerSentEvent) - rich_3930: module rich._unicode_data, plus private names such as _parse_version - fastapi_14609: PydanticV1NotSupportedError - fastapi_15785: RouteContext - fastapi_15745: three private names (e.g. _IncludedRouter) If I also count identifiers the tests use without importing them (new methods, constants), it is 16 of 129. That count is looser. In my runs Gemma solved none of the hidden import tasks I can verify locally (0 of 4), against 41 of the other 109. So for local validation I now leave these out: they only add zeros. In a scored run the practical answer is to not spend the time budget on them. Some names are guessable from convention (fastapi.sse), others are not (a private helper name). The check is static, so treat the list as a lower bound.
- **Emilio Dávola** (CONTRIBUTOR, 2026-10-05): Agreeing, with two concrete cases. Initial exploration, not exhaustive. - fastapi_15661: the hidden test requires exact names/signatures that appear nowhere in the problem statement, hints, snapshot git history, or existing scripts. The agent finds the right file but with a different API. Not winnable without seeing the test. - fastapi_14301: fails before the agent can matter. Phase 2 collection raises `TypeError: Router.__init__() got an unexpected keyword argument 'on_startup'` at fastapi/routing.py — a base-snapshot vs installed-starlette incompatibility, not an agent failure. Several public tasks are also known-broken offline (missing test deps; VERIFY_X509_STRICT on py3.13 breaking https tests). Suggest filtering a "winnable" subset before comparing any change, otherwise the measured rate is dominated by noise. Caveat: initial exploration, not an exhaustive audit of all 129 tasks.


## [745805] Aggregated questions from what has generally been asked on the forum : HOSTS ANSWER PLEASE
_1v · 2 replies · 2026-10-04 · by htn (CONTRIBUTOR)_
- **Ryan Holbrook** (STAFF, 2026-10-07, 3v): 1. I'm reconsidering this request. The trouble is that we run both the public and the private tasks in the same 12 hour evaluation, and it's not clear to me yet how to assign 0 to unanswered tasks in a way that's fair and consistent. 2. I will likely make this configurable in a future update. 3. I will double check this and fix if necessary. Patch verification generally shouldn't timeout. 4. I didn't observe any significant command overhead compared to a plain container. 5. Both public and private tasks are evaluated during the same 12 hour run. 6. Yes. 7. Probably not. Information like this makes it too easy to extract information about the test set through probing. 8. I'm working on support for other models. We will retain the restriction to one model type per submission however (no main 31b agent and 12b subagent, for instance). Memory management on the L4x4s is too complex trying to support multiple models per run. 9. The test-file reset fix will be live soon. 10. A fix for bad tool calls will also be live soon.
- **mugurb** (CONTRIBUTOR, 2026-10-05): //-- answers to 1 (is the 12-hour overrun now scored as 0 for unfinished tasks?), 2 (which compaction settings does the scorer use?) and 3 (does our `timeout_seconds` apply to the hidden verification run?) decide how every team sets its limits. --// Two more status questions, if you can confirm them in the same reply: - Is the fix for the test-file reset (#744825, edits to existing test files making `test_patch` fail to apply) live on the scorer? - Is the fix for an undeclared or misnamed tool call ending the task (#745028) live on the scorer? Thanks for the work on this, Mugur B.


## [745796] Expected domain shift between the provided repositories and hidden evaluation
_6v · 0 replies · 2026-10-04 · by msd0110 (MASTER)_


## [745774] The baseline agent repeats the same command up to 69 times (local eval, 10 tasks)
_3v · 4 replies · 2026-10-04 · by Hitarth Jain (EXPERT)_
- **Emilio Dávola** (CONTRIBUTOR, 2026-10-05): Adding a data point. Initial exploration, not exhaustive. Two local runs, same backend, temperature 0.2:   run_01:  9 tasks -> 317 tool calls total,  89 min wall   run_02: 13 tasks -> 711 tool calls total, 198 min wall Three tasks hit the 100-call ceiling (fastapi_14262, fastapi_14266, rich_3063) and one reached 95 (rich_3064). Two failure shapes:   - repeated identical commands (same `python3 -c` / `grep` over and over), and   - edit thrashing: one task made 18 `edit_file` calls on the same file; another used     62 calls with 16 harness "continuation nudge" prompts. One task that had resolved in run_01 regressed in run_02 because the submitted patch did not even compile (escaped quotes written into the source by an edit), i.e. no compile check ran before submit. The prompt already says "never repeat an identical command or search"; the model ignores it once it is looping, which matches the OP. Reducing the per-task call budget helped contain the blast radius more than any prompt wording we tried. Caveat: small sample and high run-to-run variance (OP reports 3/10 then 1/10 on reruns).
  - **Hitarth Jain** (EXPERT, 2026-10-05): Useful data point, thanks. The temperature spread is the part I find most telling: you're at 0.2 and still hitting the ceiling on three tasks, I was at 0.7 and saw it get worse (5/10 looped, 66 calls on average vs 36). So looping isn't a sampling-temperature artifact, it shows up across the range. The edit thrashing is a shape I didn't see. My looping tasks were read-heavy: same python3 -c 69 times, same grep 46 times, 0-2 edits, no test runs. Yours burned 18 edit_file calls on one file. Those may want different fixes. The read loop is the agent not noticing it already has the answer; the edit loop is it not verifying the edit landed. The compile regression is the one I'd act on first, because it's separable from the loop problem. A patch that doesn't compile is a free loss, and checking it doesn't need the closed registries, it can just be the last step in the bundle before submit. I haven't wired that up yet. Agreed that lowering the call budget beat prompt wording. It doesn't stop the loop, it caps what the loop costs, which given how little "never run the same command twice unchanged" seems to bind may be the honest trade. And yes, noise. 3/10 then 1/10 on identical reruns, so I'm treating anything under a couple of tasks as unmeasurable.
    - **Hitarth Jain** (EXPERT, 2026-10-05): Correcting myself: I said I hadn't wired up a pre-submit compile check. I had. It's already in the bundle I ran. Workflow step 4 of the system prompt is `python -m py_compile <file> && python -m pytest <closest test path> -x -q`, with a git diff review in step 5 before submit_patch(). That makes your compile regression more interesting, not less. The instruction was present and the model skipped it anyway, which is the same shape as it skipping "never run the same command twice unchanged" once it's looping. Two different instructions, one failure mode: they hold until the run goes sideways, then they stop binding. And it can't be promoted from a request to a guarantee. From HARNESS_README, adk-submission compiles the submission "without executing arbitrary competitor Python code (importlib is never used)", and the tool/model/callback registries are closed. So there's no pre-submit hook to hang a hard compile gate on. Prompt wording is the only lever available, and it's the lever we have both now watched fail. Which is why I think your budget result is the right read. If you can't make the agent reliably verify, capping what it can spend before submitting is the only remaining thing that changes the outcome.
    - **Emilio Dávola** (CONTRIBUTOR, 2026-10-05): Thanks, and thanks for the correction — that matches our experience exactly. We also have the pre-submit compile step wired in (a verification-before-submit skill plus a prompt rule), and in one run the agent still submitted a patch that did not compile (escaped quotes written into the source by an edit). So we agree: having the step in the prompt does not make it run. On the two shapes: our read-loop rule ("never repeat an identical command") is in the prompt and does not bind. The edit loop is the one we had not covered; we are going to try a shape-specific rule — after every edit, re-read the changed region (or re-run the reproduction) before editing again, so the agent confirms the edit landed instead of stacking another one. Question: have you found any wording that actually binds the read loop, or is capping the call budget the only thing that reliably limits it?


## [745731] Notes on the graph tools from auditing all 127 graphs
_undefinedv · 0 replies · 2026-10-04 · by Akhil Chinta (CONTRIBUTOR)_


## [745695] Hidden filename requirement in `fastapi_15661` (“Automate release preparation”)
_undefinedv · 0 replies · 2026-10-03 · by Pankaj Kumar (EXPERT)_


## [745601]  fastapi_15661 validation stops at ImportError during test collection
_undefinedv · 0 replies · 2026-10-03 · by Pankaj Kumar (EXPERT)_


## [745364] Has anyone confirmed a LoRA adapter actually taking effect in a scored run?
_undefinedv · 1 replies · 2026-10-03 · by Manoj Gowda BG (CONTRIBUTOR)_
- **Manojhmshetty** (CONTRIBUTOR, 2026-10-08, 1v): update: submitted v5 + a zero lora adapter (rank 16, one q_proj module, peft format) to check if the scorer can load adapters at all. it failed with "Kaggle Error", same bundle without the adapter scores 0.13. @ryanholbrook is lora loading on the scorer known to hit the vllm sampler warmup oom (256 dummy requests) on 4xL4? happy to share the submission id


## [745320] Why official starter notebook fails in second with no specific error msg
_1v · 4 replies · 2026-10-03 · by Shoto (CONTRIBUTOR)_
- **Kozykorpesh** (EXPERT, 2026-10-03): Hi Shoto! To submit your work you need to wait till your notebook will be finished, dont cancel it. After that you go to submissions section and press submit prediction,then notebook part. Select exact notebook and press submit. So after this procedure your submission will have score, you just need to wait for 10-12 hours`
  - **Shoto** (CONTRIBUTOR, 2026-10-04): @kozykappa  Hi, thanks for the suggestion. I followed those steps, which I let the notebook finish, submitted the completed notebook version from the Submissions page, and did not cancel it. However, my submission has now been waiting for about 13 hours without getting a score. At this point, I suspect this may be related to the competition GPU queue rather than the submission procedure itself.   If anyone else is seeing the same behavior, please let me know!! It would also be helpful if the organizers could clarify whether this is expected at the moment.  ![](https://www.googleapis.com/download/storage/v1/b/kaggle-forum-message-attachments/o/inbox%2F5578954%2F31ce5d4de8a24cce01c200acf9ec05b1%2FScreenshot%202026-10-04%20at%2011.43.52PM.png?generation=1791125049795083&alt=media)
    - **Kozykorpesh** (EXPERT, 2026-10-04, 1v): Oh, you just need to wait till it comes to your order to use GPU, most of the users are utilizing L4 x4, dont worry competition author will solve this problem asap, wait and your notebook will run, after full run you can submit your notebook to score, score will run without queue
    - **Shoto** (CONTRIBUTOR, 2026-10-05): @kozykappa  thank you, you are the best.


## [745220] Task prompt: "Workspace Layout" omits the source package in 115/129 tasks, and "Code Intelligence Tools" tells the model to search by keyword (which always returns 0 results)
_undefinedv · 0 replies · 2026-10-02 · by Tarun Singhal (CONTRIBUTOR)_


## [745143] gemma4-swe-kit: open-source local evaluation tools that behave like the scorer's vLLM
_1v · 1 replies · 2026-10-02 · by D A M (CONTRIBUTOR)_
- **D A M** (CONTRIBUTOR, 2026-10-08): Update: kit v0.2.0 and the data behind it, both public today. Data, as a Kaggle dataset under CC BY 4.0: the converted SWE-rebench trajectories in the harness's tool format (3,586), the curated subset (1,427) and every trajectory's curation score. https://www.kaggle.com/datasets/adesolanke/gemma4-swe-agent-trajectories. It is derived from SWE-rebench OpenHands trajectories by Nebius (CC BY 4.0), generated by Qwen3-Coder-480B-A35B-Instruct; the dataset card lists the changes. New in [gemma4-swe-kit](https://github.com/damsolanke/gemma4-swe-kit): - `g4kit-curate`: deterministic scoring and selection of converted trajectories (rebuilds the curated file byte for byte) - `g4kit-render-distill --mask-error-turns`: no loss on turns whose call hit a tool error - `g4kit-train-mlx`, `g4kit-mlx-to-peft`, `g4kit-check-peft`: LoRA on Apple Silicon, exported in the layout vLLM loads - `examples/tpu`: a LoRA trainer for the free Kaggle TPU v5e-8 - `g4kit-canary`: checks that a LoRA adapter served by vLLM actually changes the logits - `tools/fuzz_vllm_parser.py`: reproduces the 74 parser hangs


## [745138] vLLM's Gemma 4 tool-argument parser can loop forever on some malformed array arguments
_undefinedv · 2 replies · 2026-10-02 · by D A M (CONTRIBUTOR)_
- **Yang Kuang Ou** (CONTRIBUTOR, 2026-10-08): Adding source-identified nested-array examples to D A M’s existing report. Thanks for reporting the non-advancing-index problem. @ryanholbrook: could the hosts check the additional case below against the pinned scoring runtime? The competition wheelhouse contains `vllm-0.19.1-cp38-abi3-manylinux_2_31_x86_64.whl`. Its `vllm/tool_parsers/gemma4_tool_parser.py` member has SHA-256: `682b2152b76c031df9c58c3ffbb5b243945be5d8957ebdce00faef1b9de6b889` The following two synthetic argument strings reach a problematic branch of `_parse_gemma4_args`: ```text args:[[<|"|>a]<|"|>,<|"|>b<|"|>]] args:[[<|"|>replace<|"|>,<|"|>--path<|"|>,<|"|>rich/highlighter.py<|"|>,<|"|>--old<|"|>,<|"|>~]*)<|"|>,<|"|>--new<|"|>,<|"|>~@]*)<|"|>]] ``` These are argument strings for the parser, not model requests or reference solutions. In isolated CPU children, parsing each exceeded a two-second wall limit. Use a separate child process with a timeout when reproducing; no model or GPU is needed for this pure-function path. At lines 256–266 of this exact member, the nested-array depth scanner counts square brackets inside the `<|"|>` string delimiter instead of skipping string contents. A `]` inside the string can therefore close the nested slice early. The later bare-value branch (lines 271–276) can encounter a closing bracket without advancing its index. The corresponding nested-object scanner already skips delimited strings (lines 240–244). Source reference: [vLLM v0.19.1 Gemma parser](https://github.com/vllm-project/vllm/blob/v0.19.1/vllm/tool_parsers/gemma4_tool_parser.py). Could the hosts check whether the pinned scoring runtime contains this same implementation, and whether a parser correction or guard is appropriate? The harness README documents `tool_call_parser='gemma4'`, so this seems relevant to the scoring environment. Scope: this report is a source-bound, synthetic parser reproduction. It does not identify the completion responsible for any historical service outage, prove a real-service failure, or assume all scoring tasks share one server process. No private competition outcomes, traces, Agent patches or scores are included.
- **D A M** (CONTRIBUTOR, 2026-10-08): Correction to the count above: with the string generator seeded (seed 7, 60,000 strings), `_parse_gemma4_args` never returns on 74 strings, not 85. The two parsers agree on the other 59,926. The minimal examples and the cause are unchanged. The corrected numbers are also in the kit README: https://github.com/damsolanke/gemma4-swe-kit


## [745028]  undeclared tool ends the task and discards the patch
_3v · 4 replies · 2026-10-01 · by Oleksii Zhukov (MASTER)_
- **Ryan Holbrook** (STAFF, 2026-10-01, 1v): Yes, let me look into it and I'll implement something.
- **Whisper Last** (CONTRIBUTOR, 2026-10-03): Hi @ryanholbrook, a quick follow-up: is a fix for this live on the scorer yet? The public wheelhouse is still the 09-30 build (adk_submission 0.2.12), so we can't tell from it. A data point in case it helps: on all 129 public tasks with the graph tools declared and the default task message, Gemma called `search_similar_code` 142 times in 91 tasks and 140 of those calls returned nothing (see also #745220), so the advertised section matters even for submissions that do declare the tools. Building the tool sections from the tools a submission declares, and returning an unknown-tool call to the model as a tool error instead of ending the task, would fix both. Thanks!
- **Joseph Arthur Koo** (CONTRIBUTOR, 2026-10-02): A second trigger for the same failure class, seen in local runs of a skills-based submission with the official wheels (google-adk 1.36.1; swegemma 0.2.7 and adk-submission 0.2.12 from wheelhouse v28; same code in v25): 1. Gemma sometimes calls run_skill_script with file_path as a JSON list, e.g. {"skill_name": "...", "file_path": ["scripts/x.py"], "args": [...]}. 2. google/adk/tools/skill_toolset.py L838 (run_async) then calls file_path.startswith("scripts/") on the list and raises AttributeError: 'list' object has no attribute 'startswith'. 3. The exception is not turned into a tool error for the model. It escapes to swegemma/harness/agent_runner.py L799-801 (except Exception -> "Sandbox execution error: 'list' object has no attribute 'startswith'"), which ends the task. 4. agent_patch keeps its initial '' (L209). The submitted-patch and working-tree fallback at L758-776 only runs on a normal end, a time-out or the call limit (L741), so the task is scored with an empty patch, even if submit_patch already succeeded. In our local runs this ended about 3% of task-runs (33 of 960), most at the first skill call, and more often at higher sampling temperature. All 33 occurrences happened on the first skill call of a run, or on the first call after a context compaction; with the model's own earlier correct call in context it never happened (0 of 214). A one-line coercion (a single-element list to its string), or returning a validation error to the model as for other bad arguments, would keep the task alive. Thanks!


## [744951] Hidden test set
_1v · 2 replies · 2026-10-01 · by Wilmer E. Henao (GRANDMASTER)_
- **Ryan Holbrook** (STAFF, 2026-10-01, 2v): No, the test set draws from private repositories not available publicly.
  - **Varun Ambadi** (CONTRIBUTOR, 2026-10-04): Does this mean that the test set will contain completely different topics from the training tasks, or will it be fastapi, rich, requests and httpx, but in a different proportion?


## [744825] Test-file reset before test_patch is a no-op (git checkout aborts on missing pathspecs)
_2v · 1 replies · 2026-10-01 · by ISAKA Tsuyoshi (MASTER)_
- **Ryan Holbrook** (STAFF, 2026-10-01, 2v): Addressing now.


## [744807] Submission errors after the Sep 30 wheelhouse update
_20v · 22 replies · 2026-10-01 · by Asim Ersoy (CONTRIBUTOR)_
- **Ayush Thakur** (MASTER, 2026-10-01, 5v): Yes this is an issue. My submission id: 56747946 Also I think if the daily submission limit is 1, we should only count it towards a successful submission. Anything that's infra related should not be counted towards a submission. 2ndly It would be nice to know what's the underlying stack that's running: - does inference recover itself in case it goes down? - does sandboxes have retries as well? I think a bit more clarity on how the infrastructure is designed/wired together will help.
- **Lasme** (CONTRIBUTOR, 2026-10-01, 3v): Same here: submission 56726945 (2026-10-01 00:06 UTC) ended with "Your notebook hit an unhandled error while rerunning your code" and no score. It validates locally with the Sep 30 wheelhouse. @ryanholbrook could you check what raised, and let us know when it is safe to resubmit? Thanks!
- **Radek Maciaszek** (CONTRIBUTOR, 2026-10-01, 1v): Same here. I re-uploaded a byte-identical submission for rescoring: same four files, verified by sha256 per file against the archive that scored normally on 25 Sep. Nothing changed on my side. Since you offered to rerun the affected submissions in #743683 so people wouldn't lose a slot, would the same apply to these?  Happy to supply submission ids or anything else useful.
- **Chandram Dutta** (CONTRIBUTOR, 2026-10-01, 1v): @ryanholbrook, could you check what broke? If it’s on the scorer side, could 56745031 be rerun or the daily allowance restored? And please let us know when it’s safe to resubmit. Thanks!
- **Pavel Nasovich** (CONTRIBUTOR, 2026-10-01, 1v): Same here: submission 56732762 (2026-10-01 00:17 UTC) ended with "Notebook Threw Exception" about 5 minutes after submitting, with no score. It is byte-identical to our submission 56574678 (same zip, sha256 e4e62d2d…), which scored 0.10 on 2026-09-26. The packaging notebook is a CPU script that writes an embedded 4-file zip (agent.yaml, prompt, sampling, eval_config; no adapters or skills) and reads nothing from /kaggle/input. The same zip runs fine on 4x L4 with the current wheelhouse (adk-submission 0.2.12): vLLM 0.19.1 starts with the new --reasoning-config and --no-scheduler-reserve-full-isl flags in about 340 s, and the agent jobs complete. So the failure seems to happen earlier in the scoring pipeline. @ryanholbrook could you check what raised, rerun it or restore the daily allowance, and let us know when it is safe to resubmit? Thanks!
- **Ahmed Almarwani** (CONTRIBUTOR, 2026-10-01, 1v): Same issue: submission 56746524 (2026-10-01 07:39 UTC) ended after ~12 minutes with "Notebook Threw Exception". The same zip ran cleanly in an offline 4xL4 notebook with the current wheelhouse a few hours earlier. @ryanholbrook could you check what raised and, if it's on the scorer side, rerun it or restore the allowance? Thanks!
- **yuchen1g hu** (CONTRIBUTOR, 2026-10-01, 1v): Hi @ryanholbrook, I am also experiencing this issue with submission 56740062, submitted on Oct 1 at 01:04:37 UTC. It ended with “Notebook Threw Exception” and no score. My packaging notebook (version 10) completed normally. I downloaded the actual submitted ZIP and confirmed that it is byte-identical to the bundle tested with the official Evaluator on Kaggle 4×L4. Both public development cases passed verification, with 40 tests passing in total. The bundle uses the required Gemma model and no LoRA adapters. The packaging notebook only writes an embedded ZIP; it does not run inference or read task data. It uses CPU and a 300-second session timeout. I have not established the root cause of the scoring failure. Could you inspect the underlying exception for submission 56740062? If this was a scoring infrastructure issue, could the submission be rerun or the daily allowance restored? This failed submission used my only allowance today. Please also let us know when it is safe to resubmit. Thank you!
- **GopalKAI** (CONTRIBUTOR, 2026-10-01, 1v): Hi, my submission also failed with "Notebook Threw Exception" today (submitted around 04:45 UTC on 1 Oct). The same agent.yaml and prompt scored 0.05 on 30 Sep. Only eval_config.yaml values changed (max_time_minutes 10, max_tool_calls 60). Two questions: Is the wheelhouse issue fixed now, so new submissions will run normally? Will daily submission slots lost to this error be restored?
- **parmanu** (CONTRIBUTOR, 2026-10-01, 1v): hello @ryanholbrook, Same issue facing with my latest submission `id:56741974`, getting status as failed. It is passing in local bench like previous submission.
- **Yehuda Rubin** (CONTRIBUTOR, 2026-10-01, 1v): It happened to me too, and it cancelled my submission.
- **Hira Norm** (EXPERT, 2026-10-01, 1v): Same issue with submission 56722759. The only change from my previous submission, which scored normally before the wheelhouse update, was the time budget in eval_config.yaml.
- **Ryan Holbrook** (STAFF, 2026-10-01, 2v): We had a GPU outage overnight. Resolved now, and submissions should be working again.
  - **Chandram Dutta** (CONTRIBUTOR, 2026-10-01, 6v): would be great if the failed runs are started again or the daily limit be reset!
  - **Neo Juan** (CONTRIBUTOR, 2026-10-03): Hi @ryanholbrook, same issue on Oct 3. Both notebooks ran COMPLETE (344s / 679s, local validator passed, model `gemma-4-31b-it-qat-w4a16-ct`), but both submissions ended as `SubmissionStatus.ERROR` with only the generic "A system error. Please try resubmitting to resolve the error and contact Kaggle Support if it persists." and no score: - 56784230 (Getting Started notebook, 2026-10-03T00:00:13Z) - 56785158 (Gemma 4 SuperAgent, 2026-10-03T00:16:03Z) Bundles validate locally (UTF-8 clean, no BOM, agent.yaml at zip root). Could you please check if these were hit by the same backend issue, and rerun them / restore the daily slot if so? Thanks!
- **David Martinez** (CONTRIBUTOR, 2026-10-01, 2v): Same here — submission 56739457 (Oct 1, 00:30 UTC): a prompt-only bundle (no adapters), validated locally against the official harness + wheelhouse on all 129 public tasks. It died with "Notebook Threw Exception". Our previous prompt-only submission (Sep 30, 04:21 UTC) scored normally (0.10), so nothing on our side changed except the scoring environment. Thanks for looking into it!
- **Noah Sabaj** (CONTRIBUTOR, 2026-10-01, 2v): Same error here. Submission 56741570 (Oct 1, 02:33 UTC) failed about 7 minutes after submitting with "Your notebook hit an unhandled error while rerunning your code". The notebook only writes a 4-file submission.zip (agent.yaml, prompts/system.md, configs/sampling.yaml, eval_config.yaml; no adapters or skills) from strings embedded in the notebook, and reads nothing from /kaggle/input. The same agent files ran without errors on 40 public tasks in an eval notebook on the 4x L4 machine, with the wheelhouse dataset attached on Oct 1. Our earlier submission 56719705 (Sep 30, 21:57 UTC) failed with the same message.
- **hsiaosuan** (EXPERT, 2026-10-01, 2v): Similar issues with submission 56740906. Previous uploads before the wheelhouse update was all working fine
  - **hsiaosuan** (EXPERT, 2026-10-02): The submission was made with the kaggle CLI uploading a submission.zip containing an agent.yaml, subagents and role divisions, configs,.yaml files, no lora adapters yet. other participants are seeing the same issue, this might not be isolated.
- **roll0ver** (CONTRIBUTOR, 2026-10-08): Same "A system error. Please try resubmitting…" on two consecutive submissions: 56909631 (2026-10-07 11:41 UTC) and 56925838 (2026-10-08 00:18 UTC). 56925838 is the unchanged public 0.18 budget-fit bundle (4 files, prompt-only, no adapters), verified against the official 0930 harness with real-model request traces. @ryanholbrook could these be rerun or the allowance restored? Thanks!
- **Med Mongi Benyaiche** (CONTRIBUTOR, 2026-10-01): Hi @ryanholbrook, thanks for confirming the GPU outage was resolved. Our submission 56747846 (2026-10-01 08:52 UTC, prompt-only bundle, no adapters, same Gemma model) ended after about 5 minutes with "Your notebook hit an unhandled error while rerunning your code" and no score. The same archive ran 20 public tasks cleanly on a 4×L4 notebook with the current wheelhouse a few hours earlier, so we believe the failure was the overnight outage, not the submission. That failure used our daily allowance (a retry today is refused: "daily Submission allowance (1) used"). Could it be rerun, or the allowance restored for the affected submissions? Thanks!
- **Hamed Seyed-allaei** (EXPERT, 2026-10-01): Same here, and it was my first submission :/
- **Avery Wright** (CONTRIBUTOR, 2026-10-01): Same. My submission 56740087 (2026-10-01 01:06 UTC) ended with "Notebook Threw Exception" and no score. It's a prompt-only bundle (no adapters) that differs from my previous submission 56691354 only in max_output_tokens


## [744692] Compaction can't trigger at token_threshold 32,768, and overflow then discards the patch (follow-up to #743456)
_2v · 3 replies · 2026-09-30 · by Avery Wright (CONTRIBUTOR)_
- **Ryan Holbrook** (STAFF, 2026-09-30, 3v): Thanks, I will look into it.
  - **Oleksii Zhukov** (MASTER, 2026-10-01, 2v): Any update? Current harness readme says (since sep 25 update). >Compaction (EventsCompactionConfig): >compaction_interval = 5 >token_threshold = 14,336 Which matches public notebook and that's the value I used in local runs. But yeah +1 on confirmation. Would be great if you can tell which value scorer matches, updated 14,336 or still 32,768
  - **Dat LQ.** (CONTRIBUTOR, 2026-10-01, 1v): I got the same issue. Wasted a daily submission 😭


## [744577] ONLY ONE search_similar_code call can blow your context up
_1v · 2 replies · 2026-09-30 · by Whisper Last (CONTRIBUTOR)_
- **Ryan Holbrook** (STAFF, 2026-09-30): Thanks for the heads up. I will limit to `max_stdout_chars` like other tools. Glad you're liking the graph tools!
  - **RISHAV KUMAR** (CONTRIBUTOR, 2026-09-30): How we can limit in our local setup ?


## [744370] FastApi tasks fail even with the gold patch, typing_inspection seems to be missing
_3v · 4 replies · 2026-09-29 · by Vivek K N (CONTRIBUTOR)_
- **Oleksii Zhukov** (MASTER, 2026-09-29, 1v): I see the same, and it matches what I found when I ran every gold patch through the official harness (`Evaluator.evaluate_task` with the agent replaced by the patch) on 2026-09-25. Might have been updated. - In **Docker**: fastapi: 63 tasks fail at import, exactly as you describe: pydantic 2.13.4 arrives without `typing_inspection`. As far as I can tell, the harness unpacks the newest version of each small wheel straight into site-packages without resolving dependencies, which is how pydantic loses one. `dirty_equals` and `inline_snapshot`, which many fastapi tests import, are missing too. - In **Kaggle's notebook image** with the subprocess sandbox behaves differently. It ships pydantic 2.12.3 with typing-inspection 0.4.2, so fastapi imports work there, and 71 tasks pass with their gold patch (42 rich, 29 fastapi). The remaining fastapi failures there are the missing `inline_snapshot` and `dirty_equals` helpers. requests and httpx can't be tested there because of their src layout. The leaderboard tasks come from private repositories, so this mainly distorts local CV. But if the scorer stages dependencies the same way, some hidden tasks could fail for the same reason whatever the agent does. It would be great if the hosts could confirm how dependencies are installed for the hidden tasks.
  - **Ryan Holbrook** (STAFF, 2026-09-29, 2v): I can confirm that the hidden tasks validate at 100% with a "gold patch" submission.
    - **Ritwika Kancharla** (CONTRIBUTOR, 2026-09-29, 2v): Could you please fix the training data, inline snapshots are missing in a lot of the fastapi tasks.
    - **Yuankun Zou** (CONTRIBUTOR, 2026-10-06): Could you please also verify that the "gold patch" are deducible locally?  It seems like in the training data, some tests anticipate the model to write function/module under name that is never mentioned, or other edits that are completely not even hinted in the repo or the problem statement. Also there are cases where the model is given an issue link, but the sandbox is offline.


## [744354] Thinking mode drops the model's thoughts between tool calls (vLLM ignores `reasoning_content`). Will the scoring environment be patched?
_10v · 6 replies · 2026-09-29 · by KE WU (EXPERT)_
- **Ryan Holbrook** (STAFF, 2026-09-29, 3v): Thanks for the heads up. Looks like this is a bug/incompatibility in how ADK and vLLM process reasoning tokens. vLLM [fixed](https://github.com/vllm-project/vllm/pull/42664) this in a later version. I'll add a patch accordingly and try to deploy later today. Unfortunately, due to compute constraints, we won't be able to rescore all existing submissions.
  - **CTO** (CONTRIBUTOR, 2026-09-30): @ryanholbrook any update on this? Thanks
    - **Ryan Holbrook** (STAFF, 2026-09-30, 2v): It's incoming.
  - **TheFusionCube** (CONTRIBUTOR, 2026-10-01): Yeah I was wondering why my SFT was rederiving its own reasoning so much.
- **MrMadsheep** (CONTRIBUTOR, 2026-10-01): Just to confirm, your intention is to fix it? This will majorly affect how the submission models are configured and trained. With the fix in place the agent hits compaction limits and context limits much earlier.
  - **Ryan Holbrook** (STAFF, 2026-10-01, 2v): Yes, this is unambiguously a bug. The fix should be in the current wheelhouse.


## [744331] With LoRA enabled, the 4xL4 KV cache shrinks to ~7.6k tokens; requests longer than that hang
_3v · 4 replies · 2026-09-29 · by Adithya Giridharan (CONTRIBUTOR)_
- **Pierre Baume** (CONTRIBUTOR, 2026-10-04): Here's what Claude has to say, below. I hope that it helps. > With wheelhouse v28 on 4xL4 (util 0.80, TP 4, vllm 0.19.1), a single rank-16 adapter now loads and serves. Prompts of 28k > tokens complete and agent runs reach 25k-token prompts, so the 744331 hang is fixed. The KV cache still drops from 36,432 to > 27,712 tokens (0.76x, 8.34 -> 6.34 GiB per GPU). Almost all of the loss is CUDA-graph specialization: with LoRA, vLLM > captures every graph twice (PIECEWISE 51 -> 102, FULL 35 -> 70; graph memory 2.19 -> 4.07 GiB estimated). The rank-16 > buffers themselves cost about 0.1 GiB. A bundle with an adapter sends every request to that adapter, so the no-LoRA graphs > are never used. Could the scorer pass `compilation_config={"cudagraph_specialize_lora": False}` when `--enable-lora` is set? > We measured this on the same 4xL4 stack, adding the flag through `VllmConfig.extra_args`. The adapter run then keeps 34,288 > of the base's 36,432 tokens (0.94x, 7.85 vs 8.34 GiB), with 51/35 graphs instead of 102/70. The 16k and 28k prompts and an > agent task through the adapter run normally. I can share logs if needed. Just let me know.
- **Ryan Holbrook** (STAFF, 2026-09-30): Thanks for the report. I will patch to set the `loras` parameters based on the submission. It looks like a bug in our vLLM version is causing the hang, but I think I have a workaround.
  - **whoami** (CONTRIBUTOR, 2026-09-30): A related data point: our adapter submission 56719837 (sent 2026-09-30 22:04 UTC) completed after about 30 minutes with no score and "Your notebook hit an unhandled error while rerunning your code." The bundle is identical to our submission 56659914, which scored 0.06, plus adapters/trained_lora/ (PEFT LoRA, r=64, lora_alpha=64, target_modules q/k/v/o/gate/up/down_proj, 980 MB safetensors). It's referenced as adapter: trained_lora on the root agent and on both AgentTool sub-agents. It is within the HARNESS_README limits, and it compiles with the v25 wheels. An adapter of the same shape loaded and served ~4K-token prompts through VllmServer in a Kaggle 4xL4 notebook. Could you check what raised in this run, and whether it's related to the loras patch? If it was on the scorer side, a rerun once the fix is live would be much appreciated.
- **whoami** (CONTRIBUTOR, 2026-09-30): Independent confirmation with a trained rank-64 adapter, same setup (Kaggle L4x4, wheelhouse v25, the getting-started `VllmConfig` launched through `VllmServer.build_cmd()`: `--enable-lora --max-loras 8 --max-lora-rank 128`, `--max-model-len 32768`, `--gpu-memory-utilization 0.9`, TP 4). Startup log with the adapter mounted: - `Available KV cache memory: 1.74 GiB` (per GPU) - `GPU KV cache size: 7,600 tokens` - `Maximum concurrency for 32,768 tokens per request: 1.43x` (misleading, see below) Chat completions, 64 output tokens: - ~4,000-token prompt: served by the base model (7.9 s) and by the adapter (5.4 s). - ~14,000-token prompt: **never returns**, for the base model name and the adapter name alike (900 s read timeout each). No error; the request stays in the waiting queue. With `scheduler_reserve_full_isl` (default true) the scheduler waits for KV space that can never be freed, so the request hangs until `max_time_minutes` ends the task. This narrows your bound: the limit sits between ~4K and ~14K, consistent with the 7,600-token figure. The arithmetic also matches: this model stores ~246 kB of KV per token per GPU at TP 4 (16 KV heads x 256 head_dim x 60 layers, bf16), so 1.74 GiB holds 7,600 tokens and 46,048 tokens need ~10.5 GiB. Mounting one adapter under the defaults removes ~8.8 GiB of KV per GPU, while a single rank-64 adapter's weights are ~0.2 GB per GPU. In our evaluation runs under the notebook's compaction settings, 99% of episodes exceed 7,600 prompt tokens, so a submission that ships an adapter would time out on nearly every task regardless of the adapter's quality. Submissions without an adapter never get `--enable-lora` and are unaffected. Two changes on the scoring side would fix it: 1. Size the LoRA slots to the submission: `max_loras=1` and `max_lora_rank` equal to the shipped adapter's rank (or a higher `gpu_memory_utilization`), which restores the KV cache. 2. Fail fast on requests that cannot fit (or disable `scheduler_reserve_full_isl` for this hybrid-attention model), so an oversized prompt returns an error instead of consuming the whole task time limit. @ryanholbrook could you confirm which `VllmConfig` the private scorer uses when an adapter is present? If it is the notebook default, LoRA submissions are currently scored under a 7,600-token context.


## [744319] How well do your CV and LB correlate?
_10v · 4 replies · 2026-09-29 · by ISAKA Tsuyoshi (MASTER)_
- **508shuto** (EXPERT, 2026-09-30, 1v): I'm seeing a similar mismatch: in my small set of experiments, the configuration with the highest CV score actually had the lowest public LB score. **Dataset** - 38 tasks from the Rich repository (not the full public dataset) - Only tasks where the none/gold controls behave as expected - Limited to Rich for now, since I couldn't get reliable controls for other repositories in my local grading environment **Setup** - Generation: Kaggle Notebook with 4× L4 GPUs - Grading: official verifier in Docker (ARM64), run locally **Scores** | CV | Public LB | |---|---| | 0.211 | 0.10 | | 0.237 | 0.08 | | 0.316 | 0.03 | | 0.289 | 0.05 |
- **daoviet** (EXPERT, 2026-09-30, 1v): My agent reached ~0.2 in the local validation, but when it came to LB, it dropped to < 0.12. Haven't made any progress for a week.
- **c-number** (GRANDMASTER, 2026-09-29, 2v): Congrats to your good correlation! Which data did you use to calculate CV?
  - **ISAKA Tsuyoshi** (MASTER, 2026-09-29, 2v): Thanks! Just the official dataset.


## [744272] Tool results reach the model double-JSON-encoded: a line of code with quotes turns into a wall of backslashes
_8v · 6 replies · 2026-09-29 · by Whisper Last (CONTRIBUTOR)_
- **D A M** (CONTRIBUTOR, 2026-10-02, 1v): Following up for anyone tracking this: the fix is live in the 09-30 wheelhouse. Tool results now reach the model as one level of JSON, and `edit_file` gained a fallback that retries the match with escapes removed. We re-scored the replay from my earlier comment against that fallback. Edits that failed only because the model copied escaped text into `old_string` now succeed. What still fails is a call that loses an argument because a string was closed with a backtick: 4 of 45 edit calls with the old double encoding and 7 of 40 with a single level. Thanks for turning this around quickly, @ryanholbrook.
- **D A M** (CONTRIBUTOR, 2026-09-30, 2v): Thanks for addressing this. One data point that may help choose between the two fixes proposed above: we held 30 real edit contexts fixed (same system prompt, issue, analyzer answer and a read_file of the lines to change) and varied only how the read_file observation was encoded, sampling the next call three times per condition through the official chat template and vLLM's gemma4 parser at temperature 0.2: | Observation encoding | edit_file calls | failed (old_string not found or argument lost) | |---|---|---| | current harness (JSON inside JSON) | 45 | 22% | | one level of JSON | 40 | 62% | | raw text | 43 | 0% | A single level of escaping was worse than two in these contexts: sequences like a backslash followed by n look like ordinary Python escapes and get copied into old_string, while the doubled form was more often recognized as an artifact. Rendering the result as raw text (the second option in the post, a mapping reaching the chat template so the tool response block holds unescaped text) removed the failures entirely. So if only one change is possible, the raw-text path looks much safer than returning a dict that still arrives as one level of JSON. One implementation detail we hit while testing the raw path: a dict passed as the content of a role "tool" message does not reach the mapping branch of format_tool_response_block. Jinja treats a dict as a sequence, so the template's content-parts branch iterates its keys and fails ('str object' has no attribute 'get'). The unescaped rendering needs the response to arrive through a path where the template sees a mapping (or the content-parts branch to check for a mapping first).
- **Ryan Holbrook** (STAFF, 2026-09-29): Thanks for the report. Addressing now.
  - **MrMadsheep** (CONTRIBUTOR, 2026-10-01, 1v): hi, what's the latest on this? this has a major influence on how training data is generated, it's important to address before people sink too much time into this competition
    - **Ryan Holbrook** (STAFF, 2026-10-01): The latest wheelhouse should have this fixed.
- **Shengkai Su** (CONTRIBUTOR, 2026-09-29): I’ve encountered the same issue. In my view, the model is weak, and the harness environment and tools are also a bit problematic. However, I suspect this might be a "feature" (or you can call it a "bug"), and I am currently working around it. If the organizers fix it, we are happy to see it, but some participants might have to redo their work, given that the competition has already been started for several days.


## [744070] Can the scoring server load Gemma 4 LoRA adapters?
_1v · 1 replies · 2026-09-28 · by clustifier (GRANDMASTER)_
- **Ryan Holbrook** (STAFF, 2026-09-28, 1v): We're using a patched version of vLLM 0.19, updated in the wheelhouse recently. You might try re-downloading or updating your wheelhouse dataset if you haven't recently. The [getting started](https://www.kaggle.com/code/ryanholbrook/getting-started-gemma-4-developer-agent) notebook appears to show it working.


## [744040] Embeddings for search_similar_code appear near-collapsed
_2v · 1 replies · 2026-09-28 · by Tarun Singhal (CONTRIBUTOR)_
- **Adithya Giridharan** (CONTRIBUTOR, 2026-09-29): Independent check on our side, consistent with yours: on fastapi_14246 the node embeddings give a mean random-pair cosine of 0.78 (7% of pairs >= 0.99; 2,635 distinct vectors among 3,619 nodes), and on rich_3905 0.90 (11% >= 0.99). A related coverage issue in the graphs themselves (one commit per repo checked): every edge has type `calls`, and no `async def` function appears as a node: 0 of 57 async functions in fastapi's package (e.g. routing.run_endpoint_function, routing.serialize_response, dependencies.utils.solve_dependencies) and 0 of 100 in httpx's async client (src/ahttpx). rich and requests have no async code, so they are unaffected. @ryanholbrook: does the hidden test set use the same graph/embedding pipeline, and could async functions (and ideally import/containment edges) be included? Also, which embedding model produced the 256-d vectors?


## [744029] swegemma 0.2.7: unpacked-wheel cache ignores the wheel set, so added wheels have no effect locally
_undefinedv · 0 replies · 2026-09-28 · by Francesco Simone (CONTRIBUTOR)_


## [743973] Gold patches fail offline for most FastAPI and requests tasks (missing test dependencies in the grading environment?
_7v · 3 replies · 2026-09-28 · by wrath333* (CONTRIBUTOR)_
- **JohnParkerson** (CONTRIBUTOR, 2026-09-28, 2v): Same. I pulled everything directly from the data tab.  Here's everything I found, sorted: These are definite dataset bugs, and gold patch cannot pass on py3.13 8× requests tasks — `6589, 6592, 6629, 6757, 7328, 7433, 7502, 7505`  - Python 3.13 enables `VERIFY_X509_STRICT` by default; pytest-httpbin's bundled cert has no Authority Key Identifier → every https test fails with `SSLCertVerificationError: Missing Authority Key Identifier`. Since resolution requires the whole touched test file to exit 0, these are unresolvable for everyone. (Verified: gold patches produce 315+ passed but the same 7–10 inherent SSL/timeout failures.) 3× version-gated required tests — `fastapi_14186`, `fastapi_15745`, `rich_3486`  - The `test_patch` adds tests decorated `@needs_py_lt_314` (which is `skipif(sys.version_info > (3,13))` → **skips on every 3.13.x**, including 3.13.0, because `(3,13,0) > (3,13)` tuple-compares True) and `skip if(minor >= 11)`. On the 3.13 runtime they can never run — only skip. If the scorer counts extracted test names as required-and must-pass, these are unresolvable; if it precomputed FAIL_TO_PASS on the same env, they're excluded and just noise. 1× Python-behavior drift — `rich_3472`  - `test_attrs_broken_310` expects `'Foo' object has no attribute 'bar'`; on 3.13 CPython emits the full `__qualname__` (`'tests.test_pretty.<locals>.Foo'`). No patch can fix a Python-version difference in the error string. Dead task.
- **Claire Bedecarre** (CONTRIBUTOR, 2026-09-29): I think there are two problems: 1. Missing wheels (pytest collection fails for every fastapi task, gold patch included) With swegemma 0.2.7, the published `sandbox/wheels/` and the image from `docker/Dockerfile.sandbox`, every fastapi task exits pytest with code 2 at collection: ``` E   ModuleNotFoundError: No module named 'typing_inspection' ``` Cause: the wheelhouse ships `pydantic-2.13.4`, whose METADATA declares `Requires-Dist: typing-inspection>=0.4.2` (every pydantic >= 2.11 needs it), but no `typing_inspection` wheel is included. The offline install in `container_setup.py` silently skips it, so `import fastapi -> import pydantic` fails regardless of the patch. Also absent from the wheelhouse but imported directly by the tests: `inline-snapshot` (+ `asttokens`, `executing`) – needed by 22 of the 67 public fastapi tasks; `dirty-equals` – 9 tasks; `ujson`/`orjson` – 2; `python-multipart` – 1. 2. Starlette version selection After adding those wheels locally, a gold-patch control over the 67 non-dev public fastapi tasks resolves only 13/67. The wheelhouse contains 60 starlette versions (0.19.0 … 0.52.1, 1.3.1, 1.6.0), but `container_setup._deduplicate_wheels` keeps the *highest* version per package and `_ensure_container_site_packages` unpacks that set into site-packages before `sandbox/setup.py` runs; `setup.py` is called with `--fast-path`, which installs nothing (its slow path also strips version constraints). So every fastapi commit runs against **starlette 1.6.0**. Starlette 1.0 removed `Router(on_startup=...)`, hence 48 tasks fail with: ``` TypeError: Router.__init__() got an unexpected keyword argument 'on_startup' ``` Only commits that happen to be compatible with starlette 1.x can pass. As such, 54/67 public fastapi tasks are automatically failed with the shipped harness, gold patch or not.
- **Bharat** (CONTRIBUTOR, 2026-09-28): I'm also facing the same, I've reproduced it using the getting started kernel. I've patched the Evaluator to bypass the model call and return the ground truth directly. https://www.kaggle.com/code/bharat0/eval-errors-gemma-4-developer-agent


## [743964] Clarifications on 12h overrun, ParallelAgent concurrency, LoRA loading, and self-generated training data
_1v · 3 replies · 2026-09-28 · by Tarun Singhal (CONTRIBUTOR)_
- **Ryan Holbrook** (STAFF, 2026-09-28, 1v): - 12h overrun: Not yet. Budget per task using `eval_config.yaml`. - Parallel: I we don't support parallel calls. - LoRA: I applied a fix for LoRA loading yesterday. You can see the limits on rank and size in the getting started notebook and also in the `HARNESS_README.md`. There's also a total submission limit of 3GB. - Training data: Training on gemma-4-31b itself is fine. We'll try to have an answer for outputs from other models soon.
  - **Tarun Singhal** (CONTRIBUTOR, 2026-09-28): Hi @ryanholbrook , thanks for the earlier answers. Two follow-up questions about the agent schema: Callbacks: SandboxedLlmAgentConfig accepts before_model_callbacks, after_model_callbacks, before_tool_callbacks and after_tool_callbacks (resolved by name from CallbackRegistry), but the registry seems to be empty in adk-submission 0.2.11. Are any callbacks registered in the scoring environment, or planned? For example, a pre-approved callback that stops an agent after N identical consecutive tool calls, or one that restarts the agent with a fresh context. In our traces, the most common failure of gemma-4-31b is repeating the same tool call many times until the time budget runs out. Forcing tool calls: a model reply without a function call ends an LlmAgent. Is there a supported way to require a tool call on every turn (like tool_config / function-calling mode ANY in ADK), or is that intentionally not exposed?
- **Aker** (CONTRIBUTOR, 2026-09-29): I'm very curious whether the Notebook Timeout is caused by exceeding the upper limit of the inference budget. In other words, could this potentially be resolved by reducing the inference budget for each individual task?


## [743800] Which google-adk versions and YAML features does the official evaluator support?
_1v · 2 replies · 2026-09-27 · by ansheng jhang (CONTRIBUTOR)_
- **Ryan Holbrook** (STAFF, 2026-09-27, 2v): 1. I would take the set of packages in the wheelhouse dataset as the authoritative set of packages for this competition. 2. We do not support for ADK 2.x features for this competition (maybe for future competitions). The scoring environment has a fixed set of packages installed which cannot be modified. 3. The `HARNESS_README.md` has some of this information. Almost any kind of ADK 1.x configuration is allowed, as described in the [Agent Config spec](https://adk.dev/api-reference/agentconfig/). We block anything that allows arbitrary code execution.


## [743743] You can run Gemma 4 31B QAT locally with llama.cpp
_undefinedv · 0 replies · 2026-09-26 · by Jacek Poplawski (EXPERT)_


## [743715] computing resources
_undefinedv · 10 replies · 2026-09-26 · by Saurabh Dasgupta (CONTRIBUTOR)_
- **Joseph Ayanda** (CONTRIBUTOR, 2026-09-26): Is there a supported way to use the competition's four L4 GPUs in a private research notebook with no competition data source mounted, or with an official sanitized development-only resource instead? We want to use only the permitted Gemma model, approved wheelhouse and development tasks while keeping reference fixes, verification tests and held-out tasks inaccessible during generation. Standard sanitized-only notebooks currently offer T4 x2, while attaching the competition source enables L4 x4. Does Kaggle provide an entitlement-only competition association, an approved private template, or a sanitized resource that grants L4 x4 access? Please also clarify the applicable free quota and notebook storage limits. This is an access/configuration question; no solution code, model output, private data or credentials will be included.
  - **JohnParkerson** (CONTRIBUTOR, 2026-09-26): Competition source has to be attached. Notebook can be private, but it needs to be attached. Of course, don’t abuse it for something outside this competition, since Kaggle staff can eject you by their discretion.
- **JohnParkerson** (CONTRIBUTOR, 2026-09-26): You probably can’t post train locally. You may be able to run the model for inference and A/B, but probably need cloud for SFT and RL.
  - **Saurabh Dasgupta** (CONTRIBUTOR, 2026-09-26): Thank you John. That leaves me out. Unfortunately I don't have resources for online computing.  The people likely to win this competition do!  Thanks again John.
    - **JohnParkerson** (CONTRIBUTOR, 2026-09-26): Yeah MLX would probably be slow for inference anyways. Of course, CUDA is always preferred, with tensor cores, but you could post train on the Kaggle GPUs, and run the customized harness with your own laptop to improve it, but in my experience even with my 128gb m4 MacBook, it’ll probably overheat and shut off (which would stop your iterations), so I have my own 64gb rig of Nvidia GPUs. I also was using oMLX, which is essentially one of the most optimized inference stacks for Metal.
    - **Justin Scott** (CONTRIBUTOR, 2026-09-26): Modal offers $30 of free credits a month. I typically have run SFT/RL on their systems costing about $5-8 per a run. Caveat being it is cost beneficial once you have all the setup kinks figured out. Ping me on here I'll share my open source work on Modal and using Gemma and Qwen based models on Modal which should save you a few days of pain if you want! I'm working on my setup for this competition on Modal right now and if it's not to much of a giveaway I can open source those scripts for this competition as well.  Having your SFT/RL regime and data organized and ready to go will save you compute cost and resources.
    - **JohnParkerson** (CONTRIBUTOR, 2026-09-26): Lowkey could I get your setup? I still need resources for post training.
    - **Justin Scott** (CONTRIBUTOR, 2026-09-26): [LLM Tuning](https://github.com/jscott3201/llm-tuning) [Gemma Tuning](https://github.com/jscott3201/Model-Tuning) This should be enough to get past the hard part with Modal. For the sake of the competition I won't dive into my data mix and overall setup but this should make getting into Modal and going with Gemma pretty much out the box easier. I've built MLX/Metal inference engines around the Gemma models (Hyperion Project) so seeing this competition was a fun one to get into for me haha
    - **Saurabh Dasgupta** (CONTRIBUTOR, 2026-09-26): Thanks John. Will wait for another competition!
    - **Saurabh Dasgupta** (CONTRIBUTOR, 2026-09-26): Thank you so much for your offer Justin. I'll defo hit u up in another competition.


## [743573] How to package and resolve custom Python tools in submission.zip given adk-submission's closed ToolRegistry?
_1v · 1 replies · 2026-09-26 · by M.A.P.L.E MAGI Labs (CONTRIBUTOR)_
- **Ryan Holbrook** (STAFF, 2026-09-26): Include them as scripts in a skill. They will be available in the sandbox and your agent can execute them there.


## [743508] LoRA adapters are silently wiped in the patched vLLM 0.19.1 (Gemma4 decoder layers registered twice)
_4v · 6 replies · 2026-09-26 · by Whisper Last (CONTRIBUTOR)_
- **Fawad07** (CONTRIBUTOR, 2026-10-08): Thanks for the fixes. I re-tested on the current wheelhouse (`adk_submission` 0.2.12 and the patched vLLM 0.19.1 wheel from 2026-09-30). The memory problem is solved, but the adapter weights still don't change the model's output. The cause now looks different from the double registration. **Setup.** Kaggle 4× L4, the Getting Started image, `VllmServer` + `discover_adapters(<submission root>)` with the scorer values (`gpu_memory_utilization=0.80`, `max_model_len=32768`). The submission has two adapters, both built from the sample `main_lora` (rank 4, `q_proj`/`o_proj`, layer 0) with `lora_B` replaced by noise: `test_lora` N(0, 1e-3) and `loud_lora` N(0, 1). **What now works:** - LoRA is sized from the submission (`max_loras=2`, `max_lora_rank=8`). Model loading takes 6.06 GiB/GPU, the KV cache is 27,696 tokens, and the server starts. - `/v1/models` lists both adapters, and harness requests are routed to the adapter. - With `VLLM_LOGGING_LEVEL=DEBUG`, activating `loud_lora` logs `Successfully loaded LoRA weights for module language_model.model.layers.0.self_attn.qkv_proj` and `...o_proj`, and `No LoRA weights found ..., skipping` for every other module. There are no `self_decoder` lines any more, so the reset-after-set described in this thread is gone. **What's still broken:** at temperature 0 with thinking off, the base model, `test_lora` and `loud_lora` all answer "List the first ten prime numbers" with the identical `2, 3, 5, 7, 11, 13, 17, 19, 23, 29`, and their per-token logprobs agree within 1e-6. It's the same with `--enforce-eager` (no CUDA graphs): within 7e-7. With `lora_B ~ N(0, 1)` on layer 0, a working LoRA path should change the output completely, so the weights seem to be set but not used in the forward pass. Can you reproduce this on your side, and does the scorer run the same build? Happy to share the notebook.
- **Abdul Muiz** (CONTRIBUTOR, 2026-09-29): Following up with a reproduction on the current Wheelhouse, in case it helps. **Setup:** Kaggle notebook, GPU L4 x4, Internet off · Wheelhouse dataset version [N] (vLLM 0.19.1) · gemma-4-31b-it-qat-w4a16-ct v2 · adapter = the `sample_submission/adapters/[main_lora]` adapter with its `lora_B` weights replaced by N(0, 1) noise, so any working LoRA path should visibly change the output. **1. Through `adk_submission.VllmServer`** (`enable_lora=True, max_loras=8, max_lora_rank=128`, adapter passed via `discover_adapters` → `adapter_manifest`): `/v1/models` lists only the base model, no LoRA entry. With `VLLM_ALLOW_RUNTIME_LORA_UPDATING=True` set before startup, `POST /v1/load_lora_adapter` returns 404. **2. Directly in vLLM, bypassing the server:** ```python llm = LLM(model=MODEL_PATH, tensor_parallel_size=4, max_model_len=4096,           enable_lora=True, max_loras=1, max_lora_rank=128) sp = SamplingParams(temperature=0, max_tokens=40, logprobs=3) base = llm.chat(PROMPT, sp) lora = llm.chat(PROMPT, sp, lora_request=LoRARequest("loud_lora", 1, ADAPTER_PATH)) ``` Base and LoRA outputs are identical: same text ("2, 3, 5, 7, 11, 13, 17, 19, 23, 29") and same logprobs. vLLM does handle the request (it logs its LoRA-tokenizer warning), so the adapter seems to load but have no effect. Caveat: I only randomised `lora_B`. If the sample adapter's `lora_A` is all zeros, that alone would explain it. I'll re-run with both A and B randomised and post the result. Two questions: 1. Is the zeroing fix meant to be in the current Wheelhouse, or only on the scorer? 2. Should the harness server list the adapter in `/v1/models` when it's in `adapter_manifest`? Thanks!
  - **Ryan Holbrook** (STAFF, 2026-09-30): 1. The zeroing fix landed in v23 of the wheelhouse dataset (now on v25). You might check that your notebook has the most recent version. 2. Yes, it should. `discover_adapters` expects the submission root, so make sure you're passing that and not the adapter directory.
- **Ryan Holbrook** (STAFF, 2026-09-26): Thanks for the report. I will address.
  - **Ayush Thakur** (MASTER, 2026-09-30): Is there an update on this @ryanholbrook? Appreciate all the help but I think this is a serious bug for anyone attempting to use adapters.
    - **Ryan Holbrook** (STAFF, 2026-09-30): It should be fixed in the most recent wheelhouse version, but please let me know if it seems otherwise.


## [743308] VRAM to run Gemma locally
_1v · 2 replies · 2026-09-25 · by Slawek Biel (MASTER)_
- **JohnParkerson** (CONTRIBUTOR, 2026-09-26): Depends. Sometimes you can do some RAM offloading. But for 24g, post training is off the table.
- **Joseph Adamski** (EXPERT, 2026-09-25): I'm only figuring things out myself right now, but my 1 day tests are: On Mac: 26-29 for one agent task at the full 32k context. Local but Kaggle style (4 tasks in parallel) - 70-76 GB.


## [743213] Official sample_submission scores FAILED — are submitted adapters meant to be registered as named LoRA modules?
_4v · 14 replies · 2026-09-25 · by Violet Notes (CONTRIBUTOR)_
- **Ryan Holbrook** (STAFF, 2026-09-25, 3v): Hi @dominicjamil, I have a fix incoming. Will try to post a demo notebook later today.
  - **SmitBailwal** (CONTRIBUTOR, 2026-09-25): Confirming this is still happening as of just now (2026-09-26). I submitted the sample_submission/ bundle completely unmodified (byte-for-byte copy, adapters/main_lora and adapters/tool_lora included, no edits at all) and it also failed with the generic Kaggle Error, same as @dominicjamil reported ~8 hours ago. I also tried several of our own bundles beforehand (no adapters, various tool/sub-agent configurations, with and without eval_config.yaml) and every single one failed identically before this test, so it does not look specific to adapters or to any particular bundle structure on our end. Wanted to flag that the fix does not appear to be live yet, in case that's useful. Happy to share exact repro steps if it helps.
    - **Ryan Holbrook** (STAFF, 2026-09-25): I'll check again. There might have been a data bundle that didn't catch the update. It's working in the Getting Started notebook, at least.
    - **Varun Ambadi** (CONTRIBUTOR, 2026-09-26): Are you referring to this notebook? https://www.kaggle.com/code/ryanholbrook/getting-started-gemma-4-developer-agent/notebook because I downloaded and submitted the submission.zip file to the leaderboard 2hrs ago and it crashed with this error just now: ![](https://www.googleapis.com/download/storage/v1/b/kaggle-forum-message-attachments/o/inbox%2F31268718%2Fb53344e9ed5ab42942b31fbe8ff68922%2FScreenshot%202026-09-26%20165754.png?generation=1790422130716964&alt=media)
- **Saltice** (CONTRIBUTOR, 2026-09-26, 1v): Adding another one to the list: submission 56573423 (submitted today at 07:47 UTC, plain YAML bundle, no adapters) also failed with "Your notebook has requested more CPU, GPU or TPU resources than are available." Ran for around 2 hours. @ryanholbrook could our team's daily slot also be restored once the platform fix is deployed? Thanks!
  - **Ryan Holbrook** (STAFF, 2026-09-26): Thanks for the report. I think I've resolved this one, but please let me know.
- **Carson Rodrigues** (CONTRIBUTOR, 2026-09-26, 1v): Same resource error here: submission 56563379 (2026-09-26 00:01 UTC, plain YAML bundle, no adapters) completed with no score, error_description "Your notebook has requested more CPU, GPU or TPU resources than are available." Our previous submission from the same pipeline scored 0.10. @ryanholbrook, could the slot be restored for submissions that failed with this platform-side error? One note for anyone testing adapters locally: the PyPI vllm 0.19.1 wheel still fails at startup with "Gemma4ForConditionalGeneration does not support LoRA yet" (we reproduced this on 2x H100 with the competition checkpoint and the sample main_lora). Only the patched vllm 0.19.1 in metric/gemma-4-developer-agent-wheelhouse adds SupportsLoRA, so local LoRA tests must install that exact wheel. With the patched wheel, see the separate report in 743508 that adapters load but are reset to zero.
- **Alperen ÖZ** (CONTRIBUTOR, 2026-09-26, 1v): Same here. Submission 56563939 (2026-09-26 00:08 UTC, plain YAML bundle, no adapters) completed with no score; error_description: "Your notebook has requested more CPU, GPU or TPU resources than are available." My previous bundle from the same pipeline (differing only in the thinking settings in sampling.yaml and timeout_seconds in eval_config.yaml) scored 0.13 the day before, so this looks platform-side. The failed run still used the daily submission slot. @ryanholbrook, could slots be restored for submissions that failed with this resource error? Thanks!
- **Whisper Last** (CONTRIBUTOR, 2026-09-26, 2v): Same failure here, but a different error text. Submission 56565084 (2026-09-26 00:53 UTC; a plain YAML bundle, no adapters) completed with no score and the message "Your notebook has requested more CPU, GPU or TPU resources than are available." It still used the daily allowance: resubmitting the identical zip is rejected with "Your team has used its daily Submission allowance (1) today". The same bundle structure (only the prompt text and max_turns differ) scored normally the day before, and my Kaggle GPU quota is untouched. @ryanholbrook, could the slot be restored when a submission fails on this platform-side resource error? Separately, once the server starts with the patched vLLM, LoRA adapters are silently wiped (no effect on outputs). I opened a separate topic with the cause and a repro: https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/743508
  - **omallo** (EXPERT, 2026-09-26, 3v): I got the same error "Your notebook has requested more CPU, GPU or TPU resources than are available." this morning. If possible, I would also be happy to get my slot back in case that's an error on Kaggle side.
  - **Tom D.** (CONTRIBUTOR, 2026-09-26): I got the same error today; the notebook stopped after 4 hours... I assume it's happening to everyone, right?
- **Durlabh_Jha** (CONTRIBUTOR, 2026-10-05): i am getting competition submission failed error again and again.why?
- **mahmoud al-ghraibeh** (CONTRIBUTOR, 2026-09-26): Same resource error here. Submission 56566212 (2026-09-26 01:49 UTC): a plain YAML bundle, no adapters and no LoRA, one model (gemma-4-31b-it-qat-w4a16-ct). It completed with no score, and the error_description was "Your notebook has requested more CPU, GPU or TPU resources than are available." Earlier bundles from the same pipeline, with the same structure, were scored normally. The bundle passes validate_directory and compile_submission locally. It still used the daily submission slot. Thanks for looking into it, @ryanholbrook. I'll resubmit the same bundle when the next slot opens and report back here. Could the slot be restored for submissions that failed with this error before the fix?
- **AjitDaGeniusGuy** (CONTRIBUTOR, 2026-09-26): Same here: submission 56571006 (2026-09-26 06:11 UTC, a plain YAML bundle with no adapters, ~3 KB zip) completed with no score and the message "Your notebook has requested more CPU, GPU or TPU resources than are available." (UI: "Notebook Exceeded Allowed Compute"). @ryanholbrook, if slots are being restored for this platform-side error, we'd be grateful for ours too. Thanks!


## [743162] What happens when a submission reaches the 12-hour limit?
_undefinedv · 2 replies · 2026-09-25 · by Whisper Last (CONTRIBUTOR)_
- **yug deshmukh** (CONTRIBUTOR, 2026-10-05): how many submissions are allowed in total and is there a daily limit?
- **Rahul Rathnavel K** (CONTRIBUTOR, 2026-09-25): @whisperlast https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/743063#3527819 Kaggle staff answered your questions nearly in this thread so check it out 🙋


## [743140] What Results Did You Get with Representative Submissions?
_12v · 6 replies · 2026-09-25 · by ISAKA Tsuyoshi (MASTER)_
- **Varun Ambadi** (CONTRIBUTOR, 2026-10-03, 1v): I submitted the sample_submission given in the competition data to the leaderboard today, it gave a score of 0.01
- **RB** (MASTER, 2026-09-28, 1v): Are the results deterministic -  I see `"temperature": 0.2` which could have some variation.  Not sure what else could cause non deterministic results
- **Violet Notes** (CONTRIBUTOR, 2026-09-25, 2v): Answering your last question: the **official `sample_submission`, submitted byte-for-byte as-is** (submission `56539111`, 2026-09-25 03:46 UTC) → **FAILED, no score**. Only message: `Your notebook hit an unhandled error while rerunning your code.` It still contains both `adapters/main_lora` and `adapters/tool_lora`, so my current suspicion is the adapter path. What I mean by that: `adapter: <name>` never goes through local PEFT loading — in `swegemma/models/registry.py` (`resolve_swegemma_adapter`, and `_make_adapter_model` inside `setup_gemma_model_registry`) it rewrites the agent's model into a LiteLLM id of `openai/<adapter-name>`, i.e. the run asks the inference endpoint to serve a LoRA **already registered under that name** (vLLM `--lora-modules <name>=<path>`). For this package the compiled root agent's model string is literally `openai/main_lora`, and `swegemma` itself never starts the server, so that registration lives entirely on the scoring side. I verified locally with the pinned wheels (`google-adk 1.36.1`, `adk-submission 0.2.11`, `swegemma 0.2.7`) that the package compiles clean, that `discover_adapters()` returns both names, and that all 9 tools register unconditionally — so it is not a YAML/assembly bug and not the empty graph/embedding files. This is a hypothesis about the failure, not a confirmed diagnosis. Worth adding, because it changes how useful your two numbers are: I read the packaging cells of both notebooks — `nursrijan`'s starter-kit bundle writes `configs/ prompts/ sub_agents/ agent.yaml`, and `romanrozen`'s bundle likewise contains no `adapters/` (LoRA appears there only in a validator check and in a roadmap line saying "LoRA adapter, *if the rules allow*"). So neither the 0.05 nor the 0.12 exercises the adapter path, and as far as I can tell **no public submission has**. That is consistent with the failure above being LoRA-related rather than a bug in my packaging. Next step: same official package with `adapters/` and the two `adapter:` lines removed, nothing else touched. If it scores, the adapter path is the trigger; if it fails the same way, it isn't. I'll report whichever happens.
- **Geremie Yeo** (GRANDMASTER, 2026-09-25, 1v): direct fork of https://www.kaggle.com/code/romanrozen/gemma-eda-baseline-for-a-start-lb-top-1  LB: 0.08 Scoring Time: 14.5 hours GPU: 4x L4
- **TwangyGarlic449** (CONTRIBUTOR, 2026-09-25, 1v): I have a bare bones submission that got 0.08 https://www.kaggle.com/code/twangygarlic449/gemma-super-basic
- **Rahul Rathnavel K** (CONTRIBUTOR, 2026-09-25, 1v): GEMMA: EDA, Baseline for a start | LB TOP 1 @isakatsuyoshi as it earned ,stated score 0.12  So no need to test it using your submission 🙋


## [743063] Scoring-run questions: task concurrency, eval_config keys, and the 12 h limit 
_7v · 9 replies · 2026-09-24 · by htn (CONTRIBUTOR)_
- **Anjali Narendra** (CONTRIBUTOR, 2026-10-01, 1v): @ryanholbrook do we have control on adaptive budget like out of 12 hours, i wnat 1 task to take 8 minutes, otehr to take 4 minte. This adaptive control in our hand extremely crucial or do you have your own time. Please answer this as soon as possible.
- **Ryan Holbrook** (STAFF, 2026-09-24, 6v): 1. Sequentially. 2. The scorer reads those, and only those, four fields. The default is no limit. 3. Currently, hitting the 12-hour limit will error, but I'm planning on a fix that will score unfinished tasks as 0. You may want to set `max_time_minutes` to something moderate as a failsafe.
  - **Oleksii Zhukov** (MASTER, 2026-09-28, 1v): Hi @ryanholbrook , a follow-up on this: >Currently, hitting the 12-hour limit will error, but I'm planning on a fix that will score unfinished tasks as 0. Is this fix live yet? I'd also like to raise a side effect that concerns me. Right now, going over 12 hours errors the whole submission, and I've hit that couple days ago. So every team has to fit all ~120 tasks into the limit. And part of my research in this competition so far has been about this optimization. With unfinished tasks scored as 0, a submission could instead spend most of the 12 hours on say the first 30-40 tasks and never start the rest. The tasks are clearly hard for the model, so a lot more time per task might solve more of those early tasks than a run that gives every task an equal share. - Is "solve as many tasks as possible within 12 hours, however the time is split" the intended goal, or should a good submission attempt every task? - Do tasks run in the same order every time, and are public and private tasks mixed through that order? If the public tasks come first, a submission that only reaches the early tasks could look strong on the public leaderboard and then collapse on the private one. - If this isn't intended, would you consider a required per-task time cap, or some other way to reward attempting every task? For example, instead of giving 0 to unattempted tasks they receive some negative score.
    - **Ayush Thakur** (MASTER, 2026-10-05): this is a valid argument but even if there is a situation where one decided to spend time on fewer tasks and let rest go to zero, the winning chances are lower in that case.
  - **Gholamali Aminian** (CONTRIBUTOR, 2026-09-29): hi @ryanholbrook, do you have any update on scoring unfinished tasks as 0?
  - **Aditya Sreedhar** (CONTRIBUTOR, 2026-09-29): Hey @ryanholbrook  Scoring unfinished tasks as 0 and accepting the submission would be a great fix! Please do provide an update
  - **Varun Ambadi** (CONTRIBUTOR, 2026-10-03): > 2. The scorer reads those, and only those, four fields. The default is no limit. > 3. Currently, hitting the 12-hour limit will error, but I'm planning on a fix that will score unfinished tasks as 0. You may want to set `max_time_minutes` to something moderate as a failsafe. I have made a couple of submissions for which the time taken to evaluate crossed the 12h limit and still scored successfully(IDs 56667603 and 56701670). The submission I made yesterday, however, ended in an error after crossing 12hrs. Can you fix this bug?
  - **E84111201_曾士朋** (CONTRIBUTOR, 2026-10-04): Hi @ryanholbrook , following up on this thread, since several of us are planning our time budgets around the 12-hour limit: 1. Has the change to score unfinished tasks as 0, rather than erroring the entire submission, been deployed? If so, from what date or scorer version does it apply? If not, is it still planned? 2. A participant reported two submissions that ran past 12 hours and still received scores, and another that errored after 12 hours. Is that expected under the current system? Could differences in how elapsed time is measured or the submissions are processed explain these outcomes? 3. Are hidden tasks run in the same order for every submission? Are public- and private-leaderboard tasks interleaved or grouped? Until we hear back, we'll plan for the entire run to finish within 12 hours and attempt every task. Thanks!
    - **Ryan Holbrook** (STAFF, 2026-10-07): I'm reconsidering this request. The trouble is that we run both the public and the private tasks during the same 12 hour evaluation, and it's not clear to me yet how to support assigning 0 to unfinished tasks in a way that's fair and consistent.


## [742911] Two data issues: half the graph/embedding files download empty, and the graphs contain no async functions
_8v · 6 replies · 2026-09-24 · by Jason Wold (CONTRIBUTOR)_
- **Ryan Holbrook** (STAFF, 2026-09-24): Hi @jasonwold, Thanks for the report. We will investigate and get back to you.
  - **wsc-MISX** (MASTER, 2026-09-26): Has this issue been fixed now? Do we need to re-download the dataset? Thanks!
    - **Ryan Holbrook** (STAFF, 2026-09-26): The embeddings are no longer empty; that has been fixed. The missing `async` functions are still missing. I don't have an ETA on that yet.
    - **Jason Wold** (CONTRIBUTOR, 2026-10-07): Thanks @ryanholbrook for the quick fix on the embeddings, and for confirming the async status. Two things still open, in case they're useful to others: 1. Were the 129 empty graph files fixed along with the embeddings, or only the embeddings? Anyone running swegemma locally needs both, since the code intelligence tools are only enabled when the graph and embedding files exceed 100 bytes. 2. Does the hidden test data mounted during scoring carry the same empty files? If it did before the fix, some scored runs may have had the graph tools withheld. For anyone weighing the async gap: in 16 of the 121 training tasks whose reference fix lands in function or class bodies, at least one changed function is async and absent from the graph (15 fastapi, 1 httpx). Agents leaning on the graph tools for those tasks will need a text-search fallback.
- **Oleksii Zhukov** (MASTER, 2026-09-24): Thanks @jasonwold , I think I have answers to 2 of your questions. I am still verifying some things with my submission that I've pushed recently. In the meantime: >Does the scoring environment use real hard links, so the empty-file issue only affects the public download? It's not only the download. My notebook run showed Kaggle's own mounted copy has the same 129 + 129 empty files. For local runs I replaced each empty file with a hard link to its group's readable copy rather than a copy, which restores the documented layout without extra disk. Whether the scoring environment with the hidden test set is affected is still a question for the hosts. > Are the embedding archives keyed to the same node set, so search_similar_code also can't surface async code? Yes. For all 127 commits, the embedding archive's keys are exactly the graph's node IDs, no more and no less. So `search_similar_code` cannot surface async code either.
  - **Jason Wold** (CONTRIBUTOR, 2026-10-07): Thanks @zhukovoleksiy, that's a careful pair of checks. Confirming the empty files exist in Kaggle's own mounted copy settles that it wasn't a download artifact, and the embedding-key result means all three graph tools share the async gap, not just the two graph traversal tools. The hard-link repair is a nicer fix than copying, too.
