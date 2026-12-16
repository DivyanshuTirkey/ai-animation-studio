"""Independently check the measured PAM-001 token and embedding artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path


MODEL_ID = "HuggingFaceTB/SmolLM2-135M"
REVISION = "28e66ca6931668447a3bac213f23d990ad3b0e2b"
WEIGHT_SHA256 = "80521b40281d6ce74e35c9282c22539e75aa0ac8578892b2a59955ef78d55da1"
TEXT = "What is intelligence?"


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def validate_structure(trace: dict, token_trace: dict) -> None:
    if any(
        trace.get(key) != value or token_trace.get(key) != value
        for key, value in (
            ("episode_id", "PAM-001"),
            ("model_id", MODEL_ID),
            ("revision", REVISION),
            ("input_text", TEXT),
            ("add_special_tokens", False),
        )
    ):
        raise ValueError("Trace identity or exact input differs from the pinned specimen")
    tokens = trace.get("tokens")
    reference = token_trace.get("tokens")
    if not isinstance(tokens, list) or not tokens or not isinstance(reference, list):
        raise ValueError("Missing token occurrences")
    if len(tokens) != len(reference):
        raise ValueError("Token occurrence count differs from independent trace")
    if trace.get("sequence_shape") != [1, len(tokens), 576]:
        raise ValueError("Invalid embedding sequence shape")
    if trace.get("embedding_table_shape") != [49152, 576]:
        raise ValueError("Invalid embedding table shape")
    position_end = 0
    for position, row in enumerate(tokens):
        start, end = row["character_offsets"]
        if not (start == position_end and start < end <= len(TEXT)):
            raise ValueError("Invalid or incomplete character span")
        position_end = end
        if row.get("position") != position or row.get("source_span") != TEXT[start:end]:
            raise ValueError("Token order or source span mismatch")
        if type(row.get("token_id")) is not int or not 0 <= row["token_id"] < 49152:
            raise ValueError("Token ID outside vocabulary")
        if {key: value for key, value in row.items() if key != "embedding"} != reference[position]:
            raise ValueError("Embedding occurrence differs from independent token trace")
        vector = row.get("embedding")
        if not isinstance(vector, list) or len(vector) != 576 or not all(
            isinstance(value, (int, float)) and math.isfinite(value) for value in vector
        ):
            raise ValueError("Incomplete or non-finite embedding vector")
    if position_end != len(TEXT) or len(tokens) != len(reference):
        raise ValueError("Token trace does not cover the exact input")


def validate(model_dir: Path, output_dir: Path) -> dict:
    import torch
    from safetensors import safe_open
    from tokenizers import Tokenizer

    trace_path = output_dir / "embedding_trace.json"
    manifest = json.loads((output_dir / "trace_manifest.json").read_text(encoding="utf-8"))
    token_path = output_dir / "token_trace.json"
    token_manifest = json.loads((output_dir / "token_manifest.json").read_text(encoding="utf-8"))
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    token_trace = json.loads(token_path.read_text(encoding="utf-8"))
    if manifest.get("trace_sha256") != digest(trace_path):
        raise ValueError("Embedding trace checksum mismatch")
    if token_manifest.get("trace_sha256") != digest(token_path):
        raise ValueError("Token trace checksum mismatch")
    if manifest.get("token_trace_sha256") != digest(token_path):
        raise ValueError("Embedding trace does not reference the measured token trace")
    if manifest.get("status") != "measured_unreviewed":
        raise ValueError("Unexpected embedding trace status")
    validate_structure(trace, token_trace)

    weight_path = model_dir / "model.safetensors"
    if digest(weight_path) != WEIGHT_SHA256 or manifest.get("source_weight_sha256") != WEIGHT_SHA256:
        raise ValueError("Pinned weight checksum mismatch")
    for name, expected in manifest["files_sha256"].items():
        if digest(model_dir / name) != expected:
            raise ValueError(f"Snapshot file changed after collection: {name}")
    with safe_open(str(weight_path), framework="pt", device="cpu") as source:
        table = source.get_tensor("model.embed_tokens.weight")
    if list(table.shape) != [49152, 576] or table.dtype != torch.bfloat16:
        raise ValueError("Weight table shape or dtype mismatch")
    if trace.get("dtype") != "float32" or trace.get("source_weight_dtype") != "bfloat16":
        raise ValueError("Trace did not disclose checkpoint conversion to float32")
    for row in trace["tokens"]:
        measured = torch.tensor(row["embedding"], dtype=torch.float32)
        if not torch.equal(measured, table[row["token_id"]].to(torch.float32)):
            raise ValueError(f"Embedding differs from checkpoint row at {row['position']}")
    repeat = trace.get("repeat_fixture", {})
    if repeat.get("input_text") != " test test":
        raise ValueError("Repeated-token fixture input changed")
    direct_ids = Tokenizer.from_file(str(model_dir / "tokenizer.json")).encode(
        " test test", add_special_tokens=False
    ).ids
    if repeat.get("token_ids") != direct_ids or not repeat.get("repeated"):
        raise ValueError("Repeated-token fixture IDs differ from pinned tokenizer")
    for entry in repeat["repeated"]:
        positions = [i for i, token_id in enumerate(direct_ids) if token_id == entry["token_id"]]
        if len(positions) < 2 or entry["positions"] != positions:
            raise ValueError("Repeated token positions are inaccurate")
    report = {
        "schema_version": 1,
        "episode_id": "PAM-001",
        "status": "passed_unreviewed",
        "model_id": MODEL_ID,
        "revision": REVISION,
        "trace_sha256": digest(trace_path),
        "token_trace_sha256": digest(token_path),
        "weight_sha256": WEIGHT_SHA256,
        "token_count": len(trace["tokens"]),
        "dimensions_checked_per_token": 576,
        "checks": [
            "pinned_weight_checksum",
            "trace_and_manifest_checksums",
            "exact_input_and_occurrence_lineage",
            "complete_finite_vectors",
            "all_dimensions_equal_checkpoint_rows",
            "repeated_token_ids_and_positions_match_pinned_tokenizer",
        ],
        "review": "pending_independent_scientific_interpretation",
    }
    (output_dir / "validation_report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    report = validate(args.model_dir, args.output_dir)
    print(json.dumps({"status": report["status"], "token_count": report["token_count"]}))


if __name__ == "__main__":
    main()
