"""Capability checks. Expensive isolated-runtime probes run only when requested."""

import os
from pathlib import Path
import subprocess
import sys


def _probe(python, script):
    try:
        result = subprocess.run([str(python), "-c", script], text=True, capture_output=True,
                                timeout=45, env={**os.environ, "HF_HUB_OFFLINE": "1"})
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": False, "reason": str(exc)}
    if result.returncode:
        return {"available": False, "reason": result.stderr.strip()[-500:] or "probe failed"}
    return {"available": True, "result": result.stdout.strip()[-500:]}


def assess(report, requested):
    tools = report["tools"]
    packages = report["python_packages"]
    media = tools["ffmpeg"]["available"] and tools["ffprobe"]["available"]
    readiness = {
        "video": media and all(report["ffmpeg_features"].values()) and packages["PIL"],
        "audio": media and packages["numpy"] and packages["scipy"],
        "blender": tools["blender"]["available"],
    }
    qwen = Path("cache/venvs/qwen3-tts/bin/python")
    if "cuda" in requested:
        probe = _probe(qwen if qwen.is_file() else sys.executable, """
import torch
a = torch.tensor([2., 3.], device="cuda")
if a.dot(a).item() != 13:
    raise RuntimeError("CUDA calculation failed")
print(torch.__version__, torch.version.cuda, torch.cuda.get_device_name())
""")
        report["cuda"] = probe
        readiness["cuda"] = report["gpu_compute_verified"] = probe["available"]
    if "qwen" in requested:
        probe = _probe(qwen, "import qwen_tts, torch; print(torch.__version__)")
        models = {}
        for model in ("qwen3-tts-voice-design", "qwen3-tts-1.7b-base"):
            root = Path("cache/models") / model
            models[model] = all((root / name).is_file() and (root / name).stat().st_size > 0
                                for name in ("config.json", "model.safetensors",
                                             "speech_tokenizer/model.safetensors"))
        report["qwen"] = {**probe, "model_files_present": models}
        readiness["qwen"] = probe["available"] and all(models.values())
    if "whisperx" in requested:
        probe = _probe(Path("cache/venvs/whisperx/bin/python"),
                       "import whisperx; from whisperx.alignment import align; print('alignment imported')")
        checkpoint = Path(os.environ.get("TORCH_HOME", "cache/torch")) / "hub/checkpoints/wav2vec2_fairseq_base_ls960_asr_ls960.pth"
        present = checkpoint.is_file() and checkpoint.stat().st_size > 0
        report["whisperx"] = {**probe, "english_model_present": present}
        readiness["whisperx"] = probe["available"] and present
    report["capabilities"] = readiness
    report["missing"] = [name for name in requested if not readiness[name]]
    report["ready"] = not report["missing"]
