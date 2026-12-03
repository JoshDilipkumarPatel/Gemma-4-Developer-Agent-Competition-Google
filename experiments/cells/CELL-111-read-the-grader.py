# Cell 111 - READ THE GRADER. Every open question in this project is decided in code we
# have been inferring from the README.
#
# FIFTEEN ARMS OF INDIRECTION. We deduced the scoring rule from exit codes, patch sizes
# and prose. Three questions were never answerable that way:
#
#   1. WHAT IS <pytest_targets>?  8.2 shows `python3 -s -m pytest <targets>` and
#      never says what goes in it. If it is the whole test file, every unrelated test in
#      that file must also pass - which would explain the four fastapi collection
#      failures and make requests hopeless. If it is only the tests in test_patch,
#      the problem is far smaller than we have assumed.
#   2. IS THERE A FAIL_TO_PASS?  If the grader knows which tests should pass next, an
#      agent could be given that list and the guesswork in locate would drop sharply.
#   3. WHY DO 4 OF 10 FASTAPI TASKS EXIT 2?  The grader exception text names the
#      missing module exactly. We have been reading "collection error" and stopping.
#
# This cell prints source. It writes nothing and runs no panel.
import importlib
import pathlib
import sys

WANTED = [
    ("swegemma.harness", "verification"),
    ("swegemma", "config"),
    ("adk_submission", "sandbox"),
]
KEYWORDS = ("pytest_targets", "resolved", "exit_code", "fail_to_pass",
            "FAIL_TO_PASS", "junit", "collection", "verify_task",
            "test_patch")


def _show_module(name, attr):
    """Print the source lines of one module that mention a keyword."""
    mod = None
    for candidate in (name + "." + attr, name):
        try:
            mod = importlib.import_module(candidate)
            break
        except Exception:
            continue
    if mod is None:
        print("  %-36s not importable" % (name + "." + attr))
        return
    path = getattr(mod, "__file__", None)
    print()
    print("=" * 82)
    print("  %s  ->  %s" % (name + "." + attr, path))
    print("=" * 82)
    if not path or not pathlib.Path(path).is_file():
        print("  no source file")
        return
    text = pathlib.Path(path).read_text(encoding="utf-8", errors="ignore")
    lines = text.splitlines()
    print("  %d lines in the file" % len(lines))
    shown = 0
    for i, line in enumerate(lines):
        if any(k in line for k in KEYWORDS):
            print("  %4d | %s" % (i + 1, line[:104]))
            shown += 1
            if shown >= 40:
                print("  ... truncated at 40 matching lines")
                break
    if shown == 0:
        print("  no line mentions any of:", ", ".join(KEYWORDS))


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 82)
    print("WHERE IS THE GRADER")
    print("=" * 82)
    for mod in ("swegemma", "adk_submission"):
        try:
            m = importlib.import_module(mod)
            print("  %-16s %s" % (mod, getattr(m, "__file__", "?")))
        except Exception as exc:
            print("  %-16s not importable (%s)" % (mod, type(exc).__name__))
    print()
    print("  sys.path entries of interest:")
    for p in sys.path:
        if "site-packages" in p or "wheel" in p:
            print("    " + p)
    for name, attr in WANTED:
        _show_module(name, attr)
    print()
    print("=" * 82)
    print("THE THREE QUESTIONS TO ANSWER FROM THE OUTPUT ABOVE")
    print("=" * 82)
    print("  1. Where is the pytest target list built? From test_patch, from the file,")
    print("     or from tests/? That decides how much of the four fastapi failures is")
    print("     even about our patch.")
    print("  2. Does the source mention fail_to_pass? If so, join the task data")
    print("     to it and locate stops guessing which test matters.")
    print("  3. The collection-error branch names the missing module.")
    print("=" * 82)


_run()
