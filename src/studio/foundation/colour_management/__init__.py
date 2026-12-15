"""Color metadata carried between render and delivery jobs."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ColourProfile:
    primaries: str
    transfer: str
    matrix: str

    def __post_init__(self) -> None:
        if self.primaries not in ("bt709", "bt2020"):
            raise ValueError("unsupported color primaries")
        if self.transfer not in ("bt709", "srgb", "smpte2084"):
            raise ValueError("unsupported transfer function")
        if self.matrix not in ("bt709", "bt2020nc", "rgb"):
            raise ValueError("unsupported color matrix")


HD_VIDEO = ColourProfile("bt709", "bt709", "bt709")
