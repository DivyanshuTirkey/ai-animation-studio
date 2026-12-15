"""Local audition, benchmark and approval commands for The Grand How."""

import hashlib
import json
import os
import platform
import shutil
import statistics
import subprocess
import tempfile
import threading
import wave
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

from studio.backends.ffmpeg.media import MediaError, _run
from studio.engines.voice.synthesis import qwen_worker
from studio.engines.voice.synthesis.qwen import QwenVoice


VOICE_ID = "TGH-N01"
REVISION = "v1"
LAB = Path("output/voice/TGH-N01/v1")
PYTHON = Path("cache/venvs/qwen3-tts/bin/python")
MODEL_DIRS = {"design": Path("cache/models/qwen3-tts-voice-design"),
              "base": Path("cache/models/qwen3-tts-1.7b-base")}
CHECKPOINTS = {
    "design": ("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", "5ecdb67327fd37bb2e042aab12ff7391903235d3",
               "391e8db219f292c515297cdceeb43e4eae67cdde35fa57e79a6a8a532fca0522"),
    "base": ("Qwen/Qwen3-TTS-12Hz-1.7B-Base", "fd4b254389122332181a7c3db7f27e918eec64e3",
             "38fc7fc51c5e776e840414b6fd443962e9411b9654888fd7913e4da643cb857c"),
}
AUDITION = (
    "You tap a button. Somewhere, on the other side of the planet, a phone lights up. "
    "It feels effortless. But behind that simple moment lies a remarkable network of machines. "
    "Your message becomes digital information, travelling as signals through networks of routers, "
    "servers and, on some journeys, cables beneath the ocean. How does it all work? "
    "This is The Grand How. Everything has a how."
)
COMPARISON = {
    "hook": "You tap a button. Somewhere far away, another phone lights up.",
    "technical": (
        "Encryption protects the message. Your router forwards packets using T C P, over I P. "
        "D N S finds the address. H T T P S secures the connection. Wi-Fi carries electromagnetic "
        "signals to the router, and fibre optic links carry information as light. "
        "A local address might be one nine two dot one six eight dot one dot one. "
        "Each protocol does its part in milliseconds."
    ),
    "closing": "Next time you tap send, think of all the machines quietly doing their part. Everything has a how.",
}
DESCRIPTIONS = (
    "A warm male documentary narrator in his mid-thirties, medium-low register, clear international "
    "English, measured conversational pacing, restrained wonder and precise technical articulation.",
    "A thoughtful male narrator in his early forties, rich low register, lightly British English, "
    "small natural pauses and an intimate sense of mystery.",
    "A curious male narrator in his early thirties, clear neutral American English, medium register, "
    "nimble conversational rhythm and soft emphasis on discoveries.",
    "A composed male narrator in his fifties, lower register with a little texture, clear international "
    "English, breathing room and quiet confidence.",
    "A warm male narrator in his late thirties with a light Indian English accent, medium-low register, "
    "natural phrasing, clear consonants and understated suspense.",
    "An approachable male narrator in his early forties, rounded midrange, light British English, "
    "noticeable variation between short hooks and patient explanations, with a gentle close.",
)


def configure(parser):
    commands = parser.add_subparsers(dest="voice_action", required=True)
    for action in ("doctor", "design", "compare", "benchmark"):
        command = commands.add_parser(action)
        command.add_argument("--qwen-python", type=Path, default=PYTHON)
        command.add_argument("--output", type=Path, default=LAB)
        if action != "doctor":
            command.add_argument("--qwen-model", type=Path)
    commands.choices["compare"].add_argument("--transcripts", type=Path, required=True,
                                             help="JSON object of verified transcripts keyed by candidate ID")
    benchmark = commands.choices["benchmark"]
    benchmark.add_argument("--reference", type=Path, required=True)
    benchmark.add_argument("--transcript", type=Path, required=True)
    approve = commands.add_parser("approve-voice")
    approve.add_argument("--take", choices=tuple(f"candidate-{i:02d}" for i in range(1, 7)), required=True)
    approve.add_argument("--output", type=Path, default=LAB)
    approve.add_argument("--library", type=Path, default=Path("libraries/voices"))


def _write_json(path, data):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write("\n")
    Path(handle.name).replace(path)


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _checkpoint(model, kind):
    name, revision, expected = CHECKPOINTS[kind]
    weights = model / "model.safetensors"
    if not weights.is_file():
        raise MediaError(f"Missing official {name} weights at {weights}")
    actual = _sha(weights)
    if actual != expected:
        raise MediaError(f"Checkpoint SHA-256 mismatch at {weights}. Expected {name} revision {revision}.")
    tokenizer = model / "speech_tokenizer/model.safetensors"
    expected_tokenizer = "836b7b357f5ea43e889936a3709af68dfe3751881acefe4ecf0dbd30ba571258"
    if not tokenizer.is_file() or _sha(tokenizer) != expected_tokenizer:
        raise MediaError(f"Missing or mismatched official speech tokenizer at {tokenizer}")
    return {"id": name, "revision": revision, "license": "Apache-2.0", "sha256": actual,
            "tokenizer_sha256": expected_tokenizer}


def doctor(python, output):
    raw = _run(str(python.absolute()), qwen_worker.__file__, "--doctor", "cuda").decode()
    runtime = next((json.loads(line[9:]) for line in raw.splitlines() if line.startswith("AISTUDIO:")), None)
    if runtime is None:
        raise MediaError("Qwen CUDA check returned no runtime details")
    report = {
        **runtime,
        "os": platform.platform(),
        "driver": _run("nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader").decode().strip(),
        "tools": {tool: _run(tool, "-version").decode().splitlines()[0] for tool in ("ffmpeg", "ffprobe")},
        "packages": json.loads(_run(str(python.absolute()), "-c",
            "from importlib.metadata import distributions; import json; "
            "print(json.dumps(sorted((d.metadata['Name'], d.version) for d in distributions())))")),
    }
    target = output / "doctor.json"
    _write_json(target, report)
    return target


def _take(session, text, path, seed, instruction=None, *, attempts=3):
    failures = []
    for attempt in range(attempts):
        used_seed = seed + attempt
        with tempfile.TemporaryDirectory(dir=path.parent) as temporary:
            pending = Path(temporary) / "take.wav"
            try:
                stats = session.generate(text, pending, seed=used_seed, instruction=instruction)
                with wave.open(str(pending)) as wav:
                    if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getnframes()) != (
                        1, 3, stats["sample_rate"], stats["samples"]
                    ):
                        raise MediaError("Expected mono PCM24 at the sample rate returned by Qwen")
                pending.replace(path)
                duration = stats["samples"] / stats["sample_rate"]
                return {**stats, "file": path.name, "sha256": _sha(path), "seed": used_seed,
                        "duration_seconds": duration, "real_time_factor": stats["seconds"] / duration,
                        "earlier_failures": failures}
            except MediaError as error:
                # An OOM needs a new process before retrying.
                if "out of memory" in str(error).lower():
                    raise
                failures.append(str(error))
    raise MediaError(f"{path.name} failed after {attempts} attempt(s): {' | '.join(failures)}")


def design(voice, output, checkpoint):
    pending = [index for index in range(1, 7)
               if not (output / f"candidate-{index:02d}" / "design.json").is_file()]
    if not pending:
        return output
    readings = []
    with _sample_gpu(readings), tempfile.TemporaryDirectory() as work, voice.open(Path(work)) as session:
        for index in pending:
            description = DESCRIPTIONS[index - 1]
            folder = output / f"candidate-{index:02d}"
            folder.mkdir(exist_ok=True)
            result = _take(session, AUDITION, folder / "reference.wav", 74000 + index * 10, description)
            _write_json(folder / "design.json", {
                "voice_id": VOICE_ID, "revision": REVISION, "approval_status": "candidate",
                "language": "English", "design_description": description, "script": AUDITION,
                "source": checkpoint, "runtime": session.runtime, "audio": result,
            })
            print(folder / "reference.wav", flush=True)
    _write_json(output / "design-run.json", {"model": checkpoint, "runtime": session.runtime,
                                             "peak_sampled_gpu_mib": max(readings, default=None)})
    return output


def compare(voice, output, checkpoint, transcripts):
    for candidate, transcript in sorted(transcripts.items()):
        if candidate not in [f"candidate-{i:02d}" for i in range(1, 7)]:
            raise ValueError(f"Unknown candidate: {candidate}")
        if not isinstance(transcript, str) or not transcript.strip():
            raise ValueError(f"Verified transcript required for {candidate}")
        folder = output / candidate
        reference = folder / "reference.wav"
        design_record = _read_json(folder / "design.json")
        if _sha(reference) != design_record["audio"]["sha256"]:
            raise MediaError(f"Reference WAV changed for {candidate}")
        clone = replace(voice, reference=reference, transcript=transcript.strip())
        with tempfile.TemporaryDirectory() as work, clone.open(Path(work)) as session:
            audio = [_take(session, text, folder / f"clone-{label}.wav", 75000 + index * 10)
                     for index, (label, text) in enumerate(COMPARISON.items())]
            _write_json(folder / "comparison.json", {
                "transcript": clone.transcript, "reference_sha256": _sha(reference),
                "model": checkpoint, "runtime": session.runtime, "audio": audio,
                "passages": COMPARISON,
            })
    return output


@contextmanager
def _sample_gpu(readings):
    stop = threading.Event()

    def sample():
        while not stop.is_set():
            try:
                result = _run("nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits")
                readings.append(sum(map(int, result.decode().splitlines())))
            except (MediaError, ValueError, OSError):
                return
            stop.wait(0.25)

    thread = threading.Thread(target=sample, daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join()


def benchmark(voice, output, checkpoint):
    path = Path(tempfile.mkdtemp(dir=output, prefix="benchmark-"))
    readings, groups = [], []
    passages = (COMPARISON["hook"], COMPARISON["hook"] + " " + COMPARISON["closing"], COMPARISON["technical"])
    for nominal, text in zip((5, 15, 30), passages):
        block = {"nominal_seconds": nominal, "text": text, "runs": []}
        groups.append(block)
        try:
            with _sample_gpu(readings), tempfile.TemporaryDirectory() as work, voice.open(Path(work)) as session:
                block["runtime"] = session.runtime
                for i in range(4):
                    take = _take(session, text, path / f"{nominal}s-{i}.wav", 76000 + nominal * 100 + i * 10)
                    block["runs"].append(take)
            warm = [row["real_time_factor"] for row in block["runs"][1:]]
            block.update(warm_median_rtf=statistics.median(warm), warm_worst_rtf=max(warm))
        except MediaError as error:
            block["error"] = str(error)
            if "out of memory" in str(error).lower():
                short_text = COMPARISON["hook"].split(". ", 1)[0] + "."
                try:
                    with _sample_gpu(readings), tempfile.TemporaryDirectory() as work, voice.open(Path(work)) as session:
                        block["short_retry"] = _take(
                            session, short_text, path / f"{nominal}s-oom-retry.wav", 76900, attempts=1,
                        )
                except MediaError as retry_error:
                    block["short_retry"] = {"error": str(retry_error)}
            break
    report = path / "benchmark.json"
    _write_json(report, {"model": checkpoint, "reference_sha256": _sha(voice.reference), "groups": groups,
                         "peak_sampled_gpu_mib": max(readings, default=None)})
    if "error" in groups[-1]:
        raise MediaError(f"Benchmark stopped: {groups[-1]['error']}. See {report}")
    return report


def approve(output, library, take):
    folder = output / take
    design_record = _read_json(folder / "design.json")
    comparison = _read_json(folder / "comparison.json")
    reference = folder / "reference.wav"
    digest = _sha(reference)
    if digest != comparison["reference_sha256"] or digest != design_record["audio"]["sha256"]:
        raise MediaError("The reference differs from the one used in the audition")
    for clip in comparison["audio"]:
        if _sha(folder / clip["file"]) != clip["sha256"]:
            raise MediaError("A comparison clip changed after generation")
    target = library / VOICE_ID / REVISION
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temporary:
        stage = Path(temporary)
        shutil.copyfile(reference, stage / "reference.wav")
        (stage / "reference.txt").write_text(comparison["transcript"] + "\n", encoding="utf-8")
        _write_json(stage / "profile.json", {
            **design_record, "approval_status": "approved", "provenance": "Original Qwen VoiceDesign audition",
            "approved_candidate": take, "exact_transcript": comparison["transcript"], "reference_sha256": digest,
            "approved_production_model": comparison["model"],
        })
        if target.exists():
            raise MediaError(f"{target} already exists. Create a new revision for a different voice.")
        os.rename(stage, target)
    return target


def run(args):
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    action = args.voice_action
    if action == "doctor":
        return doctor(args.qwen_python, output)
    if action == "approve-voice":
        return approve(output, args.library.resolve(), args.take)
    kind = "design" if action == "design" else "base"
    model = args.qwen_model or MODEL_DIRS[kind]
    checkpoint = _checkpoint(model, kind)
    voice = QwenVoice(args.qwen_python, model, device="cuda")
    if action == "design":
        return design(voice, output, checkpoint)
    if action == "compare":
        transcripts = _read_json(args.transcripts)
        if not isinstance(transcripts, dict) or not transcripts:
            raise ValueError("Provide a nonempty mapping from candidate IDs to verified transcripts")
        return compare(voice, output, checkpoint, transcripts)
    return benchmark(replace(voice, reference=args.reference, transcript=args.transcript.read_text().strip()),
                     output, checkpoint)
