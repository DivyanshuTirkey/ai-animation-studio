"""Build a labeled, local S01E01 spotting fixture using the existing FFmpeg adapter."""

import argparse
import json
import os
import re
import sys
import tempfile
import wave
from fractions import Fraction
from pathlib import Path

from studio.backends.alignment import whisperx_worker
from studio.backends.ffmpeg import media
from studio.engines.audio import assets


FPS, SIZE = 24, (1280, 720)
RATE = 48_000
GOLD, BLUE, TEXT = "#f1ba72", "#70d2f4", "#f4eee2"
DEFAULT_NARRATION = Path("output/voice/TGH-N01/v1/candidate-01/reference.wav")
BEATS = (
    ("you tap a button", "send", "You tap Send", "One action starts the journey."),
    ("somewhere on the other side", "arrival", "Somewhere far away", "A phone lights up."),
    ("but behind that simple moment", "network", "Behind that simple moment", "A network of machines is already at work."),
    ("your message becomes digital information", "packet", "The message becomes data", "Signals carry that information from one machine to the next."),
    ("cables beneath the ocean", "cable", "Some routes cross an ocean", "A signal can travel as light through fibre."),
    ("how does it all work", "question", "How does it all work?", ""),
    ("this is the grand how", "brand", "The Grand How", "Everything has a how."),
)
EVENTS = {
    "phone_tap": "tap a button",
    "arrival_ping": "lights up",
    "scene_sweep": "your message becomes digital information",
    "brand_hit": "grand how",
    "tagline": "everything has a how",
}


def frame_at(seconds):
    return int(Fraction(str(seconds)) * FPS + Fraction(1, 2))


def _tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def spot(narration, words_path, duration):
    data = assets.read_json(words_path)
    if data.get("time_unit") != "seconds" or data.get("audio") != narration.name:
        raise ValueError("Spotting requires word timestamps for this narration WAV in seconds")
    source_hash = assets.digest(narration)
    if data.get("audio_sha256") != source_hash:
        raise ValueError("Word timestamps belong to a different narration revision")
    words = [(token, word.get("start"), word.get("end"))
             for word in data["words"] for token in _tokens(word["word"])]
    tokens = [word[0] for word in words]

    def anchor(phrase):
        wanted = _tokens(phrase)
        hits = [i for i in range(len(tokens) - len(wanted) + 1)
                if tokens[i:i + len(wanted)] == wanted]
        if len(hits) != 1 or words[hits[0]][1] is None:
            raise ValueError(f"Missing, unaligned or ambiguous speech anchor: {phrase!r}")
        start = words[hits[0]][1]
        if not 0 <= start < duration:
            raise ValueError(f"Speech anchor outside narration: {phrase!r}")
        return start

    duration_frames = frame_at(duration + 1.1)
    shots = []
    for index, (phrase, key, heading, detail) in enumerate(BEATS):
        speech_start = anchor(phrase)
        start = 0 if index == 0 else frame_at(speech_start)
        if shots:
            if start <= shots[-1]["start_frame"]:
                raise ValueError("Speech beat frames must increase in story order")
            shots[-1]["end_frame"] = start
        shots.append({"id": key, "heading": heading, "detail": detail, "spoken_anchor": phrase,
                      "spoken_start_seconds": speech_start, "start_frame": start})
    shots[-1]["end_frame"] = duration_frames
    events = {}
    for name, phrase in EVENTS.items():
        timestamp = anchor(phrase)
        frame = frame_at(timestamp)
        events[name] = {"spoken_anchor": phrase, "spoken_start_seconds": timestamp, "frame": frame,
                        "sample": frame * (RATE // FPS), "frame_seconds": frame / FPS}
    return {"fps": {"num": FPS, "den": 1}, "duration_frames": duration_frames,
            "narration_sha256": source_hash, "shots": shots, "events": events}


def frames(plan):
    from PIL import Image, ImageDraw, ImageFont

    from studio.engines.post_production.motion_graphics.explainer import font_file

    regular, bold = font_file(False), font_file(True)
    label = ImageFont.truetype(regular, 22)
    title = ImageFont.truetype(bold, 62)
    body = ImageFont.truetype(regular, 30)
    taps = {key: value["frame"] for key, value in plan["events"].items()}
    total = plan["duration_frames"]
    for i in range(total):
        shot = next(row for row in reversed(plan["shots"]) if i >= row["start_frame"])
        elapsed = i - shot["start_frame"]
        beat = shot["id"]
        image = Image.new("RGB", SIZE, "#111920")
        draw = ImageDraw.Draw(image)
        draw.text((102, 60), "THE GRAND HOW   /   AUDIO SYNC FIXTURE", fill=BLUE, font=label)
        draw.text((102, 122), shot["heading"], fill=TEXT, font=title)
        detail_event = {"arrival": "arrival_ping", "brand": "tagline"}.get(beat)
        if detail_event is None or i >= taps[detail_event]:
            draw.text((102, 588), shot["detail"], fill=TEXT, font=body)
        if beat in ("send", "arrival"):
            left = beat == "send"
            x = 390 if left else 700
            event = taps["phone_tap" if left else "arrival_ping"]
            active = i >= event
            draw.rounded_rectangle((x, 243, x + 195, 529), 24, fill="#20313d", outline="#49616d", width=3)
            draw.rounded_rectangle((x + 18, 277, x + 177, 490), 11, fill="#345367" if active else "#15212a")
            pill = (x + 34, 423, x + 161, 467)
            draw.rounded_rectangle(pill, 12, fill=GOLD if active else "#476377")
            draw.text((x + 97, 445), ("Sent" if active else "Send") if left else (
                "Received" if active else "Waiting"), fill="#111920" if active else TEXT, font=label, anchor="mm")
        elif beat in ("network", "packet", "cable"):
            route = ((180, 334), (420, 374), (640, 418), (860, 374), (1100, 334))
            draw.line(route, fill=BLUE if beat == "cable" else "#395664", width=4)
            color = GOLD if i - taps["scene_sweep"] in range(8) else BLUE
            for point, name in zip(route, ("Phone", "Router", "Network", "Server", "Phone")):
                x, y = point
                draw.ellipse((x - 18, y - 18, x + 18, y + 18), fill="#20313d", outline=color, width=3)
                draw.text((x, y + 42), name, fill=TEXT, font=label, anchor="mt")
            if beat in ("packet", "cable"):
                phase = (elapsed % 89) / 89 * 4
                seg = int(phase)
                x0, y0 = route[seg]
                x1, y1 = route[seg + 1]
                u = phase - seg
                x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
                draw.rounded_rectangle((x - 9, y - 9, x + 9, y + 9), 4, fill=GOLD)
        elif beat == "brand" and i >= taps["brand_hit"]:
            draw.rounded_rectangle((102, 322, 392, 330), 4, fill=GOLD)
        draw.line((102, 655, 1178, 655), fill="#314651", width=2)
        draw.line((102, 655, 102 + int(1076 * (i + 1) / total), 655), fill=BLUE, width=3)
        yield image.tobytes()


def studio(*args):
    return media._run(sys.executable, "-m", "studio.api.cli", "audio", *map(str, args)).decode().strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--narration", type=Path,
                        default=DEFAULT_NARRATION)
    parser.add_argument("--words", type=Path, help="Word timestamps for the chosen WAV")
    parser.add_argument("--whisperx-python", type=Path, default=Path("cache/venvs/whisperx/bin/python"))
    args = parser.parse_args()
    if args.narration != DEFAULT_NARRATION and not args.words:
        parser.error("--words is required for a different narration take")
    parent = Path("output/audio/fixtures")
    parent.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(dir=parent, prefix="tgh-s01e01-")).resolve()
    narration = args.narration.resolve()
    audio, _ = assets.read_audio(narration)
    duration = len(audio) / RATE
    words_path = args.words
    if words_path is None:
        design = assets.read_json(narration.with_name("design.json"))
        if design["audio"]["sha256"] != assets.digest(narration):
            raise ValueError("Default audition changed. Supply verified --words for the new take.")
        inputs = directory / "alignment-input.json"
        assets.write_json(inputs, [{"start": 0, "end": duration, "text": design["script"]}])
        words_path = directory / "words.json"
        os.environ.setdefault("TORCH_HOME", str(Path("cache/torch").resolve()))
        os.environ.setdefault("NLTK_DATA", str(Path("cache/nltk_data").resolve()))
        os.environ.setdefault("OMP_NUM_THREADS", "4")
        media._run(str(args.whisperx_python.absolute()), whisperx_worker.__file__,
                   str(narration), str(inputs), str(words_path))
    plan = spot(narration, words_path.resolve(), duration)
    spot_path = directory / "spotting.json"
    assets.write_json(spot_path, plan)
    shots = {shot["id"]: shot["start_frame"] for shot in plan["shots"]}
    event = {key: value["frame"] for key, value in plan["events"].items()}
    frame_count = plan["duration_frames"]
    library = Path("cache/audio/library").resolve()
    for preset in ("digital_click", "packet_receive", "soft_sweep", "reveal", "server_room",
                   "beneath_the_surface", "the_mechanism"):
        assets.generate(preset, 42, library)

    cue_rows = [
        ("hook_music", "music", "beneath_the_surface", 0, shots["packet"] - 10, -11, 500, 1300),
        ("phone_tap", "sfx", "digital_click", event["phone_tap"], None, -7, 0, 0),
        ("arrival_ping", "sfx", "packet_receive", event["arrival_ping"], None, -11, 0, 0),
        ("scene_sweep", "sfx", "soft_sweep", event["scene_sweep"], None, -12, 0, 0),
        ("mechanism_music", "music", "the_mechanism", shots["packet"], shots["question"], -11, 600, 1300),
        ("infrastructure", "ambience", "server_room", shots["cable"], shots["question"], -20, 180, 220),
        ("brand_hit", "sfx", "reveal", event["brand_hit"], None, -10, 0, 0),
    ]
    cues = []
    for key, bus, preset, start, end, gain, fade_in, fade_out in cue_rows:
        cue = {"id": key, "bus": bus, "asset_id": f"{preset}-42-v1", "start_frame": start,
               "gain_db": gain, "fade_in_ms": fade_in, "fade_out_ms": fade_out}
        if end is not None:
            cue["end_frame"] = end
        if bus == "sfx":
            cue["event_id"] = key
        cues.append(cue)
    sheet = {"schema_version": 1, "episode_id": "TGH-S01E01-FIXTURE", "sample_rate_hz": RATE,
             "fps": plan["fps"], "duration_frames": frame_count,
             "narration": {
                 "path": str(narration), "words": str(words_path.resolve()),
                 "source": "Original Qwen VoiceDesign audition for technical review",
                 "rights": {"status": "pending"}, "quality": {"status": "pending"},
             }, "cues": cues}
    cue_sheet = directory / "cue-sheet.json"
    assets.write_json(cue_sheet, sheet)
    print(f"Fixture cue sheet: {cue_sheet}", flush=True)
    mix = studio("mix", "--cue-sheet", cue_sheet, "--library", library, "--output", directory)
    with tempfile.TemporaryDirectory() as tmp:
        silence = Path(tmp) / "silence.wav"
        with wave.open(str(silence), "wb") as wav:
            wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            wav.writeframes(bytes(2 * RATE * frame_count // FPS))
        picture = directory / "picture.mp4"
        media.encode_frames(frames(plan), SIZE, FPS, silence, picture)
        media.verify_video(picture, SIZE, FPS, frame_count, RATE)
    mastered = studio("master", "--mix", mix, "--picture", picture, "--output", directory)
    # Narration-only A/B file, with the same duration and a separately measured loudness pass.
    dry = directory / "cue-sheet-dry.json"
    assets.write_json(dry, {**sheet, "cues": []})
    dry_mix = studio("mix", "--cue-sheet", dry, "--library", library, "--output", directory)
    dry_master = studio("master", "--mix", dry_mix, "--output", directory)
    result = {"mixed": mastered, "narration_only": dry_master, "mix": mix,
              "picture": str(picture), "spotting": str(spot_path)}
    assets.write_json(directory / "fixture-result.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
