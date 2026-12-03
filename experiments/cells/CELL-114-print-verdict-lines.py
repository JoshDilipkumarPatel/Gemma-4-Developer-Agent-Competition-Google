# Cell 114 - PRINT THE EXACT LINES THAT DECIDE RESOLUTION, AND THE TASK FIELDS.
#
# WHAT CELL 111 FOUND. swegemma/harness/verification.py is 719 lines and contains:
#
#   _extract_test_functions_from_patch(test_patch)   line 208
#       "Extract added or modified test_* function names from a unified diff."
#
#   _validate_junit_xml(..., fail_to_pass=(), pass_to_pass=(), test_patch='')  line 266
#       required_nodes = list(fail_to_pass) + list(pass_to_pass)
#       if not required_nodes and test_patch:
#           required_nodes = _extract_test_functions_from_patch(test_patch)
#
#   verify_task(...)                                  line 345
#       raises "Missing test specification" if test_patch empty AND FAIL_TO_PASS is()
#
#   pytest_targets = [...]                            line 619
#
# TWO THINGS FOLLOW ALREADY, AND BOTH MATTER:
#
#   1. A task can fail because a PASS_TO_PASS test broke, not because the target
#      test failed. We have never checked that. Every "test failed (agent)" in
#      sixteen arms was read as "the fix was wrong". It may sometimes have been
#      "the fix was right and it broke a neighbour".
#
#   2. When FAIL_TO_PASS is absent the required nodes are the test functions the
#      test_patch ADDS. For requests_6592 that is test_status_code_425 alone, not
#      the whole file. So the earlier worry about whole-file failure was wrong.
#
# WHAT THIS CELL PRINTS, because it is where the answer is:
#
#   verification.py lines 590 to 700      pytest target construction and the verdict
#   verification.py lines 260 to 350      how required nodes are validated
#   the Task dataclass fields             does the task carry FAIL_TO_PASS?
import importlib
import inspect
import pathlib


def _regions(path, spans, label):
    """Print numbered line ranges of a source file."""
    p = pathlib.Path(path)
    print()
    print("=" * 82)
    print("  %s  (%s)" % (label, path))
    print("=" * 82)
    if not p.is_file():
        print("  not a file")
        return
    lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
    print("  %d lines total" % len(lines))
    for lo, hi in spans:
        print()
        print("  ---- lines %d to %d ----" % (lo, hi))
        for n in range(max(1, lo), min(hi, len(lines)) + 1):
            text = lines[n - 1]
            while len(text) > 100:
                print("  %4d | %s" % (n, text[:100]))
                text = "         " + text[100:]
            print("  %4d | %s" % (n, text))


def _task_fields():
    """What does a task object actually carry?"""
    print()
    print("=" * 82)
    print("  THE TASK OBJECT - which fields reach verify_task")
    print("=" * 82)
    for mod_name in ("swegemma.tasks", "swegemma.data", "swegemma.task"):
        try:
            mod = importlib.import_module(mod_name)
        except Exception:
            continue
        names = [n for n in dir(mod) if n[0].isupper()]
        print("  %s -> %s" % (mod_name, ", ".join(names) or "(no classes)"))
        for n in names:
            obj = getattr(mod, n)
            if not inspect.isclass(obj):
                continue
            ann = getattr(obj, "__annotations__", {})
            if ann:
                print("    %s fields: %s" % (n, ", ".join(ann.keys())))
        return
    print("  no task module importable - the fields will be visible in verification.py")


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    p = "/usr/local/lib/python3.13/dist-packages/swegemma/harness/verification.py"
    _regions(p, [(592, 690)], "PYTEST TARGETS AND THE VERDICT")
    _regions(p, [(260, 350)], "HOW REQUIRED NODES ARE VALIDATED")
    _task_fields()
    print()
    print("=" * 82)
    print("  THE FOUR THINGS TO READ OFF THE OUTPUT ABOVE")
    print("=" * 82)
    print("  1. Around line 619: how is pytest_targets built? Node ids from")
    print("     FAIL_TO_PASS, tests derived from test_patch, or whole files?")
    print("     That one line decides what a run must not break.")
    print("  2. In _validate_junit_xml: is a missing required node an error or a")
    print("     failure, and is pass_to_pass enforced when the task ships none?")
    print("  3. See whether the verdict compares node ids or just counts.")
    print("  4. If the task carries FAIL_TO_PASS, an agent can be told the exact")
    print("     test to pass - the strongest input this competition allows.")
    print("=" * 82)


_run()
