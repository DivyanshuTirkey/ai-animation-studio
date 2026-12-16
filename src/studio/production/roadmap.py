"""Run available studio work across phases, preserving evidence and open gates.

This is an execution register, not a claim that a phase is complete. Each step
records an actual output. The phase register deliberately remains open until
its separate creative, rights, and owner acceptance criteria are met.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from studio.foundation.assets import digest
from studio.foundation.storage import write_json_atomic
from studio.foundation.graphs import topological_order


PHASES = (
    "Repository reconciliation", "Engineering foundation", "Production contracts and compiler",
    "Brand management", "Creative skills and intelligence", "Voice and narration",
    "Motion graphics", "Audio and music", "Cinematography and direction",
    "Editing and compositing", "Quality assurance", "First complete production",
    "Publishing and analytics", "Advanced 3D rendering", "Character engine",
    "Animation engine", "World-building engine", "Studio applications",
    "Performance and native compute",
)

GATES = {
    "00": "Clean clone, reconciliation, and repository acceptance remain to be verified.",
    "01": "GPU, isolated runtime, and complete foundation acceptance remain open.",
    "02": "Compiler must run a real approved episode with selective rebuild evidence.",
    "03": "Approved PAM assets, fonts, and cross-brand render review are required.",
    "04": "Structured creative handoff and role approvals require review evidence.",
    "05": "Owner-approved original voice, aligned WAV, and rights evidence are required.",
    "06": "Matched renderer benchmarks, selection, and reviewed animation are required.",
    "07": "Reviewed stems, mix, synchronization, and sound rights are required.",
    "08": "Purposeful camera alternatives and director review are required.",
    "09": "Finished video, captions, stems, and build report are required.",
    "10": "Independent technical, scientific, creative, and rights review is required.",
    "11": "Three approved videos made through the shared pipeline are required.",
    "12": "Release packaging, approval, and observed audience results are required.",
    "13": "A real 3D cutaway with synchronized labels and render proof is required.",
    "14": "Several distinct, fully rigged generated characters are required.",
    "15": "A reviewed two-character directed dialogue scene is required.",
    "16": "A persistent world and reproducible cinematic flythrough are required.",
    "17": "An application must improve a measured workflow using proven engine APIs.",
    "18": "Measured resource improvements and correctness against CPU references are required.",
}

MILESTONE_GATES = (
    ("Baseline", ("doctor", "cpu-tests"),
     "Clean clone, approved brand assets, GPU and isolated runtime readiness still need verification."),
    ("Scientific proof", ("tokens", "embeddings", "independent-trace-check"),
     "Independent scientific and creative review must freeze the trace and claim ledger."),
    ("Rendering proof", ("visual-binding", "renderer-composition", "renderer-candidate"),
     "Matched candidate benchmarks, renderer selection, brand review, and animated lookup remain."),
    ("Audio proof", ("scene04",), "Approve original narrator, align verified WAV, and review stems and rights."),
    ("Internal prototype", ("scene04", "episode-build"),
     "Build and review the complete 75-second six-scene, 14-shot slice with captions."),
    ("Validation", ("cpu-tests",),
     "Run deliberate defects, independent reviews, viewer study, and owner cut approval."),
    ("Full pilot", (), "Complete 12 experiments, eight chapters, release package, and owner authorization."),
    ("Repeatability", (), "Produce PAM-002 and PAM-003 and compare cost and audience outcomes."),
)


@dataclass(frozen=True)
class Step:
    name: str
    phases: tuple[str, ...]
    requires: tuple[str, ...]
    inputs: tuple[Path, ...]
    outputs: tuple[Path, ...]
    action: Callable[[], None]


def _run_command(argv: list[str], cwd: Path, report: Path, *, env: dict | None = None) -> None:
    start = time.monotonic()
    result = subprocess.run(argv, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=600, check=False)
    write_json_atomic(report, {"argv": argv, "returncode": result.returncode,
                               "elapsed_seconds": round(time.monotonic() - start, 3),
                               "stdout": result.stdout[-20000:], "stderr": result.stderr[-20000:]})
    if result.returncode:
        raise RuntimeError(f"{argv[0]} exited {result.returncode}; see {report}")


def _files(paths: tuple[Path, ...]) -> dict[str, str]:
    return {str(path): digest(path) for path in paths}


def _reusable(record: dict | None, inputs: tuple[Path, ...], outputs: tuple[Path, ...]) -> bool:
    if not record or record.get("status") not in ("completed", "reused"):
        return False
    try:
        return record["inputs"] == _files(inputs) and record["outputs"] == _files(outputs)
    except (OSError, KeyError):
        return False


def _steps(project: Path, root: Path, model: Path, episode: Path | None,
           research_python: Path, scene04_audio: Path | None,
           scene04_alignment: Path | None) -> list[Step]:
    evidence = root / "evidence"
    trace = evidence / "pam-001-trace"
    model_files = tuple(model / name for name in (
        "README.md", "config.json", "model.safetensors", "tokenizer.json",
        "tokenizer_config.json", "special_tokens_map.json", "vocab.json", "merges.txt"))
    code_files = tuple(sorted((*project.glob("src/**/*.py"), *project.glob("tests/**/*.py"),
                               *project.glob("scripts/research/*.py"))))

    def doctor() -> None:
        from studio.foundation.compute import environment_report
        from studio.foundation.compute.readiness import assess
        report = environment_report()
        assess(report, ["video", "audio", "blender", "cuda", "qwen", "whisperx"])
        write_json_atomic(evidence / "doctor.json", report)

    steps = [
        Step("doctor", ("01", "18"), (), (), (evidence / "doctor.json",), doctor),
        Step("cpu-tests", ("00", "01", "02", "10"), (), code_files,
             (evidence / "cpu_tests.json",),
             lambda: _run_command([sys.executable, "-m", "pytest", "-q", "tests"],
                                  project, evidence / "cpu_tests.json")),
        Step("tokens", ("02", "06", "10"), (), (research_python,) + model_files[0:2] + model_files[3:] +
             (project / "scripts/research/collect_pam_001_tokens.py",),
             (trace / "token_trace.json", trace / "token_manifest.json"),
             lambda: _run_command([str(research_python), "-m", "scripts.research.collect_pam_001_tokens",
                                   "--model-dir", str(model), "--output-dir", str(trace)],
                                  project, evidence / "tokens_command.json")),
        Step("embeddings", ("02", "06", "10"), ("tokens",), (research_python,) + model_files +
             (project / "scripts/research/collect_pam_001_embedding.py",),
             (trace / "embedding_trace.json", trace / "trace_manifest.json"),
             lambda: _run_command([str(research_python), "-m", "scripts.research.collect_pam_001_embedding",
                                   "--model-dir", str(model), "--output-dir", str(trace)],
                                  project, evidence / "embeddings_command.json")),
        Step("independent-trace-check", ("02", "10"), ("embeddings",),
             (research_python,) + model_files + (trace / "token_trace.json", trace / "embedding_trace.json",
                            project / "scripts/research/validate_pam_001_embedding.py"),
             (trace / "validation_report.json",),
             lambda: _run_command([str(research_python), "-m", "scripts.research.validate_pam_001_embedding",
                                   "--model-dir", str(model), "--output-dir", str(trace)],
                                  project, evidence / "validation_command.json")),
    ]
    preview = trace / "scene-04-lookup-preview.png"
    steps.append(Step("visual-binding", ("03", "06", "10"), ("independent-trace-check",),
                      (trace / "embedding_trace.json", trace / "validation_report.json",
                       project / "scripts/research/render_pam_001_lookup_preview.py"),
                      (preview, trace / "scene-04-binding.json"),
                      lambda: _run_command([sys.executable, "-m", "scripts.research.render_pam_001_lookup_preview",
                                            "--output-dir", str(trace)], project,
                                           evidence / "visual_binding_command.json")))
    renderer = project / "cache/renderer-bench/hyperframes/node_modules/.bin/hyperframes"
    renderer_project = root / "hyperframes-scene04"
    steps.append(Step("renderer-composition", ("06", "18"), ("visual-binding",),
                      (renderer, trace / "embedding_trace.json", trace / "validation_report.json",
                       project / "scripts/research/prepare_pam_001_hyperframes.py"),
                      (renderer_project / "index.html", renderer_project / "benchmark_input.json"),
                      lambda: _run_command([sys.executable, "-m", "scripts.research.prepare_pam_001_hyperframes",
                                            "--trace-dir", str(trace), "--project-dir", str(renderer_project)],
                                           project, evidence / "renderer_composition_command.json")))

    def render_candidate() -> None:
        browser = shutil.which("google-chrome") or shutil.which("chromium")
        environment = {**os.environ, "HYPERFRAMES_NO_TELEMETRY": "1",
                       "XDG_CACHE_HOME": str(project / "cache/renderer-bench/xdg-cache")}
        if browser:
            environment["PUPPETEER_EXECUTABLE_PATH"] = browser
        _run_command([str(renderer), "check", str(renderer_project)], project,
                     evidence / "renderer_check.json", env=environment)
        _run_command([str(renderer), "render", str(renderer_project), "--fps", "24", "--workers", "1",
                      "--no-browser-gpu", "--output", str(evidence / "hyperframes-b03.mp4")],
                     project, evidence / "renderer_render.json", env=environment)
        media = evidence / "hyperframes-b03.mp4"
        inspected = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=codec_name,width,height,nb_frames,r_frame_rate", "-show_entries",
             "format=duration", "-of", "json", str(media)],
            cwd=project, text=True, capture_output=True, timeout=30, check=True,
        )
        probe = json.loads(inspected.stdout)
        stream = probe["streams"][0]
        if (stream["width"], stream["height"], stream["r_frame_rate"],
                int(stream["nb_frames"]), float(probe["format"]["duration"])) != (
                1920, 1080, "24/1", 240, 10.0):
            raise ValueError("candidate media differs from the 10-second 1080p/24 frame contract")
        write_json_atomic(evidence / "renderer_media.json", {
            "status": "candidate_unreviewed", "source_trace_sha256":
                json.loads((renderer_project / "benchmark_input.json").read_text())["trace_sha256"],
            "media_sha256": digest(media), "probe": probe,
        })

    steps.append(Step("renderer-candidate", ("06", "18"), ("renderer-composition",),
                      (renderer, renderer_project / "index.html", renderer_project / "benchmark_input.json"),
                      (evidence / "hyperframes-b03.mp4", evidence / "renderer_check.json",
                       evidence / "renderer_render.json", evidence / "renderer_media.json"),
                      render_candidate))
    if scene04_audio is not None and scene04_alignment is not None:
        def scene04() -> None:
            from studio.production.pam_scene04 import build_scene04
            build_scene04(trace, scene04_audio, scene04_alignment, root / "scene04-work",
                          renderer, evidence / "scene04.mp4")
        steps.append(Step("scene04", ("05", "06", "09", "10", "11"),
                          ("independent-trace-check", "renderer-candidate"),
                          (scene04_audio, scene04_alignment,
                           *((scene04_audio.with_suffix(".json"),)
                             if scene04_audio.with_suffix(".json").is_file() else ()),
                           renderer,
                           trace / "embedding_trace.json", trace / "validation_report.json",
                           project / "src/studio/production/pam_scene04.py",
                           project / "scripts/research/prepare_pam_001_hyperframes.py",
                           project / "scripts/research/render_pam_001_lookup_preview.py"),
                          (evidence / "scene04.mp4", root / "scene04-work/result.json",
                           root / "scene04-work/captions.srt"), scene04))
    if episode is not None:
        config = project / "configs/studio.json"
        def compile_and_build() -> None:
            from studio.production.compiler.plan import compile_episode
            from studio.pipelines.end_to_end.build import build
            compiled = compile_episode(episode, config, "preview")
            state = build(compiled, root / "builds", changed_only=True)
            write_json_atomic(evidence / "episode_build.json", {
                "state": state["state"], "build_id": state["id"],
                "jobs": {name: job["state"] for name, job in state["jobs"].items()},
                "output_root": str(compiled.root(root / "builds")),
            })
        steps.append(Step("episode-build", ("02", "09", "11"), ("doctor",),
                          (episode, config), (evidence / "episode_build.json",), compile_and_build))
    return steps


def run_all(project: Path, root: Path, model: Path, *, episode: Path | None = None,
            resume: bool = False, research_python: Path | None = None,
            scene04_audio: Path | None = None, scene04_alignment: Path | None = None,
            steps_override: list[Step] | None = None) -> dict:
    """Run all available technical steps and persist every transition.

    Blocked steps do not stop independent work. A failed dependency blocks its
    descendants, while a later invocation with --resume retries failed steps.
    """
    project, root, model = project.resolve(), root.resolve(), model.resolve()
    # Keep the virtualenv's python symlink intact: resolve() selects its base
    # interpreter and silently drops the isolated packages.
    research_python = (research_python or project / "cache/venvs/qwen3-tts/bin/python").absolute()
    episode = episode.resolve() if episode else None
    if (scene04_audio is None) != (scene04_alignment is None):
        raise ValueError("Scene 04 requires both --scene04-audio and --scene04-alignment")
    scene04_audio = scene04_audio.resolve() if scene04_audio else None
    scene04_alignment = scene04_alignment.resolve() if scene04_alignment else None
    root.mkdir(parents=True, exist_ok=True)
    (root / "evidence").mkdir(exist_ok=True)
    previous = None
    if resume and (root / "latest.json").exists():
        previous = json.loads((root / "latest.json").read_text(encoding="utf-8"))
    steps = steps_override if steps_override is not None else _steps(project, root, model, episode,
                                                                     research_python, scene04_audio,
                                                                     scene04_alignment)
    names = {step.name for step in steps}
    if len(names) != len(steps):
        raise ValueError("duplicate step name")
    order = topological_order({step.name: step.requires for step in steps})
    by_name = {step.name: step for step in steps}
    steps = [by_name[name] for name in order]
    state = {"schema_version": 1, "started_ns": time.time_ns(), "project": str(project),
             "root": str(root), "steps": {}, "phases": {}, "milestones": {},
             "note": "Technical evidence is separate from creative, rights, and owner approval."}

    def save() -> None:
        write_json_atomic(root / "latest.json", state)

    save()
    for step in steps:
        record: dict = {"phases": list(step.phases), "requires": list(step.requires)}
        state["steps"][step.name] = record
        missing = [str(path) for path in step.inputs if not path.is_file()]
        unmet = [dep for dep in step.requires
                 if state["steps"][dep]["status"] not in ("completed", "reused")]
        if missing or unmet:
            record.update(status="blocked", missing_inputs=missing, unmet_dependencies=unmet)
            save()
            continue
        prior = (previous or {}).get("steps", {}).get(step.name)
        if resume and step.name != "doctor" and _reusable(prior, step.inputs, step.outputs):
            record.update(status="reused", inputs=prior["inputs"], outputs=prior["outputs"])
            save()
            continue
        record.update(status="running", started_ns=time.time_ns())
        save()
        try:
            for output in step.outputs:
                output.parent.mkdir(parents=True, exist_ok=True)
            step.action()
            record.update(status="completed", inputs=_files(step.inputs),
                          outputs=_files(step.outputs), elapsed_ns=time.time_ns() - record["started_ns"])
        except (Exception, KeyboardInterrupt) as error:
            record.update(status="failed", error=f"{type(error).__name__}: {error}")
            save()
            if isinstance(error, KeyboardInterrupt):
                raise
            continue
        save()

    for number, title in enumerate(PHASES):
        phase = f"{number:02d}"
        evidence_steps = [name for name, item in state["steps"].items() if phase in item["phases"]]
        state["phases"][phase] = {"title": title, "status": "open",
                                  "technical_steps": evidence_steps, "acceptance_gate": GATES[phase]}
    for number, (title, related, gate) in enumerate(MILESTONE_GATES):
        state["milestones"][f"P{number}"] = {
            "title": title, "status": "open", "acceptance_gate": gate,
            "technical_steps": {name: state["steps"][name]["status"]
                                for name in related if name in state["steps"]},
        }
    state["finished_ns"] = time.time_ns()
    save()
    return state
