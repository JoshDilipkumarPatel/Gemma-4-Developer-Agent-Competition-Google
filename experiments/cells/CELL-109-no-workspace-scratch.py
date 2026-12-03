# Cell 109 - THE REPOSITORY HOLDS THE FIX AND NOTHING ELSE. v2.
#
# WHAT THE FIRST VERSION DID. It added this to edit.md and verify.md:
#
#   "If you need to reproduce the bug, write the script to /tmp/repro.py and run it
#    from there."
#
# The intent was to keep scratch files out of the patch, and it worked - G10 shipped
# zero scratch files against three in G6. But fastapi_14873 was RESOLVED in G6 and a
# budget death in G10, and the trace says why: turns 14 to 18 went on writing
# /tmp/repro.py, editing it, and then chasing a Starlette import error inside its own
# script. It never reached edit_file. 18 calls, 275.9 s, 0 bytes.
#
# A conditional imperative reads as an instruction. Cell 94 worked because it deleted
# every mention of reproduction. This cell named it and made it cheap.
#
# SO: NO MENTION. Not where to put a scratch file, not what to call it, not the word.
# The rule is that the repository holds the fix and nothing else, and that the diff is
# what gets submitted. If the model wants to experiment it can run a one-liner; the
# prompt does not suggest that either.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
MARKER = "THE REPOSITORY HOLDS THE FIX AND NOTHING ELSE"
OLD_MARKER = "WRITE NOTHING INTO THE REPOSITORY"

BLOCK = """

THE REPOSITORY HOLDS THE FIX AND NOTHING ELSE

The patch is produced with git diff over the whole working tree, so any file you
create inside the repository becomes part of what is submitted. A file that is
not the fix is a defect in the submission.

- Change only the source files the issue requires. Do not create new files in the
  repository. Do not leave notes, logs or helper scripts there.
- When you are done, run:  git status --porcelain
  Every line should name a file you meant to change.
"""

TARGETS = ["edit.md", "verify.md"]


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("edit.md and verify.md: the repository holds the fix and nothing else")
    print("=" * 78)
    for name in TARGETS:
        path = AGENT_DIR / "prompts" / name
        if not path.is_file():
            raise SystemExit("no %s - run Cell 44e first" % path)
        text = path.read_text(encoding="utf-8")
        state = "v2 present" if MARKER in text else (
            "v1 present, needs the rewrite" if OLD_MARKER in text else "absent")
        print("  %-12s %5d chars  %s" % (name, len(text), state))
    print()
    for name in TARGETS:
        path = AGENT_DIR / "prompts" / name
        text = path.read_text(encoding="utf-8")
        if MARKER in text:
            print("  %-12s already v2" % name)
            continue
        # remove the v1 block if it is there, then append v2
        base = text
        if OLD_MARKER in base:
            cut = base.index(OLD_MARKER)
            base = base[:cut].rstrip() + chr(10)
        after = base + BLOCK
        checks = {
            "v2 marker present": MARKER in after,
            "v1 marker gone": OLD_MARKER not in after,
            "the word reproduce is gone": "reproduce" not in after.lower(),
            "the word scratch is gone": "scratch" not in after.lower(),
            "it does not mention /tmp": "/tmp" not in after,
            "git status check present": "git status --porcelain" in after,
            "no submit_patch instruction": "submit_patch" not in BLOCK,
        }
        bad = [k for k, ok in checks.items() if not ok]
        print("  %-12s rewrite %s" % (name, "ok" if not bad
                                          else "FAILED: " + ", ".join(bad)))
        if bad:
            raise SystemExit("refusing to write %s: %s" % (name, ", ".join(bad)))
        if APPLY:
            path.write_text(after, encoding="utf-8")
            written = path.read_text(encoding="utf-8")
            assert written == after, "round-trip failed"
    if not APPLY:
        print()
        print("  APPLY = False - no prompt written.")
        print("=" * 78)
        return
    print()
    print("RESULT: the prompt asks for the fix and never suggests an experiment.")
    print("=" * 78)


_run()
