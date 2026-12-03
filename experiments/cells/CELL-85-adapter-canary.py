# Cell 85 - THE ADAPTER CANARY. Run after Cell 46b, before the panel.
#
# The failure mode that has cost the most time in this project is a change that silently
# does nothing: a skill that raises at import, a sandbox holding a stale copy, a cell
# every line is commented out, an adapter whose B matrix is zero. All four passed every
# structural check and changed no behaviour.
#
# An adapter can be inert in two independent ways, and they need different tests:
#
#   NOT TRAINED   lora_B is all zeros, so B @ A @ x = 0. The file loads, the config is
#                 valid, and the model is unchanged. The sample submission ships exactly
#                 this: A random, B zero, 49.9185% non-zero bytes.
#   NOT ROUTED    the adapter is trained but no agent declares it, or the discovery
#                 step did not pick the directory up, so the base model serves it.
#
# The static check needs no server and catches the first. The dynamic check needs the
# server and catches both. Run the static check even if the server is down.
import json
import pathlib
import re
import struct

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
ADAPTER_DIR = AGENT_DIR / "adapters"

# the sample's own numbers, for comparison
SAMPLE_NONZERO = 0.499185


def bf16_magnitude(raw):
    """RMS and max of a bfloat16 buffer, without importing torch."""
    if len(raw) < 2:
        return 0.0, 0.0
    total = 0.0
    peak = 0.0
    count = 0
    for index in range(0, len(raw) - 1, 2):
        bits = raw[index] | (raw[index + 1] << 8)
        value = struct.unpack("<f", struct.pack("<I", bits << 16))[0]
        if value != value:
            continue
        total += value * value
        peak = max(peak, abs(value))
        count += 1
    if not count:
        return 0.0, 0.0
    return (total / count) ** 0.5, peak


def read_safetensors(path):
    blob = path.read_bytes()
    header_len = struct.unpack("<Q", blob[:8])[0]
    header = json.loads(blob[8:8 + header_len].decode("utf-8"))
    body = blob[8 + header_len:]
    return {k: v for k, v in header.items() if k != "__metadata__"}, body


def inspect_adapter(path):
    """Return a dict describing whether this adapter can have any effect at all."""
    info = {"dir": path.name, "files": [], "rank": None, "alpha": None,
            "layers": None, "modules": [], "bytes": 0, "nonzero_frac": None,
            "b_all_zero": None, "note": ""}
    cfg_path = path / "adapter_config.json"
    st_path = path / "adapter_model.safetensors"
    info["files"] = sorted(p.name for p in path.iterdir() if p.is_file())
    if cfg_path.is_file():
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        info["rank"] = cfg.get("r")
        info["alpha"] = cfg.get("lora_alpha")
        info["layers"] = cfg.get("layers_to_transform")
        info["modules"] = cfg.get("target_modules")
    if not st_path.is_file():
        info["note"] = "no safetensors - nothing to apply"
        return info
    tensors, body = read_safetensors(st_path)
    info["bytes"] = len(body)
    nonzero = sum(1 for byte in body if byte != 0)
    info["nonzero_frac"] = nonzero / len(body) if body else 0.0
    b_offsets = [(v["data_offsets"][0], v["data_offsets"][1])
                 for k, v in tensors.items() if "lora_B" in k]
    if b_offsets:
        info["b_all_zero"] = all(
            all(byte == 0 for byte in body[start:end]) for start, end in b_offsets)
        # The non-zero BYTE fraction is a poor signal: A is random either way, so a
        # trained adapter barely moves it. What matters is the magnitude of B.
        info["b_rms"], info["b_max"] = bf16_magnitude(
            b"".join(body[start:end] for start, end in b_offsets))
    return info



def _run():
    """The body, so an expected stop is a return and not an IPython banner."""
    print("=" * 78)
    print("STATIC CHECK - can this adapter have any effect at all?")
    print("=" * 78)

    if not ADAPTER_DIR.is_dir():
        print("  no adapters/ directory in the submission")
        print()
        print("  That is the 0.17 tree: Cell 44F is fully commented out, so no adapter was")
        print("  ever installed. Nothing to canary.")
        print("=" * 78)
        return

    adapter_dirs = sorted(p for p in ADAPTER_DIR.iterdir() if p.is_dir())
    print("  adapters found:", len(adapter_dirs))
    reports = []
    for path in adapter_dirs:
        info = inspect_adapter(path)
        reports.append(info)
        print()
        print("  [%s]" % info["dir"])
        print("    files      :", ", ".join(info["files"]) or "none")
        print("    rank/alpha : %s / %s" % (info["rank"], info["alpha"]))
        print("    layers     :", info["layers"])
        print("    modules    :", info["modules"])
        print("    bytes      :", info["bytes"])
        if info["nonzero_frac"] is not None:
            print("    non-zero   : %.4f%%" % (100 * info["nonzero_frac"]))
            print("    lora_B all zero: %s" % info["b_all_zero"])
            if info.get("b_rms") is not None:
                print("    lora_B RMS/max  : %.6f / %.6f"
                      % (info["b_rms"], info["b_max"]))
            if info["b_all_zero"]:
                print("    -> B is zero, so B @ A @ x = 0. THIS ADAPTER IS A NO-OP.")
                print("       It loads cleanly and changes nothing. The sample ships")
                print("       exactly this, and that is why 44F checks passed while")
                print("       the model never changed.")
            elif info.get("b_rms") == 0.0:
                print("    -> B holds only zeros or values too small to represent: no-op.")
        if info["note"]:
            print("    note:", info["note"])

    print()
    print("=" * 78)
    print("DYNAMIC CHECK - does the model actually change?")
    print("=" * 78)

    served = globals().get("adapters")
    models = globals().get("models")
    server = globals().get("server_instance")
    if served is None or models is None or server is None:
        print("  server state absent (adapters / models / server_instance).")
        print("  The static check above still stands. Run Cell 46 and this cell again for")
        print("  the dynamic check.")
        print("=" * 78)
        return

    registered = sorted(getattr(served, "adapters", {}) or {})
    print("  registered with the server:", registered or "none")
    if not registered:
        print()
        print("  discover_adapters() found nothing. Whatever is in adapters/ is not being")
        print("  served, so no agent can use it. That is the NOT ROUTED failure.")
        print("=" * 78)
        return

    import litellm

    PROMPT = "Reply with exactly one word: ready"
    # The registry exposes methods, not aliases. Read the declared model from the tree, the
    # same way the server cell does, and fall back to the adapter config's base path.
    from adk_submission.discovery import discover_declared_models

    DECLARED = discover_declared_models(AGENT_DIR)
    BASE_MODES = sorted({name.split("/")[-1] for name in DECLARED})
    BASE_MODEL = BASE_MODES or []


    def ask(model_id):
        response = litellm.completion(
            model=model_id,
            messages=[{"role": "user", "content": PROMPT}],
            temperature=0.0,
            seed=0,
            max_tokens=8,
            api_key="EMPTY",
            api_base=server.base_url,
        )
        return response.choices[0].message.content


    base_answer = None
    try:
        base_answer = ask("openai/" + BASE_MODEL[0]) if BASE_MODEL else None
        print("  calling base model:", BASE_MODEL[0] if BASE_MODEL else "none")
    except Exception as error:
        print("  could not call a base model:", type(error).__name__, error)
    print("  base output:", repr(base_answer))
    print()
    for name in registered:
        try:
            adapted = ask("openai/" + name)
        except Exception as error:
            print("  [%s] call failed: %s: %s" % (name, type(error).__name__, error))
            continue
        same = adapted == base_answer
        print("  [%s] output: %r  -> %s" % (
            name, adapted, "IDENTICAL to base (inert)" if same else "DIFFERS (active)"))
        if same:
            print("      This is expected for a zero-B adapter. If the adapter is trained,")
            print("      identical output means it is not routed to this request.")

    print()
    print("=" * 78)
    print("HOW TO READ IT")
    print("=" * 78)
    print("  lora_B all zero            -> the adapter is a no-op by construction.")
    print("                                Training is the only fix; config cannot help.")
    print("  trained but IDENTICAL      -> not routed. The adapter key is missing from")
    print("                                the agent yaml, or the name does not match.")
    print("  trained and DIFFERS        -> the adapter is live. Only now is a panel run")
    print("                                measuring the adapter, not the base model.")
    print("=" * 78)


_run()
