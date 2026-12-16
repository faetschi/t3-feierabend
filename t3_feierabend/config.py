"""Public JSON settings. Reject unknown keys so typos don't silently change a route."""

import json
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Route:
    stopId: int
    line: str
    direction: str
    label: str
    color: str | None = None

    def __post_init__(self):
        if type(self.stopId) is not int or self.stopId <= 0:
            raise ValueError("stopId must be a positive platform ID")
        for value, limit in ((self.line, 6), (self.direction, 160), (self.label, 40)):
            if (
                not isinstance(value, str)
                or not value.strip()
                or len(value) > limit
                or not value.isprintable()
            ):
                raise ValueError(
                    f"Expected 1–{limit} printable characters, got {value!r}"
                )
        if self.color is not None and not re.fullmatch(r"#[a-fA-F0-9]{6}", self.color):
            raise ValueError("color must be #RRGGBB")


@dataclass(frozen=True)
class Config:
    routes: tuple[Route, ...]
    baseTheme: str | None = None
    refreshSeconds: int = 5
    lateAfterSeconds: int = 60
    showDirection: bool = False

    def __post_init__(self):
        if type(self.showDirection) is not bool:
            raise TypeError("showDirection must be true or false")
        if not 1 <= len(self.routes) <= 4:
            raise ValueError("Choose one to four routes")
        if self.baseTheme is not None and (
            not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", self.baseTheme)
            or self.baseTheme == "t3-feierabend"
        ):
            raise ValueError(
                "Use a published theme ID other than t3-feierabend, or null"
            )
        for key, low, high in (
            ("refreshSeconds", 5, 300),
            ("lateAfterSeconds", 1, 3600),
        ):
            value = getattr(self, key)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f"{key} must be an integer from {low} to {high}")


def load(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.get("routes"), list):
        raise TypeError("config.json needs a routes array")
    return Config(routes=tuple(Route(**r) for r in data.pop("routes")), **data)
