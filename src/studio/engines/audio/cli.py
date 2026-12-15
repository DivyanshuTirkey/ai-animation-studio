"""Commands for the local soundtrack workflow."""

import json
import os
import platform
import shutil
import tempfile
import uuid
from pathlib import Path

from studio.backends.ffmpeg.media import MediaError, _run


def configure(parser):
    commands = parser.add_subparsers(dest="audio_action", required=True)
    commands.add_parser("doctor")
    for action in ("synthesize", "ingest", "approve", "search", "validate", "mix", "master"):
        command = commands.add_parser(action)
        if action != "master":
            command.add_argument("--library", type=Path, default=Path("cache/audio/library"))
        if action in ("validate", "mix", "master"):
            command.add_argument("--mode", choices=("draft", "publish"), default="draft")
    synth = commands.choices["synthesize"]
    synth.add_argument("--preset", required=True)
    synth.add_argument("--seed", type=int, default=42)
    ingest = commands.choices["ingest"]
    ingest.add_argument("--file", type=Path, required=True)
    ingest.add_argument("--metadata", type=Path, required=True)
    approve = commands.choices["approve"]
    approve.add_argument("--asset-id", required=True)
    approve.add_argument("--reviewer", required=True)
    approve.add_argument("--license-evidence")
    approve.add_argument("--attribution", default="")
    commands.choices["search"].add_argument("--tag")
    for action in ("validate", "mix"):
        commands.choices[action].add_argument("--cue-sheet", type=Path, required=True)
    mix = commands.choices["mix"]
    mix.add_argument("--output", type=Path, default=Path("output/audio"))
    master = commands.choices["master"]
    master.add_argument("--mix", type=Path, required=True)
    master.add_argument("--output", type=Path, default=Path("output/audio"))
    master.add_argument("--picture", type=Path)
    master.add_argument("--listening-review", type=Path)
    master.add_argument("--loudness", type=float, default=-14)


def _doctor():
    import sys

    import numpy
    import scipy

    free = shutil.disk_usage(Path.cwd()).free
    programs = {tool: _run(tool, "-version").decode().splitlines()[0] for tool in ("ffmpeg", "ffprobe")}
    try:
        gpu = _run("nvidia-smi", "--query-gpu=name,driver_version,memory.total,memory.free",
                   "--format=csv,noheader").decode().strip()
    except (OSError, MediaError) as error:
        gpu = f"Unavailable from this process: {error}"
    return {"os": platform.platform(), "python": sys.version.split()[0], "logical_cpus": os.cpu_count(),
            "workspace_free_bytes": free, "gpu": gpu, **programs,
            "numpy": numpy.__version__, "scipy": scipy.__version__}


def _mix(args, buses, locked, records):
    import numpy as np

    from studio.engines.audio import assets

    parent = args.output.resolve() / locked["episode_id"]
    parent.mkdir(parents=True, exist_ok=True)
    final = parent / f"mix-{uuid.uuid4().hex[:10]}"
    with tempfile.TemporaryDirectory(dir=parent, prefix=".mix-") as tmp:
        stage = Path(tmp)
        stems = {}
        for name, audio in buses.items():
            target = stage / f"{name}.wav"
            assets.write_wav(target, audio)
            stems[name] = {"file": target.name, "sha256": assets.digest(target)}
        premaster = stage / "premaster.wav"
        assets.write_wav(premaster, sum(buses.values()), "pcm_f32le")
        cue_path = stage / "locked-cues.json"
        asset_path = stage / "assets.json"
        assets.write_json(cue_path, locked)
        assets.write_json(asset_path, records)
        assets.write_json(stage / "mix.json", {
            "mode": args.mode, "duration_samples": locked["duration_samples"], "stems": stems,
            "premaster": {"file": premaster.name, "sha256": assets.digest(premaster)},
            "locked_cues_sha256": assets.digest(cue_path), "assets_sha256": assets.digest(asset_path),
            "peak_by_bus": {name: float(np.max(np.abs(audio))) for name, audio in buses.items()},
        })
        stage.rename(final)
    return final


def _master(args):
    from studio.engines.audio import assets
    from studio.engines.audio.mastering.delivery import master, mux
    from studio.engines.audio.mixing.timeline import number

    loudness = number(args.loudness, "loudness", -24, -10)
    cue_path = args.mix / "locked-cues.json"
    asset_path = args.mix / "assets.json"
    locked = assets.read_json(cue_path)
    records = assets.read_json(asset_path)
    mix = assets.read_json(args.mix / "mix.json")
    premaster = args.mix / "premaster.wav"
    if (mix["premaster"]["sha256"] != assets.digest(premaster)
            or mix.get("locked_cues_sha256") != assets.digest(cue_path)
            or mix.get("assets_sha256") != assets.digest(asset_path)
            or mix["duration_samples"] != locked["duration_samples"]):
        raise ValueError("Premaster, cue sheet or asset manifest no longer matches the mix. Rebuild it first.")
    review = None
    if args.mode == "publish":
        if mix["mode"] != "publish":
            raise ValueError("Publish mastering requires a publish-mode mix")
        assets.check_review(locked["narration"], "Narration", "publish")
        for asset_id, record in records.items():
            assets.check_review(record, asset_id, "publish")
        if not args.listening_review:
            raise ValueError("Publish mastering requires --listening-review for the exact master")
        review = assets.read_json(args.listening_review)
        if review.get("status") != "approved" or not str(review.get("reviewer") or "").strip():
            raise ValueError("Listening review must identify the reviewer and confirm approval")
    parent = args.output.resolve() / assets.identifier(locked["episode_id"], "episode_id")
    parent.mkdir(parents=True, exist_ok=True)
    final = parent / f"master-{uuid.uuid4().hex[:10]}"
    with tempfile.TemporaryDirectory(dir=parent, prefix=".master-") as tmp:
        stage = Path(tmp)
        wav = stage / "master.wav"
        target = stage / "preview.mp4"
        for ceiling in (-1.2, -1.9, -2.6):
            qc = master(premaster, wav, locked["duration_samples"], loudness=loudness, ceiling=ceiling)
            if not args.picture:
                break
            qc["mux"] = mux(args.picture, wav, target, locked)
            if (qc["mux"]["true_peak_dbtp"] <= -1
                    and abs(qc["mux"]["integrated_lufs"] - loudness) <= 1):
                break
            target.unlink()
            wav.unlink()
        else:
            raise ValueError("Encoded mix failed loudness/peak checks at all tested ceilings")
        sha = assets.digest(wav)
        if review and review.get("master_sha256") != sha:
            raise ValueError("Listening review does not match these master bytes")
        qc.update({"mode": args.mode, "master_sha256": sha,
                   "listening_review": review or {"status": "pending"},
                   "publishable": args.mode == "publish", "missing_cues": []})
        assets.write_json(stage / "qc.json", qc)
        assets.write_json(stage / "export-review.json", {
            "attribution": {label: record["rights"]["attribution"] for label, record in
                            {**records, "narration": locked["narration"]}.items()
                            if record["rights"].get("attribution")},
            "ai_disclosure": "Review current platform rules before upload",
            "model_sources": {label: record.get("source") for label, record in records.items()},
        })
        shutil.copyfile(args.mix / "locked-cues.json", stage / "locked-cues.json")
        shutil.copyfile(args.mix / "assets.json", stage / "assets.json")
        stage.rename(final)
    return final


def run(args):
    try:
        from studio.engines.audio import assets
        from studio.engines.audio.mixing.timeline import resolve
    except ModuleNotFoundError as error:
        if error.name not in {"numpy", "scipy"}:
            raise
        raise ValueError("Install the audio extras using python -m pip install -e '.[audio]'") from error

    action = args.audio_action
    if action == "doctor":
        return json.dumps(_doctor(), indent=2)
    if action == "synthesize":
        return assets.generate(args.preset, args.seed, args.library)
    if action == "ingest":
        return assets.ingest(args.file, assets.read_json(args.metadata), args.library)
    if action == "approve":
        return assets.approve(args.asset_id, args.library, args.reviewer, args.license_evidence, args.attribution)
    if action == "search":
        matches = []
        for path in sorted((args.library / "records").glob("*.json")):
            record = assets.read_json(path)
            if not args.tag or args.tag in record.get("tags", []):
                matches.append({**record, "preview": str(args.library.resolve() / record["path"])})
        return json.dumps(matches, indent=2)
    if action == "master":
        return _master(args)
    buses, locked, records = resolve(args.cue_sheet, args.library, args.mode)
    if action == "validate":
        return json.dumps({"valid": True, "duration_samples": locked["duration_samples"],
                           "cues": len(locked["cues"]), "assets": len(records)}, indent=2)
    return _mix(args, buses, locked, records)
