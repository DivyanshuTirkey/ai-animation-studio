"""Serial DAG execution with durable checkpoints and verified artifact reuse."""

import hashlib
import json
import tempfile
import time
import uuid
from pathlib import Path

from studio.foundation.ir import ProductionIR
from studio.foundation.assets import digest as checksum
from studio.foundation.storage import write_json_atomic


def fingerprint(value) -> str:
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


def latest(root: Path) -> dict | None:
    if not (root / "latest.json").exists():
        return None
    return json.loads((root / "latest.json").read_text(encoding="utf-8"))


def _verified(root, record, key):
    if not record or record.get("state") not in ("completed", "cached") or record.get("key") != key:
        return False
    try:
        directory = (root / record["directory"]).resolve()
        if not directory.is_relative_to(root.resolve()) or not record["files"]:
            return False
        return all(Path(name).name == name and checksum(directory / name) == digest
                   for name, digest in record["files"].items())
    except (KeyError, OSError):
        return False


def execute(root: Path, graph: ProductionIR, plan: dict, run_job, *,
            resume=False, changed_only=False, retries=0) -> dict:
    """Each handler writes its outputs into a private directory and receives verified inputs."""
    if retries < 0 or (resume and changed_only):
        raise ValueError("invalid retry or reuse options")
    previous = latest(root) if resume or changed_only else None
    if resume and (not previous or previous["plan_hash"] != fingerprint(plan)):
        raise ValueError("no matching build to resume. Use --changed-only for revised inputs")
    build_id = uuid.uuid4().hex
    directory = root / "runs" / build_id
    directory.mkdir(parents=True)
    jobs = graph.ordered_jobs()
    records = {job.job_id: {"state": "pending", "attempts": 0} for job in jobs}
    state = {"version": 1, "id": build_id, "started_ns": time.time_ns(), "state": "running",
             "plan_hash": fingerprint(plan), "plan": plan, "jobs": records,
             "previous": previous["id"] if previous else None, "approval": "pending"}

    def save():
        write_json_atomic(directory / "state.json", state)
        write_json_atomic(root / "latest.json", state)

    save()
    for job in jobs:
        name = job.job_id
        record = records[name]
        inputs = {dep: records[dep] for dep in job.dependencies}
        key = fingerprint([plan["keys"][name], [(dep, item["key"], item["files"])
                                               for dep, item in inputs.items()]])
        record["key"] = key
        prior = previous["jobs"].get(name) if previous else None
        if _verified(root, prior, key):
            record.update(state="cached", directory=prior["directory"], files=prior["files"])
            save()
            continue
        paths = {dep: root / item["directory"] for dep, item in inputs.items()}
        for attempt in range(retries + 1):
            record.update(state="running", attempts=attempt + 1, started_ns=time.time_ns())
            save()
            try:
                with tempfile.TemporaryDirectory(dir=directory) as staging:
                    stage = Path(staging)
                    run_job(job, stage, paths)
                    files = {p.name: checksum(p) for p in stage.iterdir() if p.is_file()}
                    if not files:
                        raise ValueError("job produced no files")
                    target = directory / name
                    stage.rename(target)
            except (Exception, KeyboardInterrupt) as error:
                record.setdefault("errors", []).append(str(error) or type(error).__name__)
                if attempt < retries and isinstance(error, Exception):
                    continue
                record["state"] = state["state"] = "failed"
                save()
                if isinstance(error, KeyboardInterrupt):
                    raise
                raise ValueError(f"{name} failed: {error}") from error
            record.update(state="completed", directory=str(target.relative_to(root)), files=files,
                          elapsed_ns=time.time_ns() - record["started_ns"])
            save()
            break
    state.update(state="completed", finished_ns=time.time_ns())
    if previous and previous["plan_hash"] == state["plan_hash"] and all(
            item["state"] == "cached" for item in records.values()):
        state["approval"] = previous["approval"]
    save()
    return state
