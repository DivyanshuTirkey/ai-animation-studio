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
    render = commands.add_parser("render", help="Render a narrated episode")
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
    _qwen_options(sample)
    lab.configure(commands.add_parser("voice-lab", help="Audition, benchmark and approve The Grand How's narrator"))
    audio_cli.configure(commands.add_parser("audio", help="Build an aligned, mastered soundtrack"))
    args = parser.parse_args(argv)

    try:
        if args.command == "doctor":
            from studio.foundation.compute import environment_report
            from studio.foundation.configuration import load_profile
            from studio.foundation.storage import write_json_atomic

            profile = load_profile(args.config)
            report = environment_report()
            report["production"] = {
                "width": profile.width, "height": profile.height,
                "fps": str(profile.clock.fps), "audio_sample_rate": profile.clock.sample_rate,
            }
            if args.output:
                write_json_atomic(args.output, report)
                print(args.output.resolve())
            else:
                print(json.dumps(report, indent=2, sort_keys=True))
            return 0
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
            with tempfile.TemporaryDirectory(prefix="studio-voice-") as temporary:
                work = Path(temporary)
                with voice.open(work) as session:
                    pcm = session.synthesize(args.text, work, 48_000)
                args.output.parent.mkdir(parents=True, exist_ok=True)
                with wave.open(str(args.output), "wb") as wav:
                    wav.setparams((1, 2, 48_000, 0, "NONE", "not compressed"))
                    wav.writeframes(pcm)
            directory = args.output.resolve()
        else:
            from studio.pipelines.end_to_end.explainer import render_episode
            directory = render_episode(args.episode, args.output, args.preset, args.format, voice,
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
