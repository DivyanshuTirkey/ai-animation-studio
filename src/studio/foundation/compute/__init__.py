"""Read-only checks for locally available compute and media tools."""

import importlib.util
import platform
import shutil
import subprocess
import sys


def _version(command: str, *arguments: str) -> dict:
    path = shutil.which(command)
    if path is None:
        return {"available": False, "reason": "executable not found"}
    try:
        result = subprocess.run(
            [path, *arguments], capture_output=True, text=True, timeout=8, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"available": False, "reason": str(error)}
    output = (result.stdout or result.stderr).splitlines()
    return {
        "available": result.returncode == 0,
        "path": path,
        "version": output[0].strip() if output else "",
        "exit_code": result.returncode,
    }


def _ffmpeg_features() -> dict:
    executable = shutil.which("ffmpeg")
    if executable is None:
        return {"libx264": False, "aac": False, "flite": False}
    found = {}
    for argument, names in (("-encoders", ("libx264", "aac")),
                            ("-filters", ("flite",))):
        try:
            result = subprocess.run(
                [executable, "-hide_banner", argument],
                capture_output=True, text=True, timeout=8, check=False,
            )
            lines = result.stdout.splitlines() if result.returncode == 0 else []
        except (OSError, subprocess.TimeoutExpired):
            lines = []
        for name in names:
            found[name] = any(line.split()[1:2] == [name] for line in lines)
    return found


def environment_report() -> dict:
    tools = {
        "ffmpeg": _version("ffmpeg", "-version"),
        "ffprobe": _version("ffprobe", "-version"),
        "blender": _version("blender", "--background", "--factory-startup", "--python-exit-code", "1",
                            "--python-expr", "import bpy; print(bpy.app.version_string)"),
        "nvidia_smi": _version("nvidia-smi", "--query-gpu=name,memory.total,driver_version",
                                "--format=csv,noheader"),
        "node": _version("node", "--version"),
        "npm": _version("npm", "--version"),
    }
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "tools": tools,
        "ffmpeg_features": _ffmpeg_features(),
        "python_packages": {
            name: importlib.util.find_spec(name) is not None
            for name in ("PIL", "numpy", "scipy", "torch")
        },
        "gpu_compute_verified": False,
    }
