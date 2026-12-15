# AI Animation Studio

A modular, code-driven studio for automated animated video production.

Studio work follows the [constitution](STUDIO_CONSTITUTION.md). The [studio-production skill](skills/studio-production/SKILL.md) provides research, production handoff, and review workflows. The [role registry](skills/registry.json) tracks which specialist skills have been studied, tested, and approved.

## Objectives

- Procedural character and world generation
- GPU-accelerated geometry and animation
- Automated cinematography and rendering
- Programmable video editing and compositing
- Automated voice, audio and subtitle production
- Native 1080p video delivery
- Local-first development

## Current phase

Phase 0: Project foundation.

The architecture is initialized, but the production engines
are not implemented yet.

## Initialize

    python bootstrap.py

## Test the project scaffold

    python -m unittest discover -s tests/smoke -v
