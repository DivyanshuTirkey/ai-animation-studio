"""Minimal validated job representation for the production compiler."""

from dataclasses import dataclass

from studio.foundation.contracts import ArtifactRef, stable_id
from studio.foundation.graphs import topological_order


@dataclass(frozen=True)
class JobSpec:
    job_id: str
    kind: str
    dependencies: tuple[str, ...]
    inputs: tuple[ArtifactRef, ...]

    def __post_init__(self) -> None:
        stable_id(self.job_id)
        stable_id(self.kind)
        for item in self.dependencies:
            stable_id(item)
        if len(set(self.dependencies)) != len(self.dependencies):
            raise ValueError("duplicate job dependency")


@dataclass(frozen=True)
class ProductionIR:
    version: int
    jobs: tuple[JobSpec, ...]

    def __post_init__(self) -> None:
        if type(self.version) is not int or self.version < 1:
            raise ValueError("IR version must be a positive integer")
        ids = [job.job_id for job in self.jobs]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate job ID")
        self.ordered_jobs()

    def ordered_jobs(self) -> tuple[JobSpec, ...]:
        indexed = {job.job_id: job for job in self.jobs}
        return tuple(indexed[job_id] for job_id in topological_order(
            {job.job_id: job.dependencies for job in self.jobs}
        ))
