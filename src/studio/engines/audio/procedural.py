"""Deterministic source sounds and original underscore for local productions."""

import numpy as np
from scipy.signal import butter, sosfilt


RATE = 48_000
VERSION = "tgh-procedural-v1"
PRESETS = {
    "digital_click": ("sfx", 0.11),
    "packet_receive": ("sfx", 0.30),
    "soft_sweep": ("sfx", 0.80),
    "reveal": ("sfx", 1.45),
    "server_room": ("ambience", 16),
    "beneath_the_surface": ("music", 21),
    "the_mechanism": ("music", 23),
}


def edges(audio, attack, release):
    """Apply linear fades on copies; lengths are in samples."""
    result = audio.copy()
    for length, tail in ((attack, False), (release, True)):
        if length:
            ramp = np.linspace(0, 1, length, dtype=np.float32)
            view = result[-length:] if tail else result[:length]
            shape = (length,) + (1,) * (result.ndim - 1)
            view *= (ramp[::-1] if tail else ramp).reshape(shape)
    return result


def _noise(rng, frames, bounds):
    return sosfilt(butter(3, bounds, "bandpass", fs=RATE, output="sos"),
                   rng.standard_normal(frames))


def _score(t, moving):
    # Original repeating chords and a four-note motif. MIDI pitches and BPM are the score source.
    bpm = 84 if moving else 72
    beat = 60 / bpm
    chords = ((45, 52, 57, 60), (41, 53, 57, 60), (48, 55, 60, 64), (43, 50, 55, 59))
    chord_length = 4 * beat
    pad = np.zeros(t.size)
    for step in range(1 + int(t[-1] / chord_length)):
        mask = (t >= step * chord_length) & (t < (step + 1) * chord_length)
        local = t[mask] - step * chord_length
        lift = np.sin(np.pi * local / chord_length) ** 0.65
        for midi in chords[step % len(chords)]:
            phase = 2 * np.pi * 440 * 2 ** ((midi - 69) / 12) * local
            pad[mask] += lift * (0.045 * np.sin(phase) + 0.010 * np.sin(2 * phase))
    melody = np.zeros(t.size)
    pitches = (69, 72, 76, 74)
    for step in range(1 + int(t[-1] / beat)):
        if not moving and step % 4 not in (0, 3):
            continue
        local = t - step * beat
        mask = (local >= 0) & (local < beat)
        local = local[mask]
        envelope = (1 - np.exp(-100 * local)) * np.exp(-6 * local) * (1 - local / beat)
        phase = 2 * np.pi * 440 * 2 ** ((pitches[step % 4] - 69) / 12) * local
        melody[mask] += envelope * (0.09 * np.sin(phase) + 0.025 * np.sin(2 * phase))
    right = np.roll(melody, int(0.018 * RATE))
    right[:int(0.018 * RATE)] = 0
    return np.column_stack((pad + 0.80 * melody + 0.17 * right,
                            0.94 * pad + 0.42 * melody + 0.47 * right))


def synthesize(preset, seed):
    kind, duration = PRESETS[preset]
    count = round(RATE * duration)
    t = np.arange(count) / RATE
    rng = np.random.default_rng(seed)
    if kind == "music":
        audio = _score(t, preset == "the_mechanism")
    elif preset == "digital_click":
        audio = 0.60 * _noise(rng, count, (900, 5600)) * np.exp(-84 * t)
        audio += 0.20 * np.sin(2 * np.pi * 630 * t) * np.exp(-62 * t)
    elif preset == "packet_receive":
        audio = 0.26 * np.sin(2 * np.pi * (580 * t + 365 * t**2)) * np.exp(-13 * t)
        audio += 0.08 * np.sin(2 * np.pi * 960 * t) * np.exp(-18 * t)
    elif preset == "soft_sweep":
        audio = 0.32 * _noise(rng, count, (220, 3300)) * np.sin(np.pi * t / duration)**2
    elif preset == "reveal":
        audio = 0.27 * np.sin(2 * np.pi * (78 * t - 10 * t**2)) * np.exp(-4 * t)
        audio += 0.10 * _noise(rng, count, (100, 1000)) * np.exp(-8 * t)
    else:
        audio = 0.20 * _noise(rng, count, (75, 620))
        audio += (0.025 + 0.004 * np.sin(2 * np.pi * 0.21 * t)) * np.sin(2 * np.pi * 123 * t)
    audio -= audio.mean(axis=0)
    fade = min(count // 4, RATE // (2 if kind != "sfx" else 100))
    return edges(audio.astype(np.float32), fade, fade)
