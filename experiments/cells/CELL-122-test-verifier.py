# Cell 122 - GIVE THE EDIT STAGE A TEST IT CAN RUN. The blind-patch fix.
#
# THE MEASUREMENT. In G19, 25 of 30 tasks were edited and 12 patches landed in the correct
# file. Eight of those twelve had the right file, the right function, and a patch that
# failed the test the agent was graded on. rich_3052 wrote 2,965 bytes - a complete
# case_sensitive implementation across signature, attribute, four overloads and
# check_choice - and still failed, because Prompt.ask() returned the user input instead of
# the canonical choice from self.choices.
#
# THE CAUSE IS OUR PROMPT, NOT THE MODEL. Read what Cell 121 wrote:
#
#     Check the file parses:
#         python3 -S -m py_compile PATH
#     If it parses, answer in one sentence and make no tool call.
#
# The only verification the edit stage was given is a syntax check. It never ran the test.
# It submitted blind, by instruction. And no prompt in eighteen arms ever told it to run
# one - the original 423-byte prompt had no test instruction at all, and the 2,401-byte one
# that grew from it said the moment your check returns exit 0 without ever naming a check.
#
# WHY A SKILL AND NOT ANOTHER SENTENCE. Localisation is 28/28 because repo-scout is a
# SCRIPT: it always runs, it costs no model tokens, and it cannot forget. The edit stage
# has been asked in prose to verify and has never done it. A script makes running the test
# deterministic rather than a choice the model can skip - and it returns the assertion
# message, which is the one thing reading a diff can never provide.
#
# WHAT IT CLOSES. The loop SOTA architectures use and we never had:
#
#     edit -> run the test that covers the file -> read the assertion -> fix once -> submit
#
# In G19 that loop did not exist. The verifier installs it in one call.
import base64
import pathlib
import zlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
SKILL_DIR = AGENT_DIR / "skills" / "patch-verifier"
EDIT_YAML = AGENT_DIR / "sub_agents" / "edit.yaml"
EDIT_MD = AGENT_DIR / "prompts" / "edit.md"

PAYLOAD_VERIFY = (
    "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"
)

PAYLOAD_SKILL = (
    "eNqFVMtu2zAQvBvwPyyQgy+2cujNN7d10BSBXfiRNiiKmhFXEhGKFEgqsv6+u6TUJE3Q+GBL9D6GMzu7WCymEyNq"
    "XEIjQl4tHtGpQqGbTiT63KkmKGuW8MnWjdIIAvJKmBIlFPQ6p28jIVQIAX2gBxEgt1TDgwpzEPSna00654gMjp6K"
    "FAEdIIX1gJID77GwDrma8pUy5RyCBY8YSzsUGoT36BgL1Oi9KBGU8QGFBFtA2dIZpUFXIWW4mBbvA511Dz6DHYbW"
    "GQ9f99sNdCpUdJNvq/1+Dler6xuwDnbHzWa9g+NmdUsnq483ayCAUuUhXoMr4lnQWyGUbgmsVgaz6WTBDF68Ym86"
    "ueXnnvokIFygE338LZ2QhLJTWi+Jr0Qt//EfcqeT99nlthcX8L1CwwS2HvlkFenubQuVeMTIOLUQ4G3rchx6cbFB"
    "BY5MSmRwqBQ18xGFNbrnKxASCw/Gdn/ppgw3YAeiqBWaI0fmhWRpuIJURQG5MMYyYK1jK4Y/nQjzTGKm2MOCb2fG"
    "3DhglDte8gv1f7rjLvKAkEY2g+tA81EwU//SCoWzNZQqLDkP6NP0obLmw5DrL6OIfdb0HLB1wPaIZWI6nhutchV0"
    "/34BcCqvLhtqSJhSvSgP6aUCzXWcST7lsWSyHXIX1NJDLQLJFnss4OR7E8T5t304ES2F0OSiGoXxT7ikRQ9MbCOc"
    "xwyu1DlNRqFcHA2qwhz6n7+yhqmWb5V6qQHKl3kSA51yXoyNSr92Jg0u+YnMUjcamaHTagxZO2fdEtbnBnMewtnd"
    "bA4lgZ71s1P2nB+SVtrk1LQDfKvDQAYbl0H4YJsM7nj4nps9xrCtOcbxijgNwONcsJx+8PMA41Holij7lCY4TbOV"
    "JLpl+KSfbHNMbMbQOaebwXzj0JE/KKgmByUEmy0c1vsDXG2Pm88MZTR6Yh/u28B68bqDYW94siB5VBEAFjBaMNba"
    "320Oqx+w3u22uyhbFJc6x7F4G44ohUpu2RomsBGKql4XKQZzO6wPH2gNJcvNB9/HbeDb+5qmtONbj8uDyv0Bbg4S"
    "rA=="
)



EDIT_MD_TEXT = chr(10).join([
    "# Fix the file you were given",
    "",
    "{problem_description}",
    "",
    "{locate_report}",
    "",
    "Edit the library file named in the report. Make the change the issue describes.",
    "",
    "## Before you write: read the test",
    "",
    "The test that grades this task is already in the repository, and it states the exact",
    "expected behaviour - the return value, the exception, the edge cases:",
    "",
    "    grep -rn 'def test_' tests/ | head -40",
    "",
    "Find the test for the function you are about to change and read it. Match what it",
    "asserts. You may read tests; you may not modify them.",
    "",
    "## The bar",
    "",
    "Your change must make the reported behaviour correct AND leave the tests that",
    "already exist around this file passing. Those tests are graded. If your change",
    "renames a function, alters a signature or default, or removes a name that was",
    "already there, something else breaks - and that is a failure, not a trade-off.",
    "",
    "## Write the change",
    "",
    "- Read start_line to end_line. If the change depends on the line above or below it,",
    "  read that too.",
    "- Use edit_file with a small unique old_string.",
    "- Do not create a file.",
    "- Never create, modify, or delete anything under tests/, any test_*.py, any *_test.py,",
    "  pytest.ini, or conftest.py.",
    "",
    "## Verify: run the test, do not guess",
    "",
    "Call load_skill for the patch-verifier skill, then run its script:",
    "",
    "    run_skill_script    file_path: scripts/verify.py",
    "",
    "It compiles your change, finds the test that covers the file, and runs it. It returns",
    "JSON. The field that matters is the detail of the first failing test - the actual",
    "assertion message.",
    "",
    "That message is the one thing you cannot get from reading a diff. It names the value",
    "the test expected. If it reports that the expected value is Y but the received value",
    "is y, your patch returns the wrong thing - change your code to return what the test",
    "expects.",
    "",
    "Then run the verifier once more. One repair.",
    "",
    "## How to end",
    "",
    "- PASS - the test is green. Answer in one sentence with no tool call.",
    "- FAIL after one repair - you have done what you can. Answer in one sentence with no",
    "  tool call.",
    "- NO TEST FOUND, or the runner is broken - the file parses, so submit what you have.",
    "",
    "Ending is a reply with no tool call, not a plan to stop. Do not submit - that is the",
    "critic job.",
    "",
])

EDIT_YAML_TEXT = chr(10).join([
    "name: edit_agent",
    "description: Reads the test, applies a minimal patch, and verifies it by running that test.",
    "model: gemma-4-31b-it-qat-w4a16-ct",
    "instruction: !include ../prompts/edit.md",
    "output_key: edit_report",
    # Cell 102 sets this and would otherwise be undone here. The issue and the
    # locate report are interpolated from session state, so the stage loses the
    # conversation but keeps the two things it actually needs - and starts each
    # task well under the 14,336-token compaction threshold.
    'include_contents: "none"',
    "disallow_transfer_to_parent: true",
    "disallow_transfer_to_peers: true",
    "tools:",
    "  - run_command",
    "  - read_file",
    "  - edit_file",
    "  - get_status",
    "skills:",
    "  - skills/patch-verifier",
    "generate_content_config: !include ../configs/sampling.yaml",
    "",
])


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("the verifier: let the edit stage run the test it is graded on")
    print("=" * 78)
    if not (AGENT_DIR / "agent.yaml").is_file():
        raise SystemExit("run Cell 44e first - submission/ is incomplete")
    before = EDIT_MD.read_text(encoding="utf-8") if EDIT_MD.is_file() else ""
    print("  edit.md before : %d chars" % len(before))
    print("  it runs a test? :", "run the test" in before.lower())
    if "patch-verifier" in before:
        print()
        print("  ALREADY APPLIED - edit.md already calls the verifier.")
        print("=" * 78)
        return
    raw_skill = zlib.decompress(base64.b64decode(PAYLOAD_SKILL))
    if not raw_skill.startswith(b"---"):
        raise SystemExit(
            "SKILL.md has no YAML frontmatter - the harness will refuse to load it"
        )
    verify_src = zlib.decompress(base64.b64decode(PAYLOAD_VERIFY))
    skill_src = zlib.decompress(base64.b64decode(PAYLOAD_SKILL))
    print("  payloads decode:", len(verify_src), "and", len(skill_src), "bytes")
    checks = {
        "verify.py decodes": verify_src.startswith(b"#!/usr/bin/env python3"),
        "verify.py runs pytest": b"pytest" in verify_src,
        "verify.py reads the git diff": b"--name-only" in verify_src,
        "verify.py maps source to tests": b"def find_tests" in verify_src,
        "verify.py returns json": b"json.dumps" in verify_src,
        # This check cost a full run. The first version only verified that the
        # payload decoded, so a SKILL.md without YAML frontmatter shipped and the
        # harness rejected the whole submission at compile time with
        #     ValueError: SKILL.md must start with YAML frontmatter (---)
        # Every task failed, not just the ones using the skill. Validate the
        # CONTRACT the loader enforces, not merely that the bytes arrived.
        "SKILL.md starts with frontmatter": skill_src.startswith(b"---"),
        "SKILL.md declares its name": b"name: patch-verifier" in skill_src,
        "SKILL.md declares a description": b"description:" in skill_src,
        "SKILL.md closes its frontmatter": b"---" in skill_src[3:],
        "edit prompt runs the test": "run the test" in EDIT_MD_TEXT.lower(),
        "edit prompt reads the test first": "read the test" in EDIT_MD_TEXT.lower(),
        "edit prompt names the verifier": "patch-verifier" in EDIT_MD_TEXT,
        "edit prompt keeps the test-file ban":
            "Never create, modify, or delete" in EDIT_MD_TEXT,
        "edit.yaml gains the skill": "skills/patch-verifier" in EDIT_YAML_TEXT,
        "edit.yaml keeps edit_file": "  - edit_file" in EDIT_YAML_TEXT,
        "it keeps Cell 102 context isolation": 'include_contents: "none"' in EDIT_YAML_TEXT,
        "it keeps the PASS_TO_PASS bar": "Those tests are graded." in EDIT_MD_TEXT,
        "two brace pairs only":
            EDIT_MD_TEXT.count("{") == 2 and EDIT_MD_TEXT.count("}") == 2,
    }
    for k, ok in checks.items():
        print("  %-40s %s" % (k, "ok" if ok else "FAILED"))
    bad = [k for k, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))
    if not APPLY:
        print()
        print("  APPLY = False - nothing written.")
        print("=" * 78)
        return
    (SKILL_DIR / "scripts").mkdir(parents=True, exist_ok=True)
    (SKILL_DIR / "SKILL.md").write_bytes(skill_src)
    (SKILL_DIR / "scripts" / "verify.py").write_bytes(verify_src)
    EDIT_MD.write_text(EDIT_MD_TEXT, encoding="utf-8")
    EDIT_YAML.write_text(EDIT_YAML_TEXT, encoding="utf-8")
    print()
    print("  written: skills/patch-verifier/{SKILL.md, scripts/verify.py}")
    print("  written: prompts/edit.md, sub_agents/edit.yaml")
    print("RESULT: the edit stage reads the test, runs it, and reads the assertion.")
    print("=" * 78)


_run()
