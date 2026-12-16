"""Collect a pinned PAM-001 tokenization trace without model weights."""

from __future__ import annotations

import argparse
import json
import platform
from pathlib import Path

from scripts.research.collect_pam_001_embedding import (
    GIT_BLOBS,
    INPUT_TEXT,
    MODEL_ID,
    REVISION,
    git_blob_sha1,
    sha256,
    validate_spans,
    write_json_atomic,
)


def collect_tokens(model_dir: Path, output_dir: Path) -> dict:
    files = {name: model_dir / name for name in GIT_BLOBS}
    missing = [name for name, path in files.items() if not path.is_file()]
    if missing:
        raise FileNotFoundError(f"Incomplete pinned tokenizer snapshot: {missing}")
    for name, blob_id in GIT_BLOBS.items():
        if git_blob_sha1(files[name]) != blob_id:
            raise ValueError(f"{name} differs from pinned repository metadata")

    import transformers
    import tokenizers
    from tokenizers import Tokenizer
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        model_dir, use_fast=True, local_files_only=True
    )
    encoded = tokenizer(
        INPUT_TEXT, add_special_tokens=False, return_offsets_mapping=True
    )
    ids = encoded["input_ids"]
    offsets = [list(pair) for pair in encoded["offset_mapping"]]
    validate_spans(INPUT_TEXT, ids, offsets)
    if tokenizer.decode(ids, clean_up_tokenization_spaces=False) != INPUT_TEXT:
        raise ValueError("Decoded tokens do not reproduce the exact input")
    direct = Tokenizer.from_file(str(model_dir / "tokenizer.json")).encode(
        INPUT_TEXT, add_special_tokens=False
    )
    if direct.ids != ids or [list(pair) for pair in direct.offsets] != offsets:
        raise ValueError("Direct tokenizer IDs or offsets differ from Transformers")
    vocab = json.loads((model_dir / "vocab.json").read_text(encoding="utf-8"))
    pieces = tokenizer.convert_ids_to_tokens(ids)
    if any(vocab.get(piece) != token_id for piece, token_id in zip(pieces, ids)):
        raise ValueError("Token IDs differ from the pinned vocabulary")
    tokens = [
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
    output_dir.mkdir(parents=True, exist_ok=True)
    trace_path = output_dir / "token_trace.json"
    trace = {
        "schema_version": 1,
        "episode_id": "PAM-001",
        "model_id": MODEL_ID,
        "revision": REVISION,
        "input_text": INPUT_TEXT,
        "add_special_tokens": False,
        "tokens": tokens,
    }
    write_json_atomic(trace_path, trace)
    manifest = {
        "schema_version": 1,
        "status": "measured_unreviewed",
        "scope": "tokenization_only",
        "episode_id": "PAM-001",
        "model_id": MODEL_ID,
        "revision": REVISION,
        "source": f"https://huggingface.co/{MODEL_ID}/tree/{REVISION}",
        "source_git_blob_ids": GIT_BLOBS,
        "files_sha256": {name: sha256(path) for name, path in files.items()},
        "trace_sha256": sha256(trace_path),
        "runtime": {
            "python": platform.python_version(),
            "transformers": transformers.__version__,
            "tokenizers": tokenizers.__version__,
        },
        "checks": [
            "exact_tokenizer_and_config_git_blob_ids",
            "exact_input_roundtrip",
            "token_span_order_and_coverage",
            "direct_tokenizer_ids_and_offsets_match",
            "vocabulary_entries_match_ids",
        ],
        "limitations": [
            "Token pieces use tokenizer notation; source spans identify visible characters.",
            "No model weights or embeddings were loaded or measured.",
            "Claim interpretation and visual binding await independent review.",
        ],
    }
    write_json_atomic(output_dir / "token_manifest.json", manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    result = collect_tokens(args.model_dir, args.output_dir)
    print(json.dumps({"status": result["status"], "trace_sha256": result["trace_sha256"]}))


if __name__ == "__main__":
    main()
