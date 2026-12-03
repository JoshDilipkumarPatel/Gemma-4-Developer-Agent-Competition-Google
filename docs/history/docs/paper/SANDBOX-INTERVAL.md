# The Sandbox Interval — what our local screen measures, and what it cannot

You are right on both counts, and the evidence is now complete enough to be precise.

**The local sandbox is a faithful instrument for the agent and an unfaithful instrument for
the verdict.** It is telling the truth about the patch, and lying about the test.

---

## 1. The two sandboxes, from their own source

The competition ships the sandbox definition in the dataset, so this is not inference:

```
data/competition/docker/Dockerfile.sandbox     773 B
data/competition/docker/Dockerfile.public      988 B    + COPY wheels/ /wheels/
data/competition/docker/imp.py                 834 B
data/competition/docker/telnetlib.py        23,336 B
data/competition/sandbox/setup.py           13,883 B   the in-container bootstrap
```

### What runs in both modes

`sandbox/setup.py` is executed **inside** the container in both cases, so these four steps
are identical locally and on the grader:

| step | function | what it does |
|---|---|---|
| path injection | `execute_fast_path` | writes `workspace_paths.pth` into site-packages listing `/workspace` **and every top-level subdirectory**, e.g. `/workspace/src` |
| pytest config | `configure_workspace_pytest_ini` | writes `--import-mode=importlib -p no:anyio`, `norecursedirs = .* build dist venv` |
| conftest | `configure_workspace_conftest` | writes a `conftest.py` |
| git hygiene | `setup_git_exclude` | appends `__pycache__/`, `*.pyc`, `.pytest_cache/`, `*.egg-info/`, `build/`, `dist/`, `.coverage` to `.git/info/exclude` |
| editable install | `install_editable_package` | `pip install --no-index --find-links=/wheels --no-build-isolation --no-deps -e /workspace` |

### What exists only in the Docker image

| element | Docker | our Kaggle `subprocess` panel |
|---|---|---|
| `imp.py` in `site-packages` | **COPY in the image** | **absent** |
| `telnetlib.py` in `site-packages` | **COPY in the image** | **absent** |
| base interpreter | `python:3.13-slim` | the Kaggle kernel's own environment |
| `/wheels` | `COPY wheels/ /wheels/` | passed as `wheels_dir=DATA_DIR/"wheels"` — resolved by `setup.py` |

**A Dockerfile `COPY` is an image-layer step. It is not something `setup.py` can reproduce.**
**That is the entire gap: two files, injected at image-build time, that `subprocess` mode
cannot inject.**

---

## 2. What that gap costs — measured

| consequence | local | official |
|---|---|---|
| reference patches that pass | **52 / 129** | **127 / 129** |
| cohort tasks aborting at collection | **6 of 30** (`fastapi`, via `flasgger` → `imp`) | 0 |
| `requests_6592 / 7205 / 7433` | exact gold patch, pytest fails | exact gold patch, passes |

**So 62% of the public benchmark is not scoreable locally**, and the 30-task FULL cohort
loses 6 tasks to an import that the image supplies.

---

## 3. Where the local sandbox is nonetheless telling the truth

This is the part you identified, and it is the part that matters. Every one of these is a
direct observation of the filesystem or of the model's own behaviour, and **none can be
distorted by a missing module**:

| signal | why it is trustworthy |
|---|---|
| **did the agent edit a library file** | the filesystem is real; `first_edit` and `files_changed` are read from disk |
| **what the patch contains** | `git diff HEAD` inside the workspace is the same command in both modes |
| **is the patch byte-identical to the reference** | content comparison, no execution involved |
| **how many tool calls, and how long** | measured by the harness, not by pytest |
| **did the skill return candidates** | stdout length of the skill call |
| **did the agent revert its own edit** | visible in the diff history |
| **did it submit an empty diff** | `patch_size == 0` |

**A missing `imp` module cannot make a patch appear.** **An import error cannot fabricate a
tool call, a revert, or an empty diff.** **That is why your instinct is right: the local
sandbox is a reality check on the agent's behaviour even when its verdict is worthless.**

**And it is exactly why `GOLD MATCH` moved the reading from 5/10 to 7/10 without re-running
anything.** **The evaluator was asking pytest a question pytest could not answer, when the
answer was already sitting in the diff.**

---

## 4. The correct instrument design, which we have now

**Split every panel result into two classes and never mix them:**

**Class A — behavioural, environment-independent. Trust these.**
resolved `exit == 0` · **GOLD MATCH** · edited/not · files_changed · patch bytes ·
calls · duration · budget death · skill ok · scaffold clean

**Class B — verdict, environment-dependent. Trust only when collection succeeded.**
test passed · test failed · collection error

**Then the acceptance gate must be written on Class A:**

```
accept if:  gold_or_resolved >= 9/10
        and empty_patches == 0
        and budget_deaths == 0
        and skill_ok_all
```

**Not "resolved >= 7".** **A configuration can improve Class A and still show a lower Class B
number because a collection error moved.**

---

## 5. Should we build the real sandbox locally?

**Docker 29.8.0 is installed here, but the daemon is not running, and `swegemma` is not
installed in any local interpreter** — so a local Docker run is not currently possible
without starting Docker Desktop and obtaining the competition's harness package.

**Even then it would not be worth it yet, for one specific reason:** **the six tasks the shims
would recover are `fastapi` tasks, and the SCREEN cohort already excludes them.** **The FULL
cohort includes them, so the shims would help there — but the honest fix at that stage is
cheaper: exclude the six from the denominator, which is what the 24-measurable rule already
does.**

**Where Docker *would* be worth it:** once a candidate reaches the final two submission
days, run the FULL cohort inside the real image so the last decision is made on the same
instrument as the leaderboard. **Not before.**

---

## 6. One correction to an earlier assumption

**I previously implied the local panel's `subprocess` mode was missing the wheels step.**
**It is not — the panel passes `wheels_dir=DATA_DIR/"wheels"` and `setup.py` resolves from
it.** **The only image-only element is the two shim files.**

---

## 7. What this means for G35's run

**Read the G35 panel output in this order, and stop reading anything after it if the first line
fails:**

1. **`edited at all`** — must be 9 or 10 of 10. This is Class A.
2. **empty patches** — must be 0. Class A.
3. **GOLD MATCH count** — expect 1–2, because `requests_6592` and `7205` are already known.
4. **skill ok** — every call, non-zero stdout. Class A.
5. **resolved** — last, and only as a tiebreak. **G33 read 7 here; if G35 reads 6 because a
   different task hit a collection error, that is not a regression.**

**The number to move is Class A, not Class B. The hidden grader runs in the environment that
makes Class B true.**
