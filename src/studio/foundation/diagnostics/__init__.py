"""Structured findings returned by production checks."""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Diagnostic:
    code: str
    level: str
    message: str
    artifact_id: str | None = None

    def __post_init__(self) -> None:
        if not self.code or not self.message:
            raise ValueError("diagnostic code and message are required")
        if self.level not in ("info", "warning", "error"):
            raise ValueError("invalid diagnostic level")


class DiagnosticReport:
    def __init__(self) -> None:
        self._findings: list[Diagnostic] = []

    def add(self, finding: Diagnostic) -> None:
        self._findings.append(finding)

    @property
    def has_errors(self) -> bool:
        return any(item.level == "error" for item in self._findings)

    def to_dict(self) -> dict:
        return {"findings": [asdict(item) for item in self._findings],
                "has_errors": self.has_errors}
