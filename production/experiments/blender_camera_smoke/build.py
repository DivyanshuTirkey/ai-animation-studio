"""Render, encode, validate, and benchmark the Blender camera smoke test."""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
FPS = 30
FRAMES = 180


def run(args, **kwargs):
    return subprocess.run(args, check=True, text=True, **kwargs)


def gpu_sample():
    result = subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.used,utilization.gpu", "--format=csv,noheader,nounits"],
        capture_output=True, text=True, check=False,
    )
    if result.returncode:
        return None
    values = result.stdout.strip().split(",")
    return int(values[0].strip()), int(values[1].strip())


def monitor_gpu(process, readings):
    while process.poll() is None:
        if sample := gpu_sample():
            readings.append(sample)
        time.sleep(0.25)


def probe(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "output" / "benchmarks" / "blender-camera-smoke")
    parser.add_argument("--frame", type=int, help="Render one representative frame instead of the full sequence")
    args = parser.parse_args()
    parent = args.output.resolve()
    parent.mkdir(parents=True, exist_ok=True)
    build_id = uuid.uuid4().hex[:12]
    stage = Path(tempfile.mkdtemp(prefix=f".building-{build_id}-", dir=parent))
    final = parent / build_id
    script = Path(__file__).with_name("scene.py")
    blender_command = [
        "blender", "--background", "--factory-startup", "--python-exit-code", "1",
        "--python", str(script), "--", "--output", str(stage),
    ]
    if args.frame is not None:
        blender_command.extend(["--frame", str(args.frame)])

    started = time.perf_counter()
    log_path = stage / "blender.log"
    readings = []
    try:
        with log_path.open("w", encoding="utf-8") as log:
            blender_environment = {
                **os.environ,
                "__NV_PRIME_RENDER_OFFLOAD": "1",
                "__GLX_VENDOR_LIBRARY_NAME": "nvidia",
            }
            process = subprocess.Popen(
                blender_command, stdout=log, stderr=subprocess.STDOUT, text=True,
                env=blender_environment,
            )
            monitor = threading.Thread(target=monitor_gpu, args=(process, readings), daemon=True)
            monitor.start()
            returncode = process.wait()
            monitor.join()
        render_seconds = time.perf_counter() - started
        if returncode:
            detail = log_path.read_text(encoding="utf-8", errors="replace")[-4000:]
            raise RuntimeError(f"Blender failed with exit code {returncode}:\n{detail}")

        manifest = {
            "production": "last-traveller-camera-smoke",
            "blender": subprocess.run(["blender", "--version"], capture_output=True, text=True, check=True).stdout.splitlines()[0],
            "profile": "preview-720p",
            "resolution": [1280, 720],
            "fps": FPS,
            "render_seconds": round(render_seconds, 3),
            "peak_gpu_memory_mib": max((sample[0] for sample in readings), default=None),
            "peak_gpu_utilization_percent": max((sample[1] for sample in readings), default=None),
        }
        if args.frame is not None:
            manifest.update({"frame": args.frame, "artifact": f"frame-{args.frame:04d}.png"})
        else:
            target = stage / "last-traveller-camera-smoke.mp4"
            encode_started = time.perf_counter()
            encoder = "h264_nvenc" if gpu_sample() else "libx264"
            video_options = (["-c:v", "h264_nvenc", "-preset", "p6", "-cq", "18", "-b:v", "0"]
                             if encoder == "h264_nvenc" else ["-c:v", "libx264", "-preset", "medium", "-crf", "18"])
            run([
                "ffmpeg", "-v", "error", "-framerate", str(FPS), "-start_number", "1",
                "-i", str(stage / "frames" / "frame_%04d.png"),
                "-f", "lavfi", "-i", "anoisesrc=color=pink:amplitude=0.025:duration=6:sample_rate=48000",
                "-filter:a", "lowpass=f=850,afade=t=in:st=0:d=0.8,afade=t=out:st=5:d=1",
                *video_options, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                "-shortest", "-movflags", "+faststart", str(target),
            ])
            data = probe(target)
            video = next(stream for stream in data["streams"] if stream["codec_type"] == "video")
            audio = next(stream for stream in data["streams"] if stream["codec_type"] == "audio")
            if ((video["width"], video["height"], video["avg_frame_rate"], int(video["nb_frames"]))
                    != (1280, 720, "30/1", FRAMES)):
                raise RuntimeError(f"Unexpected video metadata: {video}")
            if audio["codec_name"] != "aac" or int(audio["sample_rate"]) != 48000:
                raise RuntimeError(f"Unexpected audio metadata: {audio}")
            run(["ffmpeg", "-v", "error", "-xerror", "-i", str(target), "-f", "null", "-"])
            black_check = subprocess.run(
                ["ffmpeg", "-hide_banner", "-i", str(target), "-vf",
                 "blackdetect=d=0.033:pix_th=0.02", "-an", "-f", "null", "-"],
                capture_output=True, text=True, check=True,
            )
            if "black_duration:" in black_check.stderr:
                raise RuntimeError(f"Unintended black frames detected:\n{black_check.stderr[-2000:]}")
            manifest.update({
                "frames": FRAMES,
                "duration_seconds": FRAMES / FPS,
                "effective_render_fps": round(FRAMES / render_seconds, 3),
                "encode_seconds": round(time.perf_counter() - encode_started, 3),
                "encoder": encoder,
                "artifact": target.name,
                "technical_validation": "pass",
            })
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        stage.rename(final)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    print(final)


if __name__ == "__main__":
    main()
