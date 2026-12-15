"""Protect source-span and checksum validation for measured PAM traces."""

import hashlib

import pytest

from scripts.research.collect_pam_001_embedding import (
    collect,
    git_blob_sha1,
    sha256,
    validate_spans,
    write_json_atomic,
)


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


def test_invalid_trace_cannot_replace_valid_artifact(tmp_path) -> None:
    artifact = tmp_path / "trace.json"
    write_json_atomic(artifact, {"status": "valid"})
    before = artifact.read_bytes()
    with pytest.raises(ValueError):
        write_json_atomic(artifact, {"embedding": float("nan")})
    assert artifact.read_bytes() == before
