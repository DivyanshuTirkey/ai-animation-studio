"""Pillow-based typography and scene renderers for local explainers."""

import os
import shutil
import subprocess
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from studio.engines.post_production.motion_graphics import attention, unit_circle
from studio.production.episode import Episode, Scene


BACKGROUND = "#111920"
PANEL = "#192630"
LINE = "#354952"
TEXT = "#f7f4e8"
MUTED = "#b7c7cb"
BLUE = "#77cffc"
GOLD = "#ffc86d"

RENDERERS = {"title", "text", "attention-puzzle", "attention-replay",
             "unit-circle-point", "unit-circle-shadows", "unit-circle-squares",
             "unit-circle-identity"}


@cache
def font_file(bold: bool) -> str | None:
    name = "STUDIO_FONT_BOLD" if bold else "STUDIO_FONT_REGULAR"
    if supplied := os.environ.get(name):
        path = Path(supplied).expanduser()
        if not path.is_file():
            raise ValueError(f"{name} does not point to a font file: {path}")
        return str(path.resolve())
    if shutil.which("fc-match"):
        pattern = "Noto Sans:style=Bold" if bold else "Noto Sans:style=Regular"
        result = subprocess.run(
            ["fc-match", "-f", "%{file}", pattern], capture_output=True, text=True, check=False,
        )
        if result.returncode == 0 and result.stdout and Path(result.stdout).is_file():
            return result.stdout
    return None


@cache
def _font(size: int, bold: bool) -> ImageFont.FreeTypeFont:
    path = font_file(bold)
    return ImageFont.truetype(path, size) if path else ImageFont.load_default(size=size)


def validate_scenes(episode: Episode) -> None:
    for index, scene in enumerate(episode.scenes, 1):
        if scene.renderer not in RENDERERS:
            raise ValueError(f"scene {index} has unknown renderer {scene.renderer!r}")
        if scene.renderer.startswith("attention-") and scene.seconds != attention.DURATION:
            raise ValueError(f"scene {index} must be {attention.DURATION} seconds for the attention exercise")


class Canvas:
    """Lay out at native aspect-specific coordinates and scale to the export size."""

    def __init__(self, size: tuple[int, int], image: Image.Image | None = None):
        self.vertical = size[1] > size[0]
        self.scale = size[0] / (1080 if self.vertical else 1920)
        self.image = Image.new("RGB", size, BACKGROUND) if image is None else image
        self.draw = ImageDraw.Draw(self.image)

    def px(self, value: float) -> int:
        return round(value * self.scale)

    def points(self, *values: float) -> tuple[int, ...]:
        return tuple(self.px(value) for value in values)

    def box(self, bounds, radius, *, fill=None, outline=None, width=1):
        self.draw.rounded_rectangle(
            self.points(*bounds), self.px(radius), fill=fill, outline=outline,
            width=max(1, self.px(width)),
        )

    def line(self, x0, y0, x1, y1, color, width=1):
        self.draw.line(self.points(x0, y0, x1, y1), fill=color, width=max(1, self.px(width)))

    def circle(self, x, y, radius, *, fill=None, outline=None, width=1):
        self.draw.ellipse(
            self.points(x - radius, y - radius, x + radius, y + radius),
            fill=fill, outline=outline, width=max(1, self.px(width)),
        )

    def diamond(self, x, y, radius, color):
        self.draw.polygon(
            [self.points(x, y - radius), self.points(x + radius, y),
             self.points(x, y + radius), self.points(x - radius, y)], fill=color,
        )

    def text(self, x, y, value, size, max_width, *, color=TEXT, bold=False, max_lines=3, center=False, box_height=None):
        if not value:
            return y
        for fitted in range(size, int(size * 0.74) - 1, -2):
            font = _font(self.px(fitted), bold)
            lines = []
            current = ""
            for word in value.split():
                combined = f"{current} {word}" if current else word
                if current and font.getlength(combined) > self.px(max_width):
                    lines.append(current)
                    current = word
                else:
                    current = combined
            lines.append(current)
            if len(lines) <= max_lines and all(font.getlength(line) <= self.px(max_width) for line in lines):
                break
        else:
            raise ValueError(f"Text does not fit in the {'vertical' if self.vertical else 'landscape'} layout: {value!r}")

        line_height = fitted * 1.21
        if box_height is not None:
            text_height = fitted + (len(lines) - 1) * line_height
            y += (box_height - text_height) / 2
        for index, line in enumerate(lines):
            self.draw.text(
                self.points(x, y + index * line_height), line, fill=color, font=font,
                anchor="mt" if center else "lt",
            )
        return y + len(lines) * line_height


def _header(canvas: Canvas, course: str) -> None:
    edge = 994 if canvas.vertical else 1824
    canvas.line(86, 126, edge, 126, LINE, 2)
    canvas.box((86, 74, 108, 96), 6, fill=BLUE)
    canvas.text(126, 72, course.replace("-", " ").title(), 26, edge - 126, color=MUTED, bold=True, max_lines=1)


def _card_art(canvas: Canvas, title: bool) -> None:
    x, y, radius = (540, 930, 298) if canvas.vertical else (1390, 497, 295)
    canvas.box((x - radius, y - radius, x + radius, y + radius), 36, fill=PANEL, outline=LINE, width=2)
    canvas.line(x - radius + 35, y, x + radius - 35, y, LINE, 2)
    canvas.line(x, y - radius + 35, x, y + radius - 35, LINE, 2)
    for ring in (0.38, 0.65, 0.87):
        canvas.circle(x, y, radius * ring, outline=LINE, width=2)
    canvas.circle(x, y, radius * 0.23, fill=BLUE if title else PANEL, outline=BLUE, width=4)
    canvas.circle(x, y, radius * 0.075, fill=BACKGROUND if title else BLUE)
    if not title:
        canvas.diamond(x + 0.54 * radius, y + 0.39 * radius, radius * 0.11, GOLD)
    for dx, dy in ((-0.56, -0.31), (0.51, -0.48), (-0.43, 0.60)):
        sx, sy = x + dx * radius, y + dy * radius
        canvas.box((sx - 14, sy - 14, sx + 14, sy + 14), 5, fill="#69848e")


def _card(canvas: Canvas, scene: Scene) -> None:
    if canvas.vertical:
        x, y, width = 86, 223, 908
        title_size, body_size = 112, 44
    else:
        x, y, width = 86, 245, 930
        title_size, body_size = 116, 45
    title = scene.renderer == "title"
    bottom = canvas.text(x, y, scene.heading, title_size if title else title_size - 17, width,
                         bold=True, max_lines=2 if canvas.vertical else 3)
    canvas.text(x, bottom + 28, scene.detail, body_size, width - 48, color=MUTED, max_lines=3)
    _card_art(canvas, title)


def _field_bounds(vertical: bool) -> tuple[int, int, int, int]:
    return (86, 572, 994, 1302) if vertical else (660, 174, 1834, 825)


def _field(canvas: Canvas, scene: Scene) -> None:
    x, y, width = (86, 222, 908) if canvas.vertical else (86, 294, 540)
    bottom = canvas.text(x, y, scene.heading, 97 if canvas.vertical else 78, width, bold=True)
    canvas.text(x, bottom + 26, scene.detail, 42 if canvas.vertical else 36, width - 35, color=MUTED)

    left, top, right, bottom = _field_bounds(canvas.vertical)
    canvas.box((left, top, right, bottom), 31, fill=PANEL, outline=LINE, width=2)
    center = (left + right) / 2
    for line in range(1, 8):
        x = left + (right - left) * line / 8
        if line != 4:
            canvas.line(x, top + 21, x, bottom - 21, "#263844")
    canvas.line(center, top + 23, center, bottom - 23, "#96b6c1", 3)
    for endpoint in (top + 23, bottom - 23):
        canvas.circle(center, endpoint, 5, fill="#96b6c1")


def _field_motion(canvas: Canvas, seconds: float, highlight: bool) -> None:
    left, top, right, bottom = _field_bounds(canvas.vertical)
    width, height = right - left, bottom - top
    # Clip tokens at the inner edge so they enter and leave the playfield cleanly.
    for token in attention.positions(seconds):
        radius = token.radius * height
        x, y = left + width * token.x, top + height * token.y
        if x - radius < left + 6 or x + radius > right - 6:
            continue
        if token.shape.startswith("circle-"):
            canvas.circle(x, y, radius, fill=BLUE)
            canvas.circle(x, y, radius * 0.56, outline="#377ba0", width=2)
        elif token.shape == "square":
            canvas.box((x - radius, y - radius, x + radius, y + radius), 5, fill="#78909b")
        else:
            canvas.diamond(x, y, radius, GOLD if highlight else "#9dabc3")
            if highlight:
                canvas.circle(x, y, radius * 1.48, outline=GOLD, width=3)


def background(size: tuple[int, int], episode: Episode, scene: Scene) -> Image.Image:
    canvas = Canvas(size)
    if scene.renderer.startswith("unit-circle-"):
        return canvas.image
    _header(canvas, episode.course)
    if scene.renderer.startswith("attention-"):
        _field(canvas, scene)
    else:
        _card(canvas, scene)
    return canvas.image


def render_frame(base: Image.Image, scene: Scene, seconds: float, caption: str) -> bytes:
    canvas = Canvas(base.size, base.copy())
    if scene.renderer.startswith("unit-circle-"):
        unit_circle.draw(canvas, scene.renderer, scene.heading, seconds, scene.seconds)
        return canvas.image.tobytes()
    if scene.renderer.startswith("attention-"):
        _field_motion(canvas, seconds, scene.renderer == "attention-replay")
    if caption:
        center, top, width = (540, 1510, 860) if canvas.vertical else (960, 884, 1420)
        height = 124 if canvas.vertical else 112
        canvas.box((center - width / 2, top, center + width / 2, top + height), 20, fill="#080e12", outline=LINE, width=2)
        canvas.text(center, top, caption, 41 if canvas.vertical else 39, width - 56,
                    bold=True, max_lines=2, center=True, box_height=height)
    return canvas.image.tobytes()
