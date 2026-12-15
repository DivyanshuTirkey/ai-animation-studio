"""Small, versioned references shared by production artifacts."""

import re
from dataclasses import dataclass


_ID = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")


def stable_id(value: str) -> str:
    if not isinstance(value, str) or _ID.fullmatch(value) is None:
        raise ValueError("ID must be lowercase words or numbers separated by hyphens")
    return value


@dataclass(frozen=True)
class ArtifactRef:
    artifact_id: str
    revision: int

    def __post_init__(self) -> None:
        stable_id(self.artifact_id)
        if type(self.revision) is not int or self.revision < 1:
            raise ValueError("revision must be a positive integer")
