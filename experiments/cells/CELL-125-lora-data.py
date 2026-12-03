# Cell 125 - LORA DATA. CPU. No GPU.
#
# Build (issue + source window) -> gold old_string/new_string records.
# Do not train retrieval. G21 already locates. The residual is the hunk.
#
# n=129 is small. This cell reports how many gold OLD lines sit in the
# snapshot file. If n_train < 40, do not start GPU training.
import json
import re
import tarfile
from pathlib import Path

TASKS = Path("/kaggle/input/competitions/gemma-4-developer-agent/tasks.jsonl")
if not TASKS.is_file():
    TASKS = Path(r"C:/Users/joshp/OneDrive/Desktop/Gamma 4 Comp/data/competition/tasks.jsonl")
SNAP = TASKS.parent / "snapshots"
OUT = Path("/kaggle/working/lora_edit_data.jsonl")
if not str(TASKS).startswith("/kaggle"):
    OUT = Path(r"C:/Users/joshp/AppData/Local/hermes/cache/scratch/lora_edit_data.jsonl")

SCREEN_CANARY = [
    "rich_2725", "rich_3882", "rich_2943", "rich_3006", "rich_3043",
]
SCREEN_MISS = [
    "rich_3470", "requests_7205", "requests_6592", "requests_7433", "rich_3052",
]
FILE_LINE = re.compile(r"^(?:\+\+\+ b/|--- a/)(\S+)")
SKIP = ("test_", "tests/", "/test/", "conftest.py", "pytest.ini")
WINDOW = 40


def parse_hunks(patch: str) -> list[dict]:
    files: list[dict] = []
    current = None
    old: list[str] = []
    new: list[str] = []
    def flush():
        nonlocal old, new
        if current is None:
            return
        if old or new:
            current["hunks"].append({"old": "\n".join(old), "new": "\n".join(new)})
        old, new = [], []
    for line in (patch or "").splitlines():
        match = FILE_LINE.match(line)
        if match:
            flush()
            path = match.group(1)
            if path == "/dev/null":
                current = None
                continue
            current = {"file": path, "hunks": []}
            files.append(current)
            continue
        if current is None:
            continue
        if line.startswith("@@"):
            flush()
            continue
        if line.startswith("-") and not line.startswith("---"):
            old.append(line[1:])
        elif line.startswith("+") and not line.startswith("+++"):
            new.append(line[1:])
        elif line.startswith(" "):
            old.append(line[1:])
            new.append(line[1:])
    flush()
    return files


def tgz_for(instance_id: str) -> Path | None:
    direct = SNAP / (instance_id + ".tgz")
    if direct.is_file():
        return direct
    hits = list(SNAP.glob(instance_id + "*"))
    return hits[0] if hits else None


def read_from_tgz(tgz: Path, rel: str) -> str | None:
    names = [rel, "./" + rel, rel.lstrip("./")]
    with tarfile.open(tgz, "r:*") as archive:
        members = archive.getnames()
        for want in names:
            for member in members:
                if member.replace("\\", "/").endswith("/" + want) or member.replace("\\", "/") == want:
                    fh = archive.extractfile(member)
                    if fh is None:
                        return None
                    return fh.read().decode("utf-8", errors="replace")
    return None


def window_around(source: str, old: str) -> str | None:
    if not old or old not in source:
        return None
    idx = source.find(old)
    lines = source.splitlines()
    start_line = source[:idx].count("\n")
    hunk_lines = old.count("\n") + 1
    lo = max(0, start_line - WINDOW)
    hi = min(len(lines), start_line + hunk_lines + WINDOW)
    return "\n".join(lines[lo:hi])


def main():
    print("=" * 78)
    print("LORA DATA  issue + source window -> gold hunk")
    print("=" * 78)
    print("  tasks:", TASKS, "exists", TASKS.is_file())
    print("  snapshots:", SNAP, "exists", SNAP.is_dir())
    records = []
    skipped = {"no_snap": 0, "no_file": 0, "old_missing": 0, "test": 0, "empty": 0}
    if not TASKS.is_file():
        raise SystemExit("tasks.jsonl missing")
    for raw in TASKS.open(encoding="utf-8"):
        task = json.loads(raw)
        iid = task["instance_id"]
        patch = task.get("patch") or ""
        parsed = parse_hunks(patch)
        tgz = tgz_for(iid) if SNAP.is_dir() else None
        if SNAP.is_dir() and tgz is None:
            skipped["no_snap"] += 1
            continue
        for item in parsed:
            path = item["file"]
            if any(token in path.replace("\\", "/") for token in SKIP):
                skipped["test"] += 1
                continue
            source = None
            if tgz is not None:
                source = read_from_tgz(tgz, path)
                if source is None:
                    skipped["no_file"] += 1
                    continue
            for hunk in item["hunks"]:
                old, new = hunk["old"], hunk["new"]
                if not old.strip() or old == new:
                    skipped["empty"] += 1
                    continue
                if source is None:
                    window = old
                    flag = "no_snapshot"
                else:
                    window = window_around(source, old)
                    if window is None:
                        skipped["old_missing"] += 1
                        continue
                    flag = "in_file"
                records.append({
                    "instance_id": iid,
                    "repo": task.get("repo"),
                    "problem_statement": task.get("problem_statement") or "",
                    "file": path,
                    "source": window,
                    "old_string": old,
                    "new_string": new,
                    "split": (
                        "canary" if iid in SCREEN_CANARY
                        else "miss" if iid in SCREEN_MISS
                        else "train"
                    ),
                    "source_flag": flag,
                })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    n_train = sum(1 for r in records if r["split"] == "train")
    n_canary = sum(1 for r in records if r["split"] == "canary")
    n_miss = sum(1 for r in records if r["split"] == "miss")
    print("  records:", len(records))
    print("  train:", n_train, "canary:", n_canary, "miss holdout:", n_miss)
    print("  skipped:", skipped)
    print("  wrote:", OUT)
    if n_train < 40:
        print("STOP: n_train < 40. Do not start GPU training.")
    else:
        print("GO: n_train is enough to start Cell 126.")
    print("=" * 78)


main()
