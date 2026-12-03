# Cell 78 - bundle integrity gate: restore the shipped files, verify the skill hash,
# repair sampling.yaml, rewrite eval_config.yaml, and audit tool references.
# Run after Cell 44c/44e and BEFORE Cell 46 (server) and Cell 67 (panel).
import hashlib
import pathlib
import re
import shutil
import sys
import zipfile

sys.dont_write_bytecode = True   # a __pycache__ inside submission/ fails the validator

AGENT_DIR = pathlib.Path("/kaggle/working/submission").resolve()
LINE = "=" * 70

# the revision that actually shipped - confirmed in the workspace bundle
KNOWN_SHA = "6ad457ec54f92ee7e4a85a8414cd2db96f7c2de4a04bda71d5ec6c597555da8c"
KNOWN_LEN = 18184
SKILL_REL = "skills/repo-scout/scripts/locate.py"

REQUIRED = [
    "agent.yaml",
    "configs/sampling.yaml",
    "eval_config.yaml",
    "prompts/edit.md",
    "prompts/locate.md",
    "prompts/verify.md",
    "skills/repo-scout/SKILL.md",
    SKILL_REL,
    "sub_agents/edit.yaml",
    "sub_agents/locate.yaml",
    "sub_agents/verify.yaml",
]

BUDGET = {"timeout_seconds": 300, "max_tool_calls": 30}
BUDGET["max_time_minutes"] = 4.5
BUDGET["max_turns"] = 60

SAMPLING = "\n".join([
    "temperature: 0.2",
    "top_p: 0.95",
    "top_k: 64",
    "max_output_tokens: 16384",
    "thinking_config:",
    "  thinking_budget: 4096",
    "  include_thoughts: true",
    "",
])

TOOLS = ["run_command", "submit_patch", "get_status", "read_file",
         "edit_file", "write_file", "get_code_neighbors",
         "search_similar_code", "get_code_subgraph", "run_skill_script"]

DEAD = ["prompts/system.md", "prompts/analyzer.md",
        "sub_agents/code_analyzer.yaml"]

ALLOWED = {".yaml", ".yml", ".md", ".txt", ".py", ".json", ".safetensors"}
BACKSLASH = bytes([92])
INPUT = pathlib.Path("/kaggle/input")


def sha(path):
    data = pathlib.Path(path).read_bytes()
    return hashlib.sha256(data).hexdigest(), len(data)


def row(label, value):
    print("   %-22s %s" % (label, value))


def skill_of(root):
    return pathlib.Path(root) / SKILL_REL


def find_dirs():
    """Attached DIRECTORIES holding a full bundle. Never the working copy."""
    found = set()
    for base in (INPUT, pathlib.Path("/kaggle/working")):
        if not base.exists():
            continue
        for hit in base.rglob(SKILL_REL):
            found.add(hit.parents[3])
        for hit in base.rglob("agent.yaml"):
            if skill_of(hit.parent).is_file():
                found.add(hit.parent)
    out = []
    for root in sorted(found):
        try:
            if root.resolve() == AGENT_DIR:
                continue
        except OSError:
            continue
        out.append(root)
    return out


def find_zips():
    """Uploaded submission zips that carry the skill. (path, matches_known)"""
    hits = []
    if not INPUT.exists():
        return hits
    for zp in sorted(INPUT.rglob("*.zip")):
        try:
            with zipfile.ZipFile(zp) as z:
                if SKILL_REL not in z.namelist():
                    continue
                digest = hashlib.sha256(z.read(SKILL_REL)).hexdigest()
        except Exception:
            continue
        hits.append((zp, digest == KNOWN_SHA, digest))
    return hits


def restore_from_dir(source):
    done = []
    for rel in REQUIRED:
        src = source / rel
        if not src.is_file():
            continue
        dst = AGENT_DIR / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.resolve() == dst.resolve():
            continue
        shutil.copy2(src, dst)
        done.append(rel)
    return done


def restore_from_zip(zp):
    done = []
    with zipfile.ZipFile(zp) as z:
        names = set(z.namelist())
        for rel in REQUIRED:
            if rel not in names:
                continue
            dst = AGENT_DIR / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(z.read(rel))
            done.append(rel)
    return done


print(LINE)
print("1. current state of", AGENT_DIR)
print(LINE)
if AGENT_DIR.is_dir():
    for path in sorted(AGENT_DIR.rglob("*")):
        if path.is_file():
            digest, size = sha(path)
            rel = path.relative_to(AGENT_DIR).as_posix()
            print("   %7d  %s  %s" % (size, digest[:12], rel))
else:
    print("   (does not exist)")

SKILL = skill_of(AGENT_DIR)
if SKILL.is_file():
    cur_sha, cur_len = sha(SKILL)
else:
    cur_sha, cur_len = "", 0

print()
row("skill on disk", "%s bytes  %s" % (cur_len, cur_sha[:16] or "(absent)"))
row("skill expected", "%s bytes  %s" % (KNOWN_LEN, KNOWN_SHA[:16]))
if cur_sha == KNOWN_SHA:
    print("   MATCH")
else:
    print("   *** MISMATCH ***")

print()
print(LINE)
print("2. sources that can supply the shipped revision")
print(LINE)

dirs = find_dirs()
for source in dirs:
    skill = skill_of(source)
    if skill.is_file():
        digest, size = sha(skill)
        tag = "SHIPPED" if digest == KNOWN_SHA else "older revision"
        print("   DIR %s" % source)
        print("       locate.py %s bytes  %s  (%s)"
              % (size, digest[:16], tag))
    else:
        print("   DIR %s  (no skill)" % source)
if not dirs:
    print("   no attached directory holds a bundle")

zips = find_zips()
for zp, matches, digest in zips:
    tag = "SHIPPED" if matches else "older revision"
    print("   ZIP %s" % zp)
    print("       locate.py sha %s  (%s)" % (digest[:16], tag))
if not zips:
    print("   no uploaded zip carries skills/repo-scout/scripts/locate.py")

# restore preference: an exact-match zip, then an exact-match dir, then any zip
if cur_sha != KNOWN_SHA:
    exact_zips = [zp for zp, matches, _ in zips if matches]
    exact_dirs = [d for d in dirs if sha(skill_of(d))[0] == KNOWN_SHA]
    any_zips = [zp for zp, _, _ in zips]
    print()
    if exact_zips:
        print("   restoring from %s" % exact_zips[0])
        done = restore_from_zip(exact_zips[0])
    elif exact_dirs:
        print("   restoring from %s" % exact_dirs[0])
        done = restore_from_dir(exact_dirs[0])
    elif any_zips:
        print("   WARNING: no exact match; using %s" % any_zips[0])
        done = restore_from_zip(any_zips[0])
    elif dirs:
        print("   WARNING: no exact match; using %s" % dirs[0])
        done = restore_from_dir(dirs[0])
    else:
        done = []
        print("   NOTHING TO RESTORE FROM.")
        print("   The attached data does not contain the shipped revision")
        print("   (16,328 bytes / 23e49169). Upload the corrected bundle:")
        print("   kaggle datasets version -p <folder> -m corrected")
        print("   or attach dist/submission.zip as a dataset, then re-run.")
    if done:
        print("   restored %d of %d files" % (len(done), len(REQUIRED)))
        absent = [r for r in REQUIRED if r not in done]
        if absent:
            print("   MISSING FROM SOURCE: %s" % absent)
        cur_sha, cur_len = sha(SKILL)
        print("   skill now: %s bytes  %s" % (cur_len, cur_sha[:16]))
else:
    print()
    print("   session already holds the shipped revision")

print()
print(LINE)
print("3. remove dead files nothing includes")
print(LINE)
removed = []
for rel in DEAD:
    dead = AGENT_DIR / rel
    if not dead.is_file():
        continue
    name = rel.split("/")[-1]
    referenced = False
    configs = [AGENT_DIR / "agent.yaml"]
    configs += sorted((AGENT_DIR / "sub_agents").glob("*.yaml"))
    for cfg in configs:
        if cfg.is_file() and name in cfg.read_text(encoding="utf-8"):
            referenced = True
    if not referenced:
        dead.unlink()
        removed.append(rel)
print("   removed: %s" % (removed or "(nothing to remove)"))

print()
print(LINE)
print("4. repair configs/sampling.yaml")
print(LINE)
print("   HARNESS_README 147-149 and 663: omit thinking_level;")
print("   thinking_budget 4096; max_output_tokens 16384")
sampling_path = AGENT_DIR / "configs/sampling.yaml"
if sampling_path.is_file():
    before = sampling_path.read_text(encoding="utf-8")
else:
    before = ""
print("   before:")
for line in before.strip().splitlines():
    print("      " + line)
sampling_path.parent.mkdir(parents=True, exist_ok=True)
sampling_path.write_text(SAMPLING, encoding="utf-8")
after = sampling_path.read_text(encoding="utf-8")
print("   after:")
for line in after.strip().splitlines():
    print("      " + line)
assert "thinking_level" not in after
assert "thinking_budget: 4096" in after
assert "max_output_tokens: 16384" in after
print("   OK")

print()
print(LINE)
print("5. rewrite eval_config.yaml to the shipped budget")
print(LINE)
eval_path = AGENT_DIR / "eval_config.yaml"
eval_path.write_text("evaluation:\n" + "".join(
    "  %s: %s\n" % (k, v) for k, v in BUDGET.items()), encoding="utf-8")
print(eval_path.read_text(encoding="utf-8"))
envelope = BUDGET["max_time_minutes"] * 120 + 60
assert envelope <= 720
print("   12h envelope = %.0f min" % envelope)

print()
print(LINE)
print("6. audit prompts against declared tools")
print(LINE)
problems = []
included = set()
for sub in sorted((AGENT_DIR / "sub_agents").glob("*.yaml")):
    text = sub.read_text(encoding="utf-8")
    block = re.search(r"^tools:\s*\n((?:\s+-\s*\S+\n?)+)", text, re.M)
    declared = set(re.findall(r"-\s*(\S+)", block.group(1))) if block else set()
    inc = re.search(r"^instruction:\s*!include\s+(\S+)", text, re.M)
    prompt = ""
    if inc:
        included.add(pathlib.PurePosixPath(inc.group(1)).name)
        pp = (sub.parent / inc.group(1)).resolve()
        if pp.exists():
            prompt = pp.read_text(encoding="utf-8")
    mentioned = set(t for t in TOOLS if re.search(r"\b" + t + r"\b", prompt))
    undeclared = sorted(mentioned - declared)
    print("   %-22s declared=%s" % (sub.name, sorted(declared)))
    if undeclared:
        print("      UNDECLARED: %s" % undeclared)
        problems.append("%s undeclared %s" % (sub.name, undeclared))
for prompt in sorted((AGENT_DIR / "prompts").glob("*.md")):
    if prompt.name not in included:
        print("   ORPHANED: prompts/%s" % prompt.name)
        problems.append("orphan prompts/%s" % prompt.name)

print()
print(LINE)
final_sha, final_len = sha(SKILL) if SKILL.is_file() else ("", 0)
files = [p for p in AGENT_DIR.rglob("*") if p.is_file()]
bad_ext = [p.relative_to(AGENT_DIR).as_posix()
           for p in files if p.suffix not in ALLOWED]
pycache = [p.relative_to(AGENT_DIR).as_posix() for p in files
           if "__pycache__" in p.parts or p.suffix == ".pyc"]
missing = [r for r in REQUIRED if not (AGENT_DIR / r).is_file()]
backs = SKILL.read_bytes().count(BACKSLASH) if SKILL.is_file() else -1

print("GATE")
print(LINE)
row("files", "%d  (%d required, missing %s)"
    % (len(files), len(REQUIRED), missing or "none"))
row("skill bytes", final_len)
row("skill sha256", final_sha)
row("is shipped revision", final_sha == KNOWN_SHA)
row("backslashes", backs)
row("bad extensions", bad_ext or "none")
row("bytecode shipped", pycache or "none")
row("undeclared tools", problems or "none")

ok = bool(
    final_sha == KNOWN_SHA
    and not missing
    and not bad_ext
    and not pycache
    and not problems
    and backs == 0
)
print()
if ok:
    print("   RESULT: PASS - session holds the shipped bundle")
    print("   next: Cell 46 (server), then Cell 80, then Cell 67")
else:
    print("   RESULT: FAIL - fix the items above before the panel")
    if final_sha != KNOWN_SHA:
        print("   skill is NOT the shipping revision (%s)" % final_sha[:16])
        print("   locate.py should be %s bytes / %s"
              % (KNOWN_LEN, KNOWN_SHA[:16]))