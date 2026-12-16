"""Collect and verify the first PAM-001 embedding lookup from a pinned local model."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import tempfile
from pathlib import Path


MODEL_ID = "HuggingFaceTB/SmolLM2-135M"
REVISION = "28e66ca6931668447a3bac213f23d990ad3b0e2b"
INPUT_TEXT = "What is intelligence?"
WEIGHT_SHA256 = "80521b40281d6ce74e35c9282c22539e75aa0ac8578892b2a59955ef78d55da1"
GIT_BLOBS = {
    "README.md": "0ae0be4ac0843028a65ef98a98a681e6232edd15",
    "config.json": "ccf3dac2f33905d152adbdf3886b5e38a4eb7579",
    "merges.txt": "69503b13f727ba3812b6803e97442a6de05ef5eb",
    "special_tokens_map.json": "f6652f246cb895ca1edfb16d10b57917b266e335",
    "tokenizer.json": "f922b1797f0c88e71addc8393787831f2477a4bd",
    "tokenizer_config.json": "d45192775d58298087a1fedf5967fe5b63b091ab",
    "vocab.json": "0ad5ecc2035b7031b88afb544ee95e2d49baa484",
}
REQUIRED_FILES = (
    "README.md",
    "config.json",
    "model.safetensors",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "vocab.json",
    "merges.txt",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def git_blob_sha1(path: Path) -> str:
    payload = path.read_bytes()
    return hashlib.sha1(b"blob " + str(len(payload)).encode() + b"\0" + payload).hexdigest()


def write_json_atomic(path: Path, value: dict) -> None:
    payload = json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", delete=False
    ) as temporary:
        temporary.write(payload)
        temporary.flush()
        os.fsync(temporary.fileno())
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def validate_spans(text: str, ids: list[int], offsets: list[list[int]]) -> None:
    if len(ids) != len(offsets) or not ids:
        raise ValueError("Token IDs and offsets must have equal nonzero length")
    previous_end = 0
    for start, end in offsets:
        if not 0 <= start < end <= len(text) or start != previous_end:
            raise ValueError(f"Invalid or out-of-order token span: [{start}, {end})")
        previous_end = end
    if offsets[0][0] != 0 or previous_end != len(text):
        raise ValueError("Token spans do not cover the complete input")


def verify_token_evidence(
    output_dir: Path, ids: list[int], pieces: list[str], offsets: list[list[int]]
) -> str:
    trace_path = output_dir / "token_trace.json"
    manifest_path = output_dir / "token_manifest.json"
    if not trace_path.is_file() or not manifest_path.is_file():
        raise FileNotFoundError("Pinned token trace and manifest are required before embedding lookup")
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (
        trace.get("model_id") != MODEL_ID
        or trace.get("revision") != REVISION
        or trace.get("input_text") != INPUT_TEXT
        or trace.get("add_special_tokens") is not False
        or manifest.get("status") != "measured_unreviewed"
        or manifest.get("scope") != "tokenization_only"
        or manifest.get("trace_sha256") != sha256(trace_path)
    ):
        raise ValueError("Token trace provenance or checksum differs from pinned input")
    expected = [
        {
            "occurrence_id": f"PAM-001-TOK-{position + 1:03d}",
            "position": position,
            "token_id": token_id,
            "token_piece": pieces[position],
            "character_offsets": offsets[position],
            "source_span": INPUT_TEXT[offsets[position][0] : offsets[position][1]],
        }
        for position, token_id in enumerate(ids)
    ]
    if trace.get("tokens") != expected:
        raise ValueError("Measured token trace differs from embedding collector tokenization")
    return sha256(trace_path)


def collect(model_dir: Path, output_dir: Path) -> dict:
    files = {name: model_dir / name for name in REQUIRED_FILES}
    missing = [name for name, path in files.items() if not path.is_file()]
    if missing:
        raise FileNotFoundError(f"Incomplete pinned model snapshot: {missing}")
    hashes = {name: sha256(path) for name, path in files.items()}
    if hashes["model.safetensors"] != WEIGHT_SHA256:
        raise ValueError("Model weight hash differs from pinned repository metadata")
    for name, blob_id in GIT_BLOBS.items():
        if git_blob_sha1(files[name]) != blob_id:
            raise ValueError(f"{name} differs from pinned repository metadata")

    import torch
    import transformers
    from safetensors import safe_open
    from transformers import AutoModelForCausalLM, AutoTokenizer

    config = json.loads(files["config.json"].read_text(encoding="utf-8"))
    if config.get("vocab_size") != 49152 or config.get("hidden_size") != 576:
        raise ValueError("Unexpected model embedding dimensions")
    tokenizer = AutoTokenizer.from_pretrained(
        model_dir, use_fast=True, local_files_only=True
    )
    encoded = tokenizer(
        INPUT_TEXT,
        add_special_tokens=False,
        return_offsets_mapping=True,
        return_tensors="pt",
    )
    ids = encoded["input_ids"]
    token_ids = ids[0].tolist()
    offsets = encoded["offset_mapping"][0].tolist()
    validate_spans(INPUT_TEXT, token_ids, offsets)
    if tokenizer.decode(token_ids, clean_up_tokenization_spaces=False) != INPUT_TEXT:
        raise ValueError("Decoded tokens do not reproduce the exact input")
    pieces = tokenizer.convert_ids_to_tokens(token_ids)
    token_trace_sha256 = verify_token_evidence(output_dir, token_ids, pieces, offsets)
    model = AutoModelForCausalLM.from_pretrained(
        model_dir, local_files_only=True, dtype=torch.float32
    ).cpu().eval()
    layer = model.get_input_embeddings()
    if tuple(layer.weight.shape) != (49152, 576):
        raise ValueError("Loaded embedding table has unexpected shape")
    with torch.inference_mode():
        embeddings = layer(ids)
        torch.testing.assert_close(embeddings, layer.weight[ids], rtol=0, atol=0)
        if not torch.isfinite(embeddings).all():
            raise ValueError("Embedding trace contains non-finite values")
    with safe_open(str(files["model.safetensors"]), framework="pt", device="cpu") as source:
        weight = source.get_tensor("model.embed_tokens.weight")
    if weight.dtype != torch.bfloat16:
        raise ValueError("Pinned checkpoint embedding dtype changed")
    torch.testing.assert_close(layer.weight, weight.to(torch.float32), rtol=0, atol=0)
    torch.testing.assert_close(embeddings[0], weight[token_ids].to(torch.float32), rtol=0, atol=0)

    repeat_ids = tokenizer(
        " test test", add_special_tokens=False, return_tensors="pt"
    )["input_ids"]
    repeated = sorted(item for item in set(repeat_ids[0].tolist()) if (repeat_ids == item).sum().item() > 1)
    if not repeated:
        raise ValueError("Controlled repeated-token fixture did not repeat an ID")
    with torch.inference_mode():
        repeated_vectors = layer(repeat_ids)[0]
    for repeated_id in repeated:
        positions = (repeat_ids[0] == repeated_id).nonzero(as_tuple=True)[0].tolist()
        for position in positions[1:]:
            torch.testing.assert_close(
                repeated_vectors[positions[0]], repeated_vectors[position], rtol=0, atol=0
            )

    trace = {
        "schema_version": 1,
        "episode_id": "PAM-001",
        "model_id": MODEL_ID,
        "revision": REVISION,
        "input_text": INPUT_TEXT,
        "add_special_tokens": False,
        "device": "cpu",
        "dtype": "float32",
        "source_weight_dtype": "bfloat16",
        "embedding_table_shape": list(layer.weight.shape),
        "sequence_shape": list(embeddings.shape),
        "repeat_fixture": {
            "input_text": " test test",
            "token_ids": repeat_ids[0].tolist(),
            "repeated": [
                {
                    "token_id": repeated_id,
                    "positions": (repeat_ids[0] == repeated_id).nonzero(as_tuple=True)[0].tolist(),
                }
                for repeated_id in repeated
            ],
        },
        "tokens": [
            {
                "occurrence_id": f"PAM-001-TOK-{position + 1:03d}",
                "position": position,
                "token_id": token_id,
                "token_piece": pieces[position],
                "character_offsets": offsets[position],
                "source_span": INPUT_TEXT[offsets[position][0] : offsets[position][1]],
                "embedding": embeddings[0, position].tolist(),
            }
            for position, token_id in enumerate(token_ids)
        ],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    trace_path = output_dir / "embedding_trace.json"
    write_json_atomic(trace_path, trace)
    manifest = {
        "schema_version": 1,
        "status": "measured_unreviewed",
        "episode_id": "PAM-001",
        "model_id": MODEL_ID,
        "revision": REVISION,
        "source": f"https://huggingface.co/{MODEL_ID}/tree/{REVISION}",
        "reported_license": "apache-2.0",
        "files_sha256": hashes,
        "source_git_blob_ids": GIT_BLOBS,
        "source_weight_sha256": WEIGHT_SHA256,
        "trace_sha256": sha256(trace_path),
        "token_trace_sha256": token_trace_sha256,
        "runtime": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "transformers": transformers.__version__,
            "safetensors": __import__("safetensors").__version__,
        },
        "checks": [
            "exact_weight_file_hash",
            "exact_tokenizer_and_config_git_blob_ids",
            "exact_input_roundtrip",
            "token_trace_checksum_and_occurrences_match",
            "token_span_order_and_coverage",
            "expected_table_shape",
            "finite_vectors",
            "loaded_layer_matches_weight_file",
            "selected_rows_match_output_exactly",
            "repeated_id_selects_same_row",
        ],
        "limitations": [
            "Token offsets describe source spans, while token pieces use tokenizer notation.",
            "Embedding lookup is noncontextual; no generated response or attention was measured.",
            "Scientific interpretation and visual binding await independent review.",
        ],
    }
    write_json_atomic(output_dir / "trace_manifest.json", manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    manifest = collect(args.model_dir, args.output_dir)
    print(json.dumps({"trace_sha256": manifest["trace_sha256"], "status": manifest["status"]}))


if __name__ == "__main__":
    main()
