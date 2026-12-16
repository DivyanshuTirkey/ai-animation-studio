"""Protect source-span and checksum validation for measured PAM traces."""

import hashlib
from unittest.mock import patch

import pytest

from scripts.research.collect_pam_001_embedding import (
    collect,
    git_blob_sha1,
    sha256,
    validate_spans,
    verify_token_evidence,
    write_json_atomic,
)
from scripts.research.collect_pam_001_tokens import collect_tokens
from scripts.research.validate_pam_001_embedding import validate_structure
from scripts.research.render_pam_001_lookup_preview import binding
from scripts.research.prepare_pam_001_hyperframes import prepare


def test_exact_token_span_partition() -> None:
    validate_spans("ab cd", [4, 8], [[0, 2], [2, 5]])


@pytest.mark.parametrize(
    "offsets",
    [[], [[0, 2], [1, 5]], [[0, 2], [3, 5]], [[0, 2], [2, 4]]],
)
def test_reject_invalid_token_spans(offsets: list[list[int]]) -> None:
    with pytest.raises(ValueError):
        validate_spans("ab cd", [4, 8], offsets)


def test_hash_is_file_content_hash(tmp_path) -> None:
    artifact = tmp_path / "checkpoint.bin"
    artifact.write_bytes(b"real checkpoint bytes")
    assert sha256(artifact) == hashlib.sha256(b"real checkpoint bytes").hexdigest()
    artifact.write_bytes(b"changed checkpoint bytes")
    assert sha256(artifact) != hashlib.sha256(b"real checkpoint bytes").hexdigest()


def test_git_blob_id(tmp_path) -> None:
    artifact = tmp_path / "config.json"
    artifact.write_bytes(b"hello\n")
    assert git_blob_sha1(artifact) == "ce013625030ba8dba906f756967f9e9ca394464a"


def test_incomplete_snapshot_is_rejected_before_model_load(tmp_path) -> None:
    with pytest.raises(FileNotFoundError, match="Incomplete pinned model snapshot"):
        collect(tmp_path, tmp_path / "output")
    assert not (tmp_path / "output").exists()


def test_incomplete_tokenizer_is_rejected_before_runtime_load(tmp_path) -> None:
    with pytest.raises(FileNotFoundError, match="Incomplete pinned tokenizer snapshot"):
        collect_tokens(tmp_path, tmp_path / "output")
    assert not (tmp_path / "output").exists()


def test_invalid_trace_cannot_replace_valid_artifact(tmp_path) -> None:
    artifact = tmp_path / "trace.json"
    write_json_atomic(artifact, {"status": "valid"})
    before = artifact.read_bytes()
    with pytest.raises(ValueError):
        write_json_atomic(artifact, {"embedding": float("nan")})
    assert artifact.read_bytes() == before


def test_embedding_requires_matching_measured_token_trace(tmp_path) -> None:
    from scripts.research.collect_pam_001_embedding import INPUT_TEXT, MODEL_ID, REVISION

    offsets = [[0, 4], [4, 7], [7, 20], [20, 21]]
    ids = [10, 20, 30, 40]
    pieces = ["What", "Ġis", "Ġintelligence", "?"]
    with pytest.raises(FileNotFoundError):
        verify_token_evidence(tmp_path, ids, pieces, offsets)
    trace = {
        "model_id": MODEL_ID,
        "revision": REVISION,
        "input_text": INPUT_TEXT,
        "add_special_tokens": False,
        "tokens": [
            {
                "occurrence_id": f"PAM-001-TOK-{position + 1:03d}",
                "position": position,
                "token_id": ids[position],
                "token_piece": pieces[position],
                "character_offsets": offsets[position],
                "source_span": INPUT_TEXT[start:end],
            }
            for position, (start, end) in enumerate(offsets)
        ],
    }
    trace_path = tmp_path / "token_trace.json"
    write_json_atomic(trace_path, trace)
    write_json_atomic(
        tmp_path / "token_manifest.json",
        {"status": "measured_unreviewed", "scope": "tokenization_only", "trace_sha256": sha256(trace_path)},
    )
    assert verify_token_evidence(tmp_path, ids, pieces, offsets) == sha256(trace_path)
    with pytest.raises(ValueError, match="differs"):
        verify_token_evidence(tmp_path, ids[:-1] + [41], pieces, offsets)


def test_independent_trace_structure_rejects_wrong_vector() -> None:
    from scripts.research.validate_pam_001_embedding import MODEL_ID, REVISION, TEXT

    token = {
        "occurrence_id": "PAM-001-TOK-001",
        "position": 0,
        "token_id": 1,
        "token_piece": TEXT,
        "character_offsets": [0, len(TEXT)],
        "source_span": TEXT,
    }
    metadata = {
        "episode_id": "PAM-001",
        "model_id": MODEL_ID,
        "revision": REVISION,
        "input_text": TEXT,
        "add_special_tokens": False,
    }
    tokens = dict(metadata, tokens=[token])
    embeddings = dict(
        metadata,
        embedding_table_shape=[49152, 576],
        sequence_shape=[1, 1, 576],
        tokens=[dict(token, embedding=[0.0] * 576)],
    )
    validate_structure(embeddings, tokens)
    embeddings["tokens"][0]["embedding"][7] = float("nan")
    with pytest.raises(ValueError, match="non-finite"):
        validate_structure(embeddings, tokens)


def test_scene_binding_requires_matching_validation_digest(tmp_path) -> None:
    trace = {
        "input_text": "What is intelligence?",
        "embedding_table_shape": [49152, 576],
        "tokens": [
            {"position": 0, "source_span": "What"},
            {"position": 1, "source_span": " is"},
            {
                "occurrence_id": "PAM-001-TOK-003",
                "position": 2,
                "source_span": " intelligence",
                "token_id": 5290,
                "embedding": [0.0] * 576,
            },
            {"position": 3, "source_span": "?"},
        ],
    }
    trace_path = tmp_path / "embedding_trace.json"
    write_json_atomic(trace_path, trace)
    write_json_atomic(tmp_path / "trace_manifest.json", {"trace_sha256": sha256(trace_path)})
    report_path = tmp_path / "validation_report.json"
    write_json_atomic(
        report_path,
        {"status": "passed_unreviewed", "trace_sha256": sha256(trace_path)},
    )
    assert binding(tmp_path)["selected_token_id"] == 5290
    write_json_atomic(
        report_path,
        {"status": "passed_unreviewed", "trace_sha256": "wrong"},
    )
    with pytest.raises(ValueError, match="matching validated"):
        binding(tmp_path)


def test_hyperframes_project_uses_bound_occurrences_and_values(tmp_path) -> None:
    scene = {
        "trace_sha256": "measured-trace",
        "validation_report_sha256": "validated-report",
        "selected_position": 1,
        "selected_token_id": 5290,
        "visible_values": [0.125] * 8,
        "occurrences": [
            {"position": 0, "source_span": "What"},
            {"position": 1, "source_span": " intelligence"},
        ],
    }
    with patch("scripts.research.prepare_pam_001_hyperframes.binding", return_value=scene):
        record = prepare(tmp_path / "trace", tmp_path / "project")
    markup = (tmp_path / "project" / "index.html").read_text()
    assert record["frames"] == 240
    assert "·intelligence" in markup
    assert "ROW 5290" in markup
    assert "+0.125" in markup
    assert 'window.__timelines["main"] = tl' in markup
    assert "__TOKEN_ID__" not in markup
