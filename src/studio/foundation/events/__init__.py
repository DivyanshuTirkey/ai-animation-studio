"""Stable, frame-resolved anchors shared by picture and sound."""

from dataclasses import dataclass

from studio.foundation.contracts import stable_id


@dataclass(frozen=True)
class EventAnchor:
    event_id: str
    frame: int

    def __post_init__(self) -> None:
        stable_id(self.event_id)
        if type(self.frame) is not int or self.frame < 0:
            raise ValueError("event frame must be a nonnegative integer")


class EventIndex:
    def __init__(self, anchors: tuple[EventAnchor, ...] | list[EventAnchor]):
        self._frames = {}
        for anchor in anchors:
            if anchor.event_id in self._frames:
                raise ValueError(f"duplicate event ID: {anchor.event_id}")
            self._frames[anchor.event_id] = anchor.frame

    def frame(self, event_id: str) -> int:
        try:
            return self._frames[stable_id(event_id)]
        except KeyError as error:
            raise ValueError(f"unknown event ID: {event_id}") from error
