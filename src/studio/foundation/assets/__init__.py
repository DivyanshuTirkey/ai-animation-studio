"""Stable local asset records with source and integrity evidence."""

import hashlib
from dataclasses import dataclass
from pathlib import Path

from studio.foundation.contracts import stable_id


@dataclass(frozen=True)
class AssetRecord:
    asset_id: str
    path: Path
    sha256: str
    source: str
    rights_status: str

    def __post_init__(self) -> None:
        stable_id(self.asset_id)
        if len(self.sha256) != 64 or any(c not in "0123456789abcdef" for c in self.sha256):
            raise ValueError("sha256 must be a lowercase hex digest")
        if not self.source.strip():
            raise ValueError("asset source is required")
        if self.rights_status not in ("pending", "approved", "rejected"):
            raise ValueError("invalid rights status")

    def verify(self) -> bool:
        digest = hashlib.sha256()
        with Path(self.path).open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest() == self.sha256
