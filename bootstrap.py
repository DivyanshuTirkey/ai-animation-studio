
from pathlib import Path
import json


ROOT = Path(__file__).resolve().parent

PACKAGE_ROOT = Path("src/studio")


# ============================================================
# 1. PYTHON PACKAGE ARCHITECTURE
# ============================================================

PACKAGE_GROUPS = {

    # --------------------------------------------------------
    # SHARED FOUNDATION
    # --------------------------------------------------------

    "foundation": """
        contracts
        ir
        mathematics
        spatial
        time
        events
        graphs
        assets
        storage
        configuration
        diagnostics
        colour_management
    """,

    "foundation/mathematics": """
        linear_algebra
        calculus
        interpolation
        curves
        transformations
        numerical_solvers
    """,

    "foundation/compute": """
        devices
        backends/cpu
        backends/cuda
        memory
        execution
        kernels
        operations
        profiling
    """,

    "foundation/spatial": """
        bounding_volumes
        bvh
        spatial_hash
        nearest_neighbor
        collision_queries
    """,

    # --------------------------------------------------------
    # CHARACTER ENGINE
    # --------------------------------------------------------

    "engines/character": """
        core
        compiler
        musculature
        soft_tissue
        materials
        wardrobe
        accessories
        optimization
        interchange
        validation
        api
    """,

    "engines/character/anatomy": """
        body_plans
        head
        torso
        upper_limbs
        lower_limbs
        hands
        feet
        appendages
    """,

    "engines/character/morphology": """
        body
        craniofacial
        proportions
        asymmetry
        constraints
    """,

    "engines/character/geometry": """
        representations
        buffers
        primitives
        curves
        surfaces
        construction
        assembly
        operations
        processing
        kernels
    """,

    "engines/character/topology": """
        templates
        connectivity
        edge_loops
        retopology
        subdivision
        simplification
    """,

    "engines/character/volumetric": """
        sdf
        fields
        grids
        extraction
        kernels
    """,

    "engines/character/sculpting": """
        brushes
        modifiers
        features
        stylization
        kernels
    """,

    "engines/character/skeleton": """
        joints
        chains
        facial
        secondary
    """,

    "engines/character/rigging": """
        controls
        kinematics
        constraints
        drivers
    """,

    "engines/character/deformation": """
        skinning
        morph_targets
        correctives
        cages
        kernels
    """,

    "engines/character/facial": """
        anatomy
        expressions
        gaze
        speech
        micro_expressions
    """,

    "engines/character/appearance": """
        skin
        hair
        eyes
        special
    """,

    # --------------------------------------------------------
    # WORLD AND ENVIRONMENT ENGINES
    # --------------------------------------------------------

    "engines/world": """
        geography
        maps
        terrain
        regions
        settlements
        navigation
        world_state
        procedural
    """,

    "engines/environment": """
        landscapes
        architecture
        vegetation
        interiors
        weather
        atmosphere
        water
        procedural
    """,

    "engines/props": """
        construction
        furniture
        tools
        objects
        attachments
        interactions
    """,

    # --------------------------------------------------------
    # ANIMATION AND PERFORMANCE
    # --------------------------------------------------------

    "engines/animation": """
        core
        poses
        clips
        keyframes
        blending
        retargeting
        locomotion
        gestures
        interaction
        procedural
        constraints
        state_machines
    """,

    "engines/physics": """
        rigid_body
        soft_body
        cloth
        hair
        collisions
        particles
        solvers
        kernels
    """,

    "engines/behaviour": """
        personality
        emotion
        attention
        reactions
        idle
        performance
    """,

    # --------------------------------------------------------
    # VIRTUAL PRODUCTION
    # --------------------------------------------------------

    "engines/scene": """
        layout
        assembly
        staging
        blocking
        interactions
        simulation
        continuity
    """,

    "engines/cinematography": """
        camera
        lenses
        composition
        shot_types
        movement
        coverage
        planning
        continuity
        styles
    """,

    "engines/lighting": """
        sources
        rigs
        environment
        automation
        shadows
        exposure
        presets
    """,

    # --------------------------------------------------------
    # RENDERING
    # --------------------------------------------------------

    "engines/rendering": """
        core
        compiler
        scheduler
        passes
        quality
        denoising
        outputs
        optimization
    """,

    # --------------------------------------------------------
    # DIALOGUE, VOICE AND AUDIO
    # --------------------------------------------------------

    "engines/dialogue": """
        scripts
        timing
        alignment
        phonemes
        visemes
        delivery
    """,

    "engines/voice": """
        synthesis
        voices
        emotion
        pronunciation
        processing
    """,

    "engines/audio": """
        core
        dialogue
        music
        foley
        ambience
        spatial
        mixing
        mastering
        analysis
    """,

    # --------------------------------------------------------
    # EDITING AND POST-PRODUCTION
    # --------------------------------------------------------

    "engines/post_production": """
        core
        media
        transitions
        typography
        colour_grading
        subtitles
        encoding
        delivery
        compiler
        validation
        api
    """,

    "engines/post_production/timeline": """
        tracks
        clips
        keyframes
        interchange
    """,

    "engines/post_production/editorial": """
        pacing
        cutting
        storytelling
        continuity
        optimization
    """,

    "engines/post_production/compositing": """
        layers
        masking
        depth
        relighting
        kernels
    """,

    "engines/post_production/visual_effects": """
        cinematic
        atmospheric
        optical
        action
        particles
        distortion
    """,

    "engines/post_production/motion_graphics": """
        components
        compositions
        templates
        maps
        infographics
    """,

    # --------------------------------------------------------
    # QUALITY CONTROL
    # --------------------------------------------------------

    "engines/quality_control": """
        structural
        visual
        geometry
        animation
        continuity
        editorial
        audio
        delivery
        licensing
    """,

    # --------------------------------------------------------
    # AI INTELLIGENCE
    # --------------------------------------------------------

    "intelligence": """
        providers
        creative_direction
        storytelling
        character_design
        performance_direction
        cinematography
        editorial
        production_planning
        evaluation
    """,

    # --------------------------------------------------------
    # PRODUCTION MANAGEMENT
    # --------------------------------------------------------

    "production": """
        compiler
        scheduler
        continuity
        revisions
        manifests
        dependencies
        checkpoints
    """,

    # --------------------------------------------------------
    # PRODUCTION PIPELINES
    # --------------------------------------------------------

    "pipelines": """
        character_build
        animation_build
        scene_build
        preview
        rendering
        editing
        post_processing
        delivery
        end_to_end
    """,

    # --------------------------------------------------------
    # EXTERNAL SOFTWARE ADAPTERS
    # --------------------------------------------------------

    "backends": """
        blender
        ffmpeg
        remotion
        threejs
        otio
        tts
        alignment
    """,

    "api": """
        cli
        python
        commands
    """,
}


# ============================================================
# 2. TRACKED NON-PYTHON DIRECTORIES
# ============================================================

TRACKED_DIRECTORIES = {

    "native": """
        cuda
        cpp
        bindings
        include
    """,

    "libraries": """
        characters
        archetypes
        anatomy
        meshes
        topology
        skeletons
        rigs
        morph_targets
        clothing
        hair
        accessories
        animations
        poses
        expressions
        environments
        worlds
        props
        materials
        textures
        shaders
        voices
        music
        sound_effects
        visual_effects
        motion_graphics
        editing_templates
        fonts
        licenses
        manifests
    """,

    "production": """
        projects
        series
        shorts
        experiments
    """,

    "applications": """
        character_lab
        world_editor
        animation_lab
        scene_editor
        timeline_editor
        production_dashboard
    """,

    "styles": """
        angular_polygonal
        stylized_realism
        cel_shaded
        painterly
        experimental
    """,

    "schemas": """
        character
        geometry
        skeleton
        animation
        world
        scene
        shot
        timeline
        audio
        rendering
        production
        assets
    """,

    "configs": """
        hardware
        compute
        character
        animation
        rendering
        editing
        audio
        production
    """,

    "tools": """
        setup
        diagnostics
        asset_import
        asset_validation
        mesh_inspection
        rig_inspection
        profiling
        migration
    """,

    "tests": """
        smoke
        unit
        integration
        geometry
        rigging
        deformation
        animation
        rendering
        editing
        audio
        visual_regression
        end_to_end
        fixtures
    """,

    "benchmarks": """
        hardware
        compute
        geometry
        volumetric
        deformation
        animation
        simulation
        rendering
        editing
        reports
    """,

    "experiments": """
        geometry
        anatomy
        topology
        cuda
        character_design
        shaders
        animation
        cinematography
        editing
        audio
    """,

    "examples": """
        characters
        animations
        scenes
        timelines
        productions
    """,

    "docs": """
        architecture
        decisions
        development
        specifications
        checkpoints
        tutorials
        api
    """,
}


# ============================================================
# 3. GENERATED / LOCAL DIRECTORIES
# ============================================================

LOCAL_DIRECTORIES = [
    "cache/geometry",
    "cache/compiled_assets",
    "cache/animations",
    "cache/simulations",
    "cache/render_frames",
    "cache/render_passes",
    "cache/proxies",
    "cache/audio",
    "cache/kernels",

    "output/characters",
    "output/models",
    "output/portraits",
    "output/turntables",
    "output/animations",
    "output/scenes",
    "output/composites",
    "output/videos",
    "output/thumbnails",
    "output/reports",

    "logs",
    ".local",
]


# ============================================================
# 4. DIRECTORY AND FILE UTILITIES
# ============================================================

def package_paths():
    """Return all package paths, including their ancestors."""

    paths = {Path(".")}

    for base, children in PACKAGE_GROUPS.items():
        for child in ("", *children.split()):

            path = Path(base) / child

            paths.add(path)
            paths.update(path.parents)

    return sorted(paths, key=str)


def tracked_paths():
    """Return all tracked content directory paths."""

    return [
        Path(base) / child
        for base, children in TRACKED_DIRECTORIES.items()
        for child in children.split()
    ]


def write_new(path, content=""):
    """Create a file only if it does not already exist."""

    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with path.open(
            "x",
            encoding="utf-8",
            newline="\n"
        ) as file:
            file.write(content)

        return True

    except FileExistsError:
        if not path.is_file():
            raise

        return False


# ============================================================
# 5. INITIAL PROJECT FILES
# ============================================================

GITIGNORE = """
# Python
__pycache__/
*.py[cod]
*.egg-info/
.pytest_cache/
.mypy_cache/
.ruff_cache/
.coverage
htmlcov/

# Virtual environments
.venv/
venv/
.env
.env.*

# Generated output
/cache/
/output/
/logs/
/.local/
/build/
/dist/

# Node and frontend development
node_modules/
.next/

# IDE and OS
.idea/
.vscode/
.DS_Store
Thumbs.db

# Blender backups
*.blend1
*.blend2
""".lstrip()


PYPROJECT = """
[build-system]
requires = ["setuptools>=64"]
build-backend = "setuptools.build_meta"

[project]
name = "ai-animation-studio"
version = "0.0.1"
description = "A programmable local-first animation and filmmaking studio"
readme = "README.md"
requires-python = ">=3.11"
dependencies = []

[project.optional-dependencies]
dev = ["pytest"]

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
""".lstrip()


README = """
# AI Animation Studio

A modular, code-driven studio for automated animated video production.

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
""".lstrip()


DEFAULT_CONFIG = {
    "studio": {
        "name": "AI Animation Studio",
        "version": "0.0.1"
    },

    "compute": {
        "preferred_backend": "cuda",
        "cpu_fallback": True,
        "target_gpu": "RTX 4060 Laptop",
        "nominal_vram_gib": 8
    },

    "production": {
        "width": 1920,
        "height": 1080,
        "fps": 24,
        "audio_sample_rate": 48000
    },

    "preview": {
        "width": 1280,
        "height": 720
    },

    "proxy": {
        "width": 960,
        "height": 540
    },

    "paths": {
        "libraries": "libraries",
        "production": "production",
        "cache": "cache",
        "output": "output"
    }
}


ARCHITECTURE = """
# Architecture

## Dependency direction

API / production pipelines
    -> intelligence and production orchestration
    -> domain engines
    -> shared foundation

External software integration is isolated in backend adapters.

## Rules

1. Foundation must not depend on domain engines.
2. Reusable engine logic belongs under src/studio.
3. Character definitions and reusable assets belong in libraries.
4. Episode specifications belong in production.
5. Generated assets belong in cache or output.
6. Every completed phase requires tests and a checkpoint report.
7. GPU workloads require measurement before optimization.
8. Source assets must not be destructively overwritten.

## Status

This is the initial target architecture, not an implemented engine.
""".lstrip()


CHECKPOINT = """
# Phase 0 - Project Foundation

Status: Pending verification

## Acceptance criteria

- [ ] Bootstrap script executes successfully.
- [ ] Directory structure exists.
- [ ] Python packages are importable.
- [ ] Default production configuration is valid.
- [ ] Re-running bootstrap preserves existing files.
- [ ] Smoke tests pass.
- [ ] Initial Git commit is created.

## Results

Record actual command output and any issues here.
""".lstrip()


# ============================================================
# 6. AUTOMATED SCAFFOLD TESTS
# ============================================================

SMOKE_TEST = '''
import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import bootstrap


class ScaffoldTests(unittest.TestCase):

    def test_python_packages_exist(self):

        for relative in bootstrap.package_paths():

            package = ROOT / "src/studio" / relative

            with self.subTest(package=str(relative)):
                self.assertTrue(package.is_dir())
                self.assertTrue(
                    (package / "__init__.py").is_file()
                )

    def test_python_packages_are_importable(self):

        for relative in bootstrap.package_paths():

            name = ".".join(
                ["studio", *relative.parts]
            )

            with self.subTest(package=name):
                self.assertIsNotNone(
                    importlib.import_module(name)
                )

    def test_content_directories_exist(self):

        for relative in bootstrap.tracked_paths():

            with self.subTest(directory=str(relative)):
                self.assertTrue(
                    (ROOT / relative).is_dir()
                )

    def test_local_directories_exist(self):

        for relative in bootstrap.LOCAL_DIRECTORIES:

            with self.subTest(directory=relative):
                self.assertTrue(
                    (ROOT / relative).is_dir()
                )

    def test_production_configuration(self):

        path = ROOT / "configs/studio.json"

        config = json.loads(
            path.read_text(encoding="utf-8")
        )

        production = config["production"]

        self.assertEqual(production["width"], 1920)
        self.assertEqual(production["height"], 1080)
        self.assertEqual(production["fps"], 24)
        self.assertEqual(
            production["audio_sample_rate"],
            48000
        )

    def test_bootstrap_preserves_existing_files(self):

        with tempfile.TemporaryDirectory() as directory:

            root = Path(directory)

            bootstrap.scaffold(root)

            readme = root / "README.md"

            readme.write_text(
                "My existing project documentation",
                encoding="utf-8"
            )

            bootstrap.scaffold(root)

            self.assertEqual(
                readme.read_text(encoding="utf-8"),
                "My existing project documentation"
            )


if __name__ == "__main__":
    unittest.main()
'''.lstrip()


# ============================================================
# 7. PROJECT GENERATOR
# ============================================================

def scaffold(root):

    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)

    # Create the root Python package.
    write_new(
        root / PACKAGE_ROOT / "__init__.py",
        '__version__ = "0.0.1"\\n'.replace("\\n", "\n")
    )

    # Create every Python package.
    for relative in package_paths():

        directory = root / PACKAGE_ROOT / relative

        directory.mkdir(parents=True, exist_ok=True)

        write_new(
            directory / "__init__.py",
            ""
        )

    # Create tracked content directories.
    for relative in tracked_paths():

        directory = root / relative

        directory.mkdir(parents=True, exist_ok=True)

        if not any(directory.iterdir()):
            write_new(directory / ".gitkeep")

    # Create generated and local directories.
    for relative in LOCAL_DIRECTORIES:

        (root / relative).mkdir(
            parents=True,
            exist_ok=True
        )

    # Create initial project files.
    files = {
        ".gitignore": GITIGNORE,
        "README.md": README,
        "pyproject.toml": PYPROJECT,

        "configs/studio.json":
            json.dumps(DEFAULT_CONFIG, indent=4) + "\n",

        "docs/architecture/overview.md":
            ARCHITECTURE,

        "docs/checkpoints/phase_00.md":
            CHECKPOINT,

        "tests/smoke/test_scaffold.py":
            SMOKE_TEST,
    }

    for relative, content in files.items():

        write_new(
            root / relative,
            content
        )


# ============================================================
# 8. ENTRY POINT
# ============================================================

def main():

    print("=" * 60)
    print("AI ANIMATION STUDIO")
    print("Phase 0: Project Foundation")
    print("=" * 60)

    scaffold(ROOT)

    print()
    print("Project structure created successfully.")
    print(f"Project root: {ROOT}")
    print(f"Python packages: {len(package_paths())}")
    print(f"Content directories: {len(tracked_paths())}")
    print()
    print("Existing files have been preserved.")
    print()
    print("Next step:")
    print("python -m unittest discover -s tests/smoke -v")


if __name__ == "__main__":
    main()
