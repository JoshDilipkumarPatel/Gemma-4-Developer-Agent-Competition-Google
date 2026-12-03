# tools/

- **`wheel_compat_audit.py`** — stdlib-only wheel-tag classifier. No `packaging` dependency, so it runs in a locked-down offline Kaggle notebook. Answers "will pip accept this wheel on CPython 3.13?"
  ```bash
  python tools/wheel_compat_audit.py --wheels /kaggle/input/<comp>/wheels --target 3.13
  python tools/wheel_compat_audit.py --wheels ... --emit-install-cmd > install_ok.sh
  ```
- **[wheel-lists/](wheel-lists/)** — real wheel inventories used for verification:
  - `competition_wheels.txt` — all 124 wheels in the competition's `wheels/` directory (120 compatible on 3.13, 4 cp312)
  - `wheelhouse_wheels.txt` — all 41 files in the dev wheelhouse v10 (32 compatible, 9 cp312)
  - `example_wheels.txt` — the synthetic test set used to develop and regression-test the auditor

## Why the auditor has a `py`-tag branch

pip's compatible tags for CPython 3.13 include the *generic* `py3`, `py313`, `py312`, … `py30` — so `interegular-0.3.3-py37-none-any.whl` **is** installable. An earlier version of this tool wrongly rejected it; the real wheelhouse data caught the bug. Fixed and regression-tested.
