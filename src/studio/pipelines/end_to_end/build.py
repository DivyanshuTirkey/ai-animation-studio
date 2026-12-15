"""Execute draft explainer jobs using isolated, reusable shot artifacts."""

import json
import os
import shutil
import wave
from dataclasses import asdict, replace
from pathlib import Path

from studio.backends.ffmpeg import media
from studio.foundation.events import EventAnchor, EventIndex
from studio.foundation.storage import write_json_atomic
from studio.pipelines.end_to_end.explainer import (
    Caption, TimedScene, _frames, _make_timeline, _write_captions,
)
from studio.production.compiler.plan import Production
from studio.production.scheduler.executor import execute


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _timing(scene, directory):
    data = _read(directory / "timing.json")
    return TimedScene(scene, 0, data["frames"], tuple(Caption(**c) for c in data["captions"]))


class DraftRenderer:
    def __init__(self, production: Production):
        self.episode = production.episode
        self.clock = production.profile.clock
        self.size = (production.profile.width, production.profile.height)
        self.shots = {scene.shot_id: scene for scene in self.episode.scenes}
        self.offsets = production.plan["offset_seconds"]

    def __call__(self, job, stage, inputs):
        if job.kind == "speech":
            scene = self.shots[job.job_id.removeprefix("speech-")]
            shot, = _make_timeline(replace(self.episode, scenes=(scene,)), stage / "voice.wav",
                                   stage, self.clock, offset_seconds=self.offsets[scene.shot_id])
            (stage / "flite-input.txt").unlink(missing_ok=True)
            write_json_atomic(stage / "timing.json", {
                "frames": shot.end, "captions": [asdict(cue) for cue in shot.captions],
            })
        elif job.kind == "picture":
            scene = self.shots[job.job_id.removeprefix("picture-")]
            timed = _timing(scene, inputs[job.dependencies[0]])
            frames = _frames(self.episode, [timed], self.size, self.clock)
            media.encode_frames(frames, self.size, self.clock.fps, None, stage / "picture.mp4")
        elif job.kind == "timeline":
            self.timeline(stage, inputs)
        elif job.kind == "mix":
            self.mix(stage, inputs["timeline"])
        elif job.kind == "edit":
            self.edit(stage, inputs)
        elif job.kind == "verify":
            frames = _read(inputs["timeline"] / "timeline.json")["frames"]
            video = inputs["edit"] / "episode.mp4"
            media.verify_video(video, self.size, self.clock.fps, frames, self.clock.sample_rate)
            write_json_atomic(stage / "verified.json", {"frames": frames, "decoded": True})
        else:
            raise ValueError(f"unsupported job {job.kind}")

    def timeline(self, stage, inputs):
        cursor = 0
        anchors, shots = [], []
        for scene in self.episode.scenes:
            timed = _timing(scene, inputs["speech-" + scene.shot_id])
            anchors.append(EventAnchor(scene.event_id, cursor))
            captions = tuple(Caption(cursor + c.start, cursor + c.end, c.text) for c in timed.captions)
            shots.append(TimedScene(scene, cursor, cursor + timed.end, captions))
            cursor += timed.end
        events = EventIndex(anchors)
        boundary = self.clock.frame_to_sample
        rows = []
        with wave.open(str(stage / "narration.wav"), "wb") as master:
            master.setparams((1, 2, self.clock.sample_rate, 0, "NONE", "not compressed"))
            for shot in shots:
                scene = shot.scene
                start = events.frame(scene.event_id)
                count = boundary(shot.end) - boundary(start)
                with wave.open(str(inputs["speech-" + scene.shot_id] / "voice.wav"), "rb") as source:
                    # Local and absolute rounding may differ by a sample at fractional rates.
                    data = source.readframes(count)
                    master.writeframesraw(data.ljust(count * 2, b"\0"))
                rows.append({"shot_id": scene.shot_id, "event_id": scene.event_id,
                             "start": start, "end": shot.end, "sample": boundary(start)})
        _write_captions(shots, stage / "captions.srt", self.clock)
        cues = [{**asdict(c), "frame": events.frame(c.event_id),
                 "sample": boundary(events.frame(c.event_id))} for c in self.episode.cues]
        write_json_atomic(stage / "timeline.json", {
            "version": 1, "frames": cursor, "samples": boundary(cursor), "shots": rows,
            "cues": cues, "fps": str(self.clock.fps), "sample_rate": self.clock.sample_rate,
        })

    def mix(self, stage, timeline):
        narration = timeline / "narration.wav"
        target = stage / "mix.wav"
        cues = _read(timeline / "timeline.json")["cues"]
        if not cues:
            shutil.copyfile(narration, target)
            return
        assets = {a.asset_id: a for a in self.episode.assets}
        args = ["-i", str(narration)]
        filters = []
        for index, cue in enumerate(cues, 1):
            asset = assets[cue["asset_id"]]
            if not asset.verify():
                raise ValueError(f"changed audio asset: {asset.asset_id}")
            args.extend(["-i", str(asset.path.resolve())])
            filters.append(f"[{index}:a]aresample={self.clock.sample_rate},"
                           f"adelay={cue['sample']}S:all=1[s{index}]")
        streams = "".join(f"[s{i}]" for i in range(1, len(cues) + 1))
        filters.append(f"[0:a]{streams}amix=inputs={len(cues)+1}:duration=first:normalize=0,"
                       "alimiter=limit=0.95:level=0:latency=1[mixed]")
        media._run("ffmpeg", "-v", "error", "-nostdin", *args, "-filter_complex",
                   ";".join(filters), "-map", "[mixed]", "-c:a", "pcm_s16le", str(target))

    def edit(self, stage, inputs):
        # Numeric local names avoid injecting user paths into the concat format.
        names = []
        for i, scene in enumerate(self.episode.scenes):
            part = inputs["picture-" + scene.shot_id] / "picture.mp4"
            name = f"{i}.mp4"
            try:
                os.link(part, stage / name)
            except OSError:
                shutil.copyfile(part, stage / name)
            names.append(name)
        listing = stage / "shots.ffconcat"
        listing.write_text("".join(f"file {name}\n" for name in names), encoding="ascii")
        media._run("ffmpeg", "-v", "error", "-nostdin", "-f", "concat", "-i", str(listing),
                   "-i", str(inputs["mix"] / "mix.wav"), "-map", "0:v:0", "-map", "1:a:0",
                   "-c:v", "copy", "-video_track_timescale", str(self.clock.fps.numerator),
                   "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(stage / "episode.mp4"))
        listing.unlink()
        for name in names:
            (stage / name).unlink()


def build(production: Production, output: Path, **options) -> dict:
    media.check_dependencies(require_flite=any(s.narration for s in production.episode.scenes))
    root = production.root(output)
    return execute(root, production.graph, production.plan, DraftRenderer(production), **options)
