"""Command-line entry point for local production."""

import argparse
import json
import sys
import tempfile
import wave
from pathlib import Path

from studio.backends.ffmpeg.media import MediaError
from studio.engines.audio import cli as audio_cli
from studio.engines.voice import lab


def _qwen_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--qwen-python", type=Path, default=Path("cache/venvs/qwen3-tts/bin/python"))
    parser.add_argument("--qwen-model", type=Path, help="Override the local VoiceDesign or Base model directory")
    parser.add_argument("--qwen-voice", choices=("male", "female"), default="male")
    parser.add_argument("--qwen-instruction", help="Override the narrator's tone and pacing")
    parser.add_argument("--qwen-device", choices=("cpu", "cuda"), help="Defaults to CUDA for Base and CPU for VoiceDesign")
    parser.add_argument("--qwen-reference", type=Path, help="Approved reference WAV for Qwen Base")
    parser.add_argument("--qwen-transcript", help="Exact words in the reference WAV")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="studio")
    commands = parser.add_subparsers(dest="command", required=True)
    doctor = commands.add_parser("doctor", help="Report local production capabilities")
    doctor.add_argument("--config", type=Path, default=Path("configs/studio.json"))
    doctor.add_argument("--output", type=Path, help="Write the report as JSON")
    doctor.add_argument("--strict", action="store_true", help="Fail if requested capabilities are missing")
    doctor.add_argument("--require", action="append", choices=("video", "audio", "blender", "cuda",
                                                              "qwen", "whisperx"))
    all_phases = commands.add_parser("run-all", help="Run every ready studio phase task and record open gates")
    all_phases.add_argument("--output", type=Path, default=Path("output/run-all"))
    all_phases.add_argument("--model-dir", type=Path, default=Path("cache/models/smollm2-135m"))
    all_phases.add_argument("--research-python", type=Path,
                            default=Path("cache/venvs/qwen3-tts/bin/python"))
    all_phases.add_argument("--episode", type=Path, help="Approved episode contract to compile and build")
    all_phases.add_argument("--scene04-audio", type=Path, help="Explicit provisional or approved Scene 04 WAV")
    all_phases.add_argument("--scene04-alignment", type=Path, help="Word alignment for the exact Scene 04 WAV")
    all_phases.add_argument("--resume", action="store_true", help="Reuse verified evidence and retry failed steps")
    scene04 = commands.add_parser("pam-scene04", help="Build a provisional measured Scene 04 with aligned WAV")
    scene04.add_argument("--trace-dir", type=Path, required=True)
    scene04.add_argument("--audio", type=Path, required=True)
    scene04.add_argument("--alignment", type=Path, required=True)
    scene04.add_argument("--work", type=Path, default=Path("output/pam-001/scene-04-work"))
    scene04.add_argument("--renderer", type=Path,
                         default=Path("cache/renderer-bench/hyperframes/node_modules/.bin/hyperframes"))
    scene04.add_argument("--output", type=Path,
                         default=Path("output/pam-001/scene-04-provisional.mp4"))
    for action in ("validate", "compile", "build", "inspect"):
        command = commands.add_parser(action, help=f"{action.capitalize()} a draft episode")
        command.add_argument("episode", type=Path)
        command.add_argument("--config", type=Path, default=Path("configs/studio.json"))
        command.add_argument("--preset", choices=("preview", "final"), default="preview")
        if action in ("build", "inspect"):
            command.add_argument("--output", type=Path, default=Path("output/builds"))
        if action == "build":
            reuse = command.add_mutually_exclusive_group()
            reuse.add_argument("--resume", action="store_true", help="Recover an identical build")
            reuse.add_argument("--changed-only", action="store_true", help="Reuse verified unchanged jobs")
            command.add_argument("--retries", type=int, default=0)
    render = commands.add_parser("render", help="Render a narrated episode")
    render.add_argument("--config", type=Path, default=Path("configs/studio.json"))
    render.add_argument("episode", type=Path)
    render.add_argument("--preset", choices=("preview", "final"), default="preview")
    render.add_argument("--format", choices=("landscape", "vertical", "both"), default="both")
    render.add_argument("--output", type=Path, default=Path("output/videos"), help="Root for completed builds")
    render.add_argument("--tts", choices=("flite", "qwen", "qwen-base"), default="flite")
    render.add_argument("--whisperx-python", type=Path, default=Path("cache/venvs/whisperx/bin/python"),
                        help="Python executable for word alignment on production narration")
    _qwen_options(render)
    sample = commands.add_parser("voice-sample", help="Create a short narration WAV")
    sample.add_argument("text", help="Words to speak")
    sample.add_argument("--output", type=Path, default=Path("output/voice-sample.wav"))
    sample.add_argument("--tts", choices=("qwen", "qwen-base"), default="qwen")
    sample.add_argument("--seed", type=int, help="Seed the provisional take and record generation settings")
    _qwen_options(sample)
    lab.configure(commands.add_parser("voice-lab", help="Audition, benchmark and approve The Grand How's narrator"))
    audio_cli.configure(commands.add_parser("audio", help="Build an aligned, mastered soundtrack"))
    args = parser.parse_args(argv)

    try:
        if args.command == "pam-scene04":
            from studio.production.pam_scene04 import build_scene04
            result = build_scene04(args.trace_dir, args.audio, args.alignment,
                                   args.work, args.renderer, args.output)
            print(json.dumps({"status": result["status"], "media": result["media"],
                              "media_sha256": result["media_sha256"],
                              "events": result["events"]}, indent=2))
            return 0
        if args.command == "run-all":
            from studio.production.roadmap import run_all
            state = run_all(Path.cwd(), args.output, args.model_dir,
                            episode=args.episode, resume=args.resume,
                            research_python=args.research_python,
                            scene04_audio=args.scene04_audio,
                            scene04_alignment=args.scene04_alignment)
            result = {"report": str((args.output / "latest.json").resolve()),
                      "steps": {name: item["status"] for name, item in state["steps"].items()},
                      "open_phases": len(state["phases"]),
                      "open_milestones": len(state["milestones"])}
            print(json.dumps(result, indent=2, sort_keys=True))
            return int(any(item["status"] == "failed" for item in state["steps"].values()))
        if args.command in ("validate", "compile", "build", "inspect"):
            from studio.production.compiler.plan import compile_episode, inspection_root
            from studio.production.scheduler.executor import latest

            if args.command != "inspect":
                production = compile_episode(args.episode, args.config, args.preset)
            if args.command == "validate":
                result = {"valid": True, "shots": len(production.episode.scenes)}
            elif args.command == "compile":
                result = production.plan
            else:
                if args.command == "build":
                    from studio.pipelines.end_to_end.build import build
                    root = production.root(args.output)
                    state = build(production, args.output, resume=args.resume,
                                  changed_only=args.changed_only, retries=args.retries)
                else:
                    root = inspection_root(args.episode, args.output, args.preset)
                    state = latest(root)
                result = {"root": str(root), "build": state}
                if state and state["state"] == "completed":
                    for job, file in (("edit", "episode.mp4"), ("timeline", "captions.srt")):
                        result[file] = str(root / state["jobs"][job]["directory"] / file)
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        if args.command == "doctor":
            from studio.foundation.compute import environment_report
            from studio.foundation.compute.readiness import assess
            from studio.foundation.configuration import load_profile
            from studio.foundation.storage import write_json_atomic

            profile = load_profile(args.config)
            report = environment_report()
            assess(report, args.require or ["video"])
            report["production"] = {
                "width": profile.width, "height": profile.height,
                "fps": str(profile.clock.fps), "audio_sample_rate": profile.clock.sample_rate,
            }
            if args.output:
                write_json_atomic(args.output, report)
                print(args.output.resolve())
            else:
                print(json.dumps(report, indent=2, sort_keys=True))
            return int(args.strict and not report["ready"])
        if args.command == "audio":
            print(audio_cli.run(args))
            return 0
        if args.command == "voice-lab":
            print(lab.run(args))
            return 0
        from studio.engines.voice.synthesis.qwen import QwenVoice, STYLES

        voice = None
        base = args.tts == "qwen-base"
        if base and (not args.qwen_reference or not args.qwen_transcript):
            raise ValueError("Qwen Base requires --qwen-reference and --qwen-transcript")
        if base and args.qwen_instruction is not None:
            raise ValueError("--qwen-instruction applies to VoiceDesign. Use a reference WAV for Qwen Base.")
        if not base and (args.qwen_reference or args.qwen_transcript is not None):
            raise ValueError("Reference audio requires --tts qwen-base")
        if args.tts in ("qwen", "qwen-base"):
            model = "qwen3-tts-1.7b-base" if base else "qwen3-tts-voice-design"
            voice = QwenVoice(
                args.qwen_python, args.qwen_model or Path("cache/models") / model,
                args.qwen_instruction or STYLES[args.qwen_voice],
                args.qwen_device or ("cuda" if base else "cpu"), args.qwen_reference, args.qwen_transcript,
            )
        if args.command == "voice-sample":
            from studio.backends.ffmpeg.media import _run
            from studio.foundation.assets import digest
            from studio.foundation.storage import write_json_atomic

            with tempfile.TemporaryDirectory(prefix="studio-voice-") as temporary:
                work = Path(temporary)
                with voice.open(work) as session:
                    generation = None
                    if args.seed is None:
                        pcm = session.synthesize(args.text, work, 48_000)
                    else:
                        source = work / "seeded.wav"
                        generation = session.generate(args.text, source, seed=args.seed)
                        pcm = _run("ffmpeg", "-v", "error", "-i", str(source),
                                   "-ac", "1", "-ar", "48000", "-f", "s16le", "pipe:1")
                    if not pcm or len(pcm) % 2:
                        raise MediaError("Qwen produced invalid or empty narration audio")
                    runtime = getattr(session, "runtime", {})
                args.output.parent.mkdir(parents=True, exist_ok=True)
                with wave.open(str(args.output), "wb") as wav:
                    wav.setparams((1, 2, 48_000, 0, "NONE", "not compressed"))
                    wav.writeframes(pcm)
            model_weight = voice.model / "model.safetensors"
            model_config = voice.model / "config.json"
            write_json_atomic(args.output.with_suffix(".json"), {
                "schema_version": 1, "status": "provisional_unreviewed", "text": args.text,
                "tts": args.tts, "seed": args.seed, "device": voice.device,
                "instruction": None if base else voice.instruction,
                "reference_sha256": digest(voice.reference) if voice.reference else None,
                "model": str(voice.model.resolve()),
                "model_weight_sha256": digest(model_weight) if model_weight.is_file() else None,
                "model_config_sha256": digest(model_config) if model_config.is_file() else None,
                "runtime": runtime, "generation": generation,
                "wav_sha256": digest(args.output), "sample_rate": 48_000,
                "samples": len(pcm) // 2, "approval": "pending",
            })
            directory = args.output.resolve()
        else:
            from studio.pipelines.end_to_end.explainer import render_episode
            directory = render_episode(args.episode, args.output, args.preset, args.format, voice, config=args.config,
                                       whisperx_python=args.whisperx_python if base else None)
    except ModuleNotFoundError as error:
        if error.name != "PIL":
            raise
        print("studio: Install video dependencies with python3 -m pip install -e '.[video]'", file=sys.stderr)
        return 1
    except (OSError, ValueError, MediaError) as error:
        print(f"studio: {error}", file=sys.stderr)
        return 1
    print(directory)
    return 0
