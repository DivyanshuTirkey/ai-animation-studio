"""Compile an episode into ordered jobs and their effective cache inputs."""

import json
import platform
import shutil
from dataclasses import asdict, dataclass
from importlib.metadata import version
from pathlib import Path

from studio.backends.ffmpeg import media
from studio.foundation.configuration import ProductionProfile, load_profile
from studio.foundation.contracts import ArtifactRef, stable_id
from studio.foundation.ir import JobSpec, ProductionIR
from studio.production.episode import Episode, load_episode
from studio.production.scheduler.executor import checksum, fingerprint


def inspection_root(path: Path, output: Path, preset: str) -> Path:
    """Locate saved evidence even if a referenced asset or renderer is now unavailable."""
    data = json.loads(path.read_bytes())
    if not isinstance(data, dict):
        raise ValueError("episode must be an object")
    return output.resolve() / stable_id(data.get("course")) / stable_id(data.get("id")) / preset


@dataclass(frozen=True)
class Production:
    episode: Episode
    profile: ProductionProfile
    graph: ProductionIR
    plan: dict

    def root(self, output: Path) -> Path:
        return output.resolve() / self.episode.course / self.episode.episode_id / self.plan["preset"]


def compile_episode(path: Path, config: Path, preset: str = "preview") -> Production:
    from studio.engines.post_production.motion_graphics import explainer as graphics

    episode = load_episode(path)
    graphics.validate_scenes(episode)
    profile = load_profile(config, preset=preset)
    if profile.width % 2 or profile.height % 2:
        raise ValueError("H.264 delivery requires even dimensions")
    clock = profile.clock
    if clock.sample_rate not in (32000, 44100, 48000, 96000):
        raise ValueError("unsupported AAC sample rate")
    jobs = []
    keys = {}
    source = ArtifactRef(episode.episode_id, episode.revision)
    settings = {"fps": str(clock.fps), "sample_rate": clock.sample_rate}
    size = (profile.width, profile.height)
    fonts = {role: checksum(Path(path)) if (path := graphics.font_file(role == "bold")) else "default"
             for role in ("regular", "bold")}
    ffmpeg = shutil.which("ffmpeg")
    tools = {"python": platform.python_version(), "pillow": version("Pillow"), "fonts": fonts,
             "ffmpeg": media._run(ffmpeg, "-version").decode().splitlines()[0]
             if ffmpeg else None}

    def add(name, kind, dependencies, parameters):
        jobs.append(JobSpec(name, kind, tuple(dependencies), (source,)))
        keys[name] = fingerprint([1, kind, parameters, tools["python"], tools["ffmpeg"]])

    speech, pictures = [], []
    offsets = {}
    seconds = 0
    for shot in episode.scenes:
        offsets[shot.shot_id] = seconds
        frames = clock.duration_frames(seconds, shot.seconds)
        seconds += shot.seconds
        audio = "speech-" + shot.shot_id
        picture = "picture-" + shot.shot_id
        speech.append(audio)
        pictures.append(picture)
        add(audio, "speech", (), [settings, shot.narration, frames,
                                  shot.renderer.startswith("attention-"), "flite-slt"])
        add(picture, "picture", (audio,), [size, fonts, tools["pillow"], episode.course, shot.renderer,
                                            shot.heading, shot.detail])
    order = [(s.shot_id, s.event_id) for s in episode.scenes]
    add("timeline", "timeline", speech, order)
    add("mix", "mix", ("timeline",), [[asdict(c) for c in episode.cues],
                                     [(a.asset_id, a.sha256) for a in episode.assets]])
    add("edit", "edit", (*pictures, "mix"), size)
    add("verify", "verify", ("edit", "timeline"), [settings, size])
    graph = ProductionIR(1, tuple(jobs))
    plan = {
        "version": graph.version, "episode": asdict(source), "course": episode.course, "tools": tools,
        "title": episode.title, "sources": episode.sources, "episode_sha256": episode.source_sha256,
        "preset": preset, "size": size, **settings, "voice": "flite-slt", "purpose": "draft",
        "offset_seconds": offsets,
        "shots": [{"id": s.shot_id, "event_id": s.event_id, "script_id": s.script_id,
                   "renderer": s.renderer, "seconds": s.seconds} for s in episode.scenes],
        "assets": [{"id": a.asset_id, "sha256": a.sha256, "rights_status": a.rights_status,
                    "source": a.source} for a in episode.assets],
        "cues": [asdict(c) for c in episode.cues],
        "jobs": [asdict(job) for job in graph.ordered_jobs()], "keys": keys,
    }
    return Production(episode, profile, graph, plan)
