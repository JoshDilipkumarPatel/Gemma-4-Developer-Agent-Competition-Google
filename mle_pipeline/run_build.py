"""CLI entrypoint to build and validate G37-locked snapshot-grounded datasets."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\joshp\OneDrive\Desktop\Gamma 4 Comp")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mle_pipeline.dataset_builder import build_datasets, validate_dataset_invariants


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Build and verify snapshot-grounded LoRA datasets.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "data" / "edit_lora_v3",
        help="Destination dataset directory (default: data/edit_lora_v3).",
    )
    parser.add_argument(
        "--no-multiturn",
        action="store_true",
        help="Build single-turn + contrastive rows only (legacy v2 schema).",
    )
    args = parser.parse_args(argv)

    out_dir = args.output_dir
    stats = build_datasets(
        competition_zip=ROOT / "gemma-4-developer-agent.zip",
        tasks_jsonl=ROOT / "data" / "competition" / "tasks.jsonl",
        reranker_jsonl=ROOT / "data" / "reranker" / "reranker_records.jsonl",
        output_dir=out_dir,
        max_changed_lines=25,
        include_contrastive=True,
        include_multiturn=not args.no_multiturn,
    )
    print("BUILD STATS:", stats)
    inv = validate_dataset_invariants(out_dir)
    print("INVARIANTS PASSED:", json.dumps(inv))


if __name__ == "__main__":
    main()
