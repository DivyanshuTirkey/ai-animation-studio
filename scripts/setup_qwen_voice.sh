#!/usr/bin/env bash
# Install the local Qwen3-TTS VoiceDesign runtime and verified weights.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
venv="$root/cache/venvs/qwen3-tts"
python="$venv/bin/python"
model="$root/cache/models/qwen3-tts-voice-design"
base_url="${QWEN_MODEL_BASE_URL:-https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign/resolve/main}"
jobs="${QWEN_DOWNLOAD_JOBS:-16}"

if [[ ! -x "$python" ]]; then
    uv venv --python 3.12 "$venv"
fi
if [[ -n "${QWEN_TORCH_INDEX:-}" ]]; then
    uv pip install --python "$python" --reinstall-package torch --reinstall-package torchaudio \
        torch torchaudio --index-url "$QWEN_TORCH_INDEX"
elif ! "$python" -c 'import torch, torchaudio'; then
    uv pip install --python "$python" --torch-backend=auto torch torchaudio
fi
uv pip install --python "$python" --no-deps qwen-tts==0.1.1
UV_HTTP_TIMEOUT=300 uv pip install --python "$python" \
    transformers==4.57.3 accelerate==1.12.0 librosa soundfile sox onnxruntime einops

for file in config.json generation_config.json merges.txt preprocessor_config.json \
            speech_tokenizer/config.json speech_tokenizer/configuration.json \
            speech_tokenizer/preprocessor_config.json tokenizer_config.json vocab.json; do
    target="$model/$file"
    if [[ ! -s "$target" ]]; then
        mkdir -p "$(dirname "$target")"
        curl -fLsS --retry 10 --retry-all-errors -o "$target" "$base_url/$file"
    fi
done

python3 "$root/scripts/download_large_file.py" \
    "$base_url/model.safetensors" "$model/model.safetensors" \
    3833402552 391e8db219f292c515297cdceeb43e4eae67cdde35fa57e79a6a8a532fca0522 \
    --jobs "$jobs"
python3 "$root/scripts/download_large_file.py" \
    "$base_url/speech_tokenizer/model.safetensors" "$model/speech_tokenizer/model.safetensors" \
    682293092 836b7b357f5ea43e889936a3709af68dfe3751881acefe4ecf0dbd30ba571258 \
    --jobs "$jobs"
printf 'Qwen3-TTS VoiceDesign is ready: %s\n' "$model"
