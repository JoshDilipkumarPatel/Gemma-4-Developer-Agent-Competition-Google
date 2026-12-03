# Cell 102 - THE COUNCIL: three independent proposers, one consensus edit.
#
# WHAT IT CHANGES
#
#   before   locate -> edit             -> verify
#   after    locate -> council -> apply -> verify
#
#            council is a ParallelAgent:
#              proposer_a  no tools, seed 101
#              proposer_b  no tools, seed 202
#              proposer_c  no tools, seed 303
#
# The proposers have NO tools, so they cannot touch the workspace and cannot spend tool
# calls - they only reason and emit OLD/NEW lines. apply reads all three, takes the
# agreement, and makes the single edit.
#
# WHY IT IS AFFORDABLE
#
# One vLLM instance, tensor_parallel_size=4 (README 3.1). Parallel requests are served by
# continuous batching, so three 768-token generations cost roughly max(768) of wall time,
# not 3 x 768. Budget: locate 1024 + council 768 + apply 1024 + verify 0 ~ 141 s in 270 s.
#
# WHY THE BRANCHES CANNOT ACT
#
# One workspace, one max_tool_calls, one max_turns - all session-global. Three branches that
# each edited the same file would corrupt the diff and triple the call spend. So they
# propose, and exactly one agent applies.
#
# SET USE_COUNCIL = False to go straight back to the sequential design. The switch only
# rewrites agent.yaml; the council files stay on disk, unused.
import hashlib
import pathlib

USE_COUNCIL = True

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
assert AGENT_DIR.is_dir(), 'no submission - run Cell 101 first'

COUNCIL_AGENT = """name: swe_baseline_agent
agent_class: SequentialAgent
description: Locate, vote on the fix, apply the consensus, verify and submit.
sub_agents:
  - config_path: sub_agents/locate.yaml
  - config_path: sub_agents/council.yaml
  - config_path: sub_agents/apply.yaml
  - config_path: sub_agents/verify.yaml
"""
SEQUENTIAL_AGENT = """name: swe_baseline_agent
agent_class: SequentialAgent
description: Locate the file and its source, edit it, then run one targeted test and submit.
sub_agents:
  - config_path: sub_agents/locate.yaml
  - config_path: sub_agents/edit.yaml
  - config_path: sub_agents/verify.yaml
"""

COUNCIL = {}

COUNCIL["configs/sampling-propose-a.yaml"] = """temperature: 0.3
top_p: 0.95
top_k: 64
seed: 101
max_output_tokens: 4096
thinking_config:
  thinking_budget: 768
  include_thoughts: true
"""

COUNCIL["configs/sampling-propose-b.yaml"] = """temperature: 0.3
top_p: 0.95
top_k: 64
seed: 202
max_output_tokens: 4096
thinking_config:
  thinking_budget: 768
  include_thoughts: true
"""

COUNCIL["configs/sampling-propose-c.yaml"] = """temperature: 0.3
top_p: 0.95
top_k: 64
seed: 303
max_output_tokens: 4096
thinking_config:
  thinking_budget: 768
  include_thoughts: true
"""

COUNCIL["prompts/apply.md"] = """Three independent proposers examined the same defect. Apply the consensus.

The task is: {problem_description}

The code, as located:
{locate_report}

## Proposal A
{proposal_a}

## Proposal B
{proposal_b}

## Proposal C
{proposal_c}

## What to do

1. Compare the three. Where two or more agree on the same change, that is the consensus.
2. If all three differ, choose the one whose DEFECT sentence best matches the issue, and say
   in one line which you chose and why.
3. Apply it with `edit_file`. Use the OLD lines as `old_string` and the NEW lines as
   `new_string`. `edit_file` matches fuzzily (exact, then whitespace-insensitive, then
   regex-tolerant around ( ) : [ ] { } > = <), so you do not need a byte-exact old_string -
   ATTEMPT THE EDIT even if you are unsure.
4. If the chosen OLD lines do not match, use run_command ONCE:
       grep -n -A 12 -B 2 "<a distinctive word from the OLD lines>" path/to/file.py
   and correct old_string from that output.

## Rules

- Edit exactly ONE library file. **Never touch tests**: nothing under tests/, no test_*.py,
  no *_test.py, no pytest.ini, no conftest.py.
- No refactor, no reformat, no rename. Preserve interfaces.
- Apply the edit by your THIRD tool call. The harness grades the working tree as it stands,
  so an imperfect edit that is applied scores and a perfect understanding that never edits
  scores zero.
- Do NOT submit. The next stage does that.
"""

COUNCIL["prompts/propose.md"] = """You are one of THREE independent proposers working on the same defect. You cannot run
anything: no tools, no files. Reason from the code you are given and output a proposal.

The task is: {problem_description}

The code, as located:
{locate_report}

## What to do

1. State the defect in one sentence: what the issue says SHOULD happen, what this code DOES
   now, and where exactly the difference is.
2. Give the single smallest change that removes that difference. The median fix in this
   benchmark is 12 lines in one file, and it is nearly always one of:

       a condition slightly too wide or too narrow    (and any(x), or hasattr(fp, 'read'))
       a slice or index off by one                   ([1:] vs [:])
       a default or flag that is not passed          (markup=True, pad=True)
       a guard for a case the code forgot            (the issue names that case)

   It is almost never a new function, a refactor, or a redesign.
3. Output the change EXACTLY in this form and nothing else after it:

       DEFECT: <one sentence>
       OLD:
       <the exact existing lines to replace, copied verbatim>
       NEW:
       <the replacement lines>

Do not describe the change in prose. Give the lines. If the code you were given is not
enough to be certain, still commit to your best proposal - you are one vote of three, and an
empty vote is worthless.
"""

COUNCIL["sub_agents/apply.yaml"] = """name: apply_agent
description: Reads the three proposals, takes the consensus, applies it.
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include ../prompts/apply.md
output_key: edit_report
disallow_transfer_to_parent: true
disallow_transfer_to_peers: true
tools:
  - run_command
  - edit_file
generate_content_config: !include ../configs/sampling-edit.yaml
"""

COUNCIL["sub_agents/council.yaml"] = """name: edit_council
description: Three parallel proposers. They cannot act, only propose.
agent_class: ParallelAgent
sub_agents:
  - config_path: proposer_a.yaml
  - config_path: proposer_b.yaml
  - config_path: proposer_c.yaml
"""

COUNCIL["sub_agents/proposer_a.yaml"] = """name: proposer_a
description: One independent proposal for the fix. No tools, no file access.
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include ../prompts/propose.md
output_key: proposal_a
disallow_transfer_to_parent: true
disallow_transfer_to_peers: true
generate_content_config: !include ../configs/sampling-propose-a.yaml
"""

COUNCIL["sub_agents/proposer_b.yaml"] = """name: proposer_b
description: One independent proposal for the fix. No tools, no file access.
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include ../prompts/propose.md
output_key: proposal_b
disallow_transfer_to_parent: true
disallow_transfer_to_peers: true
generate_content_config: !include ../configs/sampling-propose-b.yaml
"""

COUNCIL["sub_agents/proposer_c.yaml"] = """name: proposer_c
description: One independent proposal for the fix. No tools, no file access.
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include ../prompts/propose.md
output_key: proposal_c
disallow_transfer_to_parent: true
disallow_transfer_to_peers: true
generate_content_config: !include ../configs/sampling-propose-c.yaml
"""

EXPECTED = {
    "configs/sampling-propose-a.yaml": "0a21f9fe5c493ad2abce5ba049f750b1f4ca874a850e4273022e4e195b20e3a9",
    "configs/sampling-propose-b.yaml": "1f47f659b3f257f079d3053e84baee5c02dc8be86569978caf3792be1787fe71",
    "configs/sampling-propose-c.yaml": "3892c4c219f59254aeab1969c0f2a817fcece7a9e513a4cdd9188f83f8724e0d",
    "prompts/apply.md": "c012adc551b1ae007d10c7f7e3c7fa0be7b15b53f1dd330c5d183d0767c13795",
    "prompts/propose.md": "24aa838aef8496ff0e6285bf4668ffac82b50623d548478fa031de9d60bca3a1",
    "sub_agents/apply.yaml": "6949894a2d327afcf06335bb9c41cc45bb3ba28b29899fa562ce322983ec19a0",
    "sub_agents/council.yaml": "854c6e088230fd33ff75d3d94f30388f50111d2be0c7f490b4f4358faa4c94f1",
    "sub_agents/proposer_a.yaml": "531ea6cfa0f428fbe61c2214567448c9b9c8e7396ffc9179c030cecff2ef734a",
    "sub_agents/proposer_b.yaml": "d653d77d6e42959bdb8d60676315acb11c2eac90d35e1bf0522baeca4542cf42",
    "sub_agents/proposer_c.yaml": "d4f5c885f16f4a66610eb4a81e3f886f3f677b955aaed80a428dad98933fbe84",
}

print('=' * 74)
print('USE_COUNCIL =', USE_COUNCIL)
print('=' * 74)
bad = []
for rel, text in sorted(COUNCIL.items()):
    path = AGENT_DIR / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode('utf-8'))
    ok = hashlib.sha256(path.read_bytes()).hexdigest() == EXPECTED[rel]
    if not ok:
        bad.append(rel)
    print('  %-38s %6d bytes  %s' % (rel, len(path.read_bytes()),
                                      'ok' if ok else 'MISMATCH'))
if bad:
    raise SystemExit('these did not match: %s' % bad)

# agent.yaml is the only switch. Nothing else changes.
chosen = COUNCIL_AGENT if USE_COUNCIL else SEQUENTIAL_AGENT
(AGENT_DIR / 'agent.yaml').write_bytes((chosen + chr(10)).encode('utf-8'))

print()
print('=' * 74)
print('  agent.yaml now runs:')
for line in chosen.splitlines():
    if line.strip().startswith('- config_path:'):
        print('     ' + line.strip()[2:])
print()
stages = [l.strip() for l in chosen.splitlines() if l.strip().startswith('- config_path:')]
if USE_COUNCIL:
    print('RESULT: PASS - the council is live. %d stages.' % len(stages))
    print('  The three proposers spend NO tool calls; only apply and verify do.')
    print('  To compare, set USE_COUNCIL = False, run this cell again, then run a panel.')
else:
    print('RESULT: PASS - the sequential pipeline is live. %d stages.' % len(stages))
print('=' * 74)