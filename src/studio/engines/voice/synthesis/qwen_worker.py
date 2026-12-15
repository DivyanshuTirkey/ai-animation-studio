"""Isolated Qwen3-TTS process. Communicates with the studio via JSON lines."""

import json
import sys
import time
from importlib.metadata import version
from pathlib import Path


def runtime(torch, device):
    data = {"python": sys.version.split()[0], "torch": torch.__version__,
            "cuda_runtime": torch.version.cuda, "qwen_tts": version("qwen-tts"),
            "soundfile": version("soundfile"), "device": device}
    if device == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA is unavailable in the Qwen Python environment")
        free, total = torch.cuda.mem_get_info()
        tensor = torch.ones(1024, device="cuda")
        if tensor.sum().item() != 1024:
            raise RuntimeError("CUDA allocation check returned an unexpected value")
        data.update(gpu=torch.cuda.get_device_name(), free_vram_bytes=free, total_vram_bytes=total,
                    bf16=torch.cuda.is_bf16_supported(), cuda_allocation_passed=True)
    return data


def respond(**data) -> None:
    print("AISTUDIO:" + json.dumps(data), flush=True)


def main() -> None:
    import torch

    model_path = Path(sys.argv[1])
    device = sys.argv[2]
    settings = runtime(torch, device)
    if sys.argv[1] == "--doctor":
        respond(**settings)
        return
    import numpy as np
    import soundfile as sf
    from qwen_tts import Qwen3TTSModel

    dtype = torch.float32
    if device == "cuda":
        dtype = torch.bfloat16 if settings["bf16"] else torch.float16
        torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    model = Qwen3TTSModel.from_pretrained(
        str(model_path), device_map="cuda:0" if device == "cuda" else "cpu",
        dtype=dtype,
        attn_implementation="sdpa",
    )
    prompt = None
    if len(sys.argv) > 3:
        with torch.inference_mode():
            prompt = model.create_voice_clone_prompt(
                ref_audio=sys.argv[3], ref_text=sys.argv[4], x_vector_only_mode=False,
            )
    respond(status="ready", **settings, dtype=str(dtype), attention="sdpa",
            load_seconds=time.perf_counter() - started, **memory_stats(torch, device))
    for line in sys.stdin:
        try:
            request = json.loads(line)
            if "seed" in request:
                torch.manual_seed(request["seed"])
            if device == "cuda":
                torch.cuda.reset_peak_memory_stats()
            started = time.perf_counter()
            with torch.inference_mode():
                if prompt is None:
                    wavs, sample_rate = model.generate_voice_design(
                        text=request["text"], language="English", instruct=request["instruction"],
                    )
                else:
                    wavs, sample_rate = model.generate_voice_clone(
                        text=request["text"], language="English", voice_clone_prompt=prompt,
                    )
            seconds = time.perf_counter() - started
            wav = wavs[0]
            if not wav.size or not np.isfinite(wav).all():
                raise ValueError("Qwen returned empty audio or non-finite samples")
            peak = float(np.abs(wav).max())
            if peak < 0.001 or peak >= 1.0:
                raise ValueError(f"Qwen returned silent or clipped audio (peak {peak:.6f})")
            sf.write(request["output"], wav, sample_rate, subtype="PCM_24")
            respond(status="ok", sample_rate=sample_rate, samples=len(wav), peak=peak,
                    seconds=seconds, **memory_stats(torch, device))
        except Exception as error:
            respond(status="error", error=f"{type(error).__name__}: {error}")


def memory_stats(torch, device):
    try:
        import resource
    except ImportError:
        data = {"worker_peak_rss_kib": None}
    else:
        data = {"worker_peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    if device == "cuda":
        data.update(peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                    peak_reserved_bytes=torch.cuda.max_memory_reserved())
    return data


if __name__ == "__main__":
    main()
