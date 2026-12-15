"""Exact frame and audio sample conversions for a production clock."""

from dataclasses import dataclass
from fractions import Fraction


def _nonnegative(value: int, label: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"{label} must be a nonnegative integer")
    return value


@dataclass(frozen=True)
class ProjectClock:
    fps: Fraction
    sample_rate: int

    def __post_init__(self) -> None:
        if isinstance(self.fps, bool):
            raise ValueError("invalid fps")
        try:
            fps = Fraction(self.fps)
        except (TypeError, ValueError, ZeroDivisionError) as exc:
            raise ValueError("invalid fps") from exc
        if fps <= 0 or fps > 240:
            raise ValueError("fps must be greater than zero and at most 240")
        if type(self.sample_rate) is not int or self.sample_rate <= 0:
            raise ValueError("sample_rate must be a positive integer")
        object.__setattr__(self, "fps", fps)

    def frame_to_sample(self, frame: int) -> int:
        """Round an absolute frame boundary to the nearest sample, half up."""
        exact = Fraction(_nonnegative(frame, "frame") * self.sample_rate, 1) / self.fps
        return (2 * exact.numerator + exact.denominator) // (2 * exact.denominator)

    def sample_to_frame(self, sample: int) -> int:
        """Round an absolute sample position to the nearest frame, half up."""
        exact = Fraction(_nonnegative(sample, "sample"), self.sample_rate) * self.fps
        return (2 * exact.numerator + exact.denominator) // (2 * exact.denominator)

    def seconds_at_frame(self, frame: int) -> Fraction:
        return Fraction(_nonnegative(frame, "frame"), 1) / self.fps

    def duration_frames(self, offset_seconds: int, seconds: int) -> int:
        """Round endpoints of the ideal timeline once, including for isolated shots."""
        start = _nonnegative(offset_seconds, "offset") * self.fps + Fraction(1, 2)
        frames = int(start + _nonnegative(seconds, "duration") * self.fps) - int(start)
        if frames < 1:
            raise ValueError("shot duration is less than one frame")
        return frames

    def scene_frame(self, global_frame: int, scene_start: int) -> int:
        _nonnegative(scene_start, "scene_start")
        if global_frame < scene_start:
            raise ValueError("frame precedes scene")
        return _nonnegative(global_frame, "global_frame") - scene_start
