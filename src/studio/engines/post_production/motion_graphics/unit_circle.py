"""A continuously animated, visual-first explanation of sin²θ + cos²θ = 1."""

import math


BLUE = "#70d2f4"
GOLD = "#ffc971"
WHITE = "#f5f2e9"
MUTED = "#a8b8c0"
GRID = "#273842"


def _ease(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3.0 - 2.0 * value)


def _layout(vertical: bool) -> tuple[float, float, float]:
    return (540, 795, 290) if vertical else (970, 500, 305)


def _geometry(canvas, angle: float, *, shadows: bool) -> tuple[float, float, float, float, float]:
    cx, cy, radius = _layout(canvas.vertical)
    px = cx + radius * math.cos(angle)
    py = cy - radius * math.sin(angle)
    extent = radius + 74

    canvas.line(cx - extent, cy, cx + extent, cy, GRID, 2)
    canvas.line(cx, cy - extent, cx, cy + extent, GRID, 2)
    canvas.circle(cx, cy, radius, outline="#526772", width=3)
    canvas.circle(cx, cy, 5, fill=MUTED)

    if shadows:
        canvas.line(cx, cy, px, cy, BLUE, 8)
        canvas.line(px, cy, px, py, GOLD, 8)
        canvas.circle(px, cy, 8, fill=BLUE)
        if 0 < angle < math.pi / 2:
            canvas.text((cx + px) / 2, cy + 24, "cos θ", 33, 240,
                        color=BLUE, bold=True, max_lines=1, center=True)
            canvas.text(px + 24, (cy + py) / 2 - 18, "sin θ", 33, 200,
                        color=GOLD, bold=True, max_lines=1)

    canvas.line(cx, cy, px, py, WHITE, 6)
    canvas.circle(px, py, 16, fill=WHITE, outline=BLUE, width=4)
    canvas.circle(cx, cy, 5, fill=WHITE)
    return cx, cy, px, py, radius


def _trail(canvas, start: float, end: float) -> None:
    cx, cy, radius = _layout(canvas.vertical)
    steps = max(1, int(abs(end - start) * radius / 12))
    for index in range(steps):
        a = start + (end - start) * index / steps
        b = start + (end - start) * (index + 1) / steps
        canvas.line(cx + radius * math.cos(a), cy - radius * math.sin(a),
                    cx + radius * math.cos(b), cy - radius * math.sin(b), BLUE, 5)


def _square(canvas, x0: float, y0: float, x1: float, y1: float, fill: str, outline: str) -> None:
    canvas.draw.rectangle(canvas.points(x0, y0, x1, y1), fill=fill,
                          outline=outline, width=max(2, canvas.px(3)))


def _equation(canvas, y: float) -> None:
    center = 540 if canvas.vertical else 960
    size = 43 if canvas.vertical else 46
    for offset, value, color, width in (
        (-160, "cos²θ", BLUE, 220), (-55, "+", WHITE, 60),
        (55, "sin²θ", GOLD, 220), (190, "= 1", WHITE, 100),
    ):
        canvas.text(center + offset, y, value, size, width, color=color,
                    bold=True, max_lines=1, center=True)


def draw(canvas, renderer: str, heading: str, seconds: float, duration: int) -> None:
    progress = max(0.0, min(1.0, seconds / max(1, duration)))
    title_x = 86 if canvas.vertical else 110
    title_y = 150 if canvas.vertical else 80
    canvas.text(title_x, title_y, heading, 56 if canvas.vertical else 60,
                900 if canvas.vertical else 1650, bold=True, max_lines=2)

    if renderer == "unit-circle-point":
        angle = 0.22 + 2 * math.pi * _ease(progress)
        _trail(canvas, 0.22, angle)
        _geometry(canvas, angle, shadows=False)
        message = "One point. One fixed distance."
    elif renderer == "unit-circle-shadows":
        angle = 0.28 + (math.pi / 4 - 0.28) * _ease(progress)
        _trail(canvas, 0.28, angle)
        _geometry(canvas, angle, shadows=True)
        message = "Two changing shadows."
    elif renderer == "unit-circle-squares":
        cx, cy, px, py, radius = _geometry(canvas, math.pi / 4, shadows=True)
        side_x = (px - cx) * _ease((seconds - 1) / 3)
        side_y = (cy - py) * _ease((seconds - 4) / 3)
        if side_x > 2:
            _square(canvas, cx, cy + 12, cx + side_x, cy + 12 + side_x,
                    "#1b4658", BLUE)
            if side_x > 140:
                canvas.text(cx + side_x / 2, cy + side_x / 2 + 5, "cos²θ", 32, 170,
                            color=BLUE, bold=True, max_lines=1, center=True)
        if side_y > 2:
            _square(canvas, px + 12, cy - side_y, px + 12 + side_y, cy,
                    "#5b462d", GOLD)
            if side_y > 140:
                canvas.text(px + 12 + side_y / 2, cy - side_y / 2 - 20, "sin²θ", 32, 170,
                            color=GOLD, bold=True, max_lines=1, center=True)
        if seconds >= 7:
            canvas.text((cx + px) / 2 - 34, (cy + py) / 2 - 58, "1", 34, 80,
                        color=WHITE, bold=True, max_lines=1)
        message = "cos²θ + sin²θ = 1" if seconds >= 7 else ""
    else:
        angle = math.pi / 4 + 2 * math.pi * _ease(progress)
        _trail(canvas, math.pi / 4, angle)
        _geometry(canvas, angle, shadows=True)
        x = 140 if canvas.vertical else 350
        y = 1430 if canvas.vertical else 870
        width = 800 if canvas.vertical else 1220
        cosine = math.cos(angle) ** 2
        _square(canvas, x, y, x + width * cosine, y + 48, "#1b4658", BLUE)
        _square(canvas, x + width * cosine, y, x + width, y + 48, "#5b462d", GOLD)
        canvas.text(x, y - 56, "cos²θ", 30, 220, color=BLUE, bold=True, max_lines=1)
        canvas.text(x + width - 150, y - 56, "sin²θ", 30, 220,
                    color=GOLD, bold=True, max_lines=1)
        message = "cos²θ + sin²θ = 1"

    baseline = 1580 if canvas.vertical else 972
    if message == "cos²θ + sin²θ = 1":
        _equation(canvas, baseline)
    else:
        canvas.text(540 if canvas.vertical else 960, baseline, message,
                    43 if canvas.vertical else 46, 900 if canvas.vertical else 1600,
                    color=WHITE, bold=True, max_lines=1, center=True)
