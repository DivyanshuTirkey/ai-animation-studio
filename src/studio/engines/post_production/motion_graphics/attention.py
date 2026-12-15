"""Deterministic motion for the counting exercise and its replay."""

from dataclasses import dataclass
from math import sin, tau


DURATION = 8


@dataclass(frozen=True)
class Token:
    shape: str
    x: float
    y: float
    radius: float


def positions(seconds: float) -> tuple[Token, ...]:
    tokens = []
    for index, (start, lane, direction) in enumerate((
        (0.10, 0.24, 1), (1.55, 0.70, -1), (3.25, 0.37, 1), (5.65, 0.66, -1),
    )):
        progress = (seconds - start) / 2.1
        if 0 <= progress <= 1:
            tokens.append(Token(
                f"circle-{index}", 0.5 + direction * (progress - 0.5) * 1.08,
                lane + 0.035 * sin(progress * tau), 0.036,
            ))

    for index, (x, y) in enumerate(((0.18, 0.42), (0.42, 0.84), (0.70, 0.18), (0.81, 0.56))):
        angle = tau * (seconds / 4.8 + index / 4)
        tokens.append(Token(
            "square", x + 0.13 * sin(angle), y + 0.053 * sin(angle + tau / 4), 0.027,
        ))

    progress = (seconds - 3.2) / 2.8
    if 0 <= progress <= 1:
        tokens.append(Token("diamond", 1.06 - 1.12 * progress, 0.51, 0.035))
    return tuple(tokens)
