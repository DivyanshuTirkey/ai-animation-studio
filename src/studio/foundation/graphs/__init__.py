"""Deterministic dependency ordering for production jobs."""

from collections.abc import Mapping, Iterable

from studio.foundation.contracts import stable_id


def topological_order(dependencies: Mapping[str, Iterable[str]]) -> tuple[str, ...]:
    graph = {stable_id(job): set(prerequisites) for job, prerequisites in dependencies.items()}
    for job, prerequisites in graph.items():
        for prerequisite in prerequisites:
            stable_id(prerequisite)
            if prerequisite not in graph:
                raise ValueError(f"{job} has unknown dependency: {prerequisite}")
    incoming = {job: len(prerequisites) for job, prerequisites in graph.items()}
    ready = sorted(job for job, count in incoming.items() if count == 0)
    result = []
    while ready:
        job = ready.pop(0)
        result.append(job)
        for other in sorted(graph):
            if job in graph[other]:
                graph[other].remove(job)
                incoming[other] -= 1
                if incoming[other] == 0:
                    ready.append(other)
                    ready.sort()
    if len(result) != len(graph):
        raise ValueError("production dependency cycle detected")
    return tuple(result)
