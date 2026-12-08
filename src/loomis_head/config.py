"""Numeric limits and default values for Loomis head parameters."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Limit:
    """Inclusive numeric bounds and default value for a parameter."""

    minimum: float
    maximum: float
    default: float

    def clamp(self, value: float) -> float:
        """Clamp ``value`` into ``[minimum, maximum]``."""
        return max(self.minimum, min(self.maximum, float(value)))


RADIUS = Limit(0.05, 10.0, 1.0)
SCALE = Limit(0.05, 5.0, 1.0)
SIDE_CUT = Limit(0.05, 1.0, 0.66)
SIDE_CUT_GEOMETRY_MAX = 0.95
FACE_AGE = Limit(0.0, 1.0, 0.75)
CHIN_WIDTH = Limit(0.0, 1.5, 1.0)
FRONT_STROKE_WIDTH = Limit(0.5, 24.0, 4.0)
BACK_STROKE_WIDTH = Limit(0.0, 24.0, 2.5)
BACK_OPACITY = Limit(0.0, 1.0, 0.6)
SAMPLES = Limit(16, 1024, 256)

DEFAULT_STROKE_COLOR = "#6A54E7"
DEFAULT_BACKGROUND = "transparent"
DEFAULT_DASH_BACK: tuple[float, float] = (5.0, 6.0)
