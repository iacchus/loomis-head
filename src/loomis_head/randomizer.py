"""Random pose and proportion generators for Loomis heads.

Provides two separate rotation generation modes:
- **Natural mode** (:func:`random_natural_rotation`): samples upright human head
  poses within configurable yaw, pitch, and roll degree ranges.
- **Uniform mode** (:func:`random_uniform_rotation`): samples mathematically
  uniform 3D orientations over SO(3), including upside-down and rear views.
"""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from . import config
from .head import LoomisHead
from .math3d import Quaternion

RotationMode = Literal["natural", "uniform"]

DEFAULT_YAW_RANGE: tuple[float, float] = (-85.0, 85.0)
DEFAULT_PITCH_RANGE: tuple[float, float] = (-45.0, 45.0)
DEFAULT_ROLL_RANGE: tuple[float, float] = (-25.0, 25.0)

DEFAULT_SIDE_CUT_RANGE: tuple[float, float] = (0.50, 0.85)
DEFAULT_FACE_AGE_RANGE: tuple[float, float] = (0.10, 1.00)
DEFAULT_CHIN_WIDTH_RANGE: tuple[float, float] = (0.40, 1.35)
DEFAULT_SCALE_RANGE: tuple[float, float] = (0.75, 1.15)


def _resolve_rng(seed: int | None = None, rng: random.Random | None = None) -> random.Random:
    if rng is not None and seed is not None:
        raise ValueError("Provide either 'seed' or 'rng', not both.")
    return rng if rng is not None else random.Random(seed)


def _sample_range(rng: random.Random, bounds: tuple[float, float], name: str) -> float:
    low, high = float(bounds[0]), float(bounds[1])
    if low > high:
        raise ValueError(f"{name} minimum ({low}) cannot exceed maximum ({high}).")
    return rng.uniform(low, high)


def random_natural_rotation(
    *,
    yaw_range: tuple[float, float] = DEFAULT_YAW_RANGE,
    pitch_range: tuple[float, float] = DEFAULT_PITCH_RANGE,
    roll_range: tuple[float, float] = DEFAULT_ROLL_RANGE,
    seed: int | None = None,
    rng: random.Random | None = None,
) -> Quaternion:
    """Sample a natural upright head orientation within Euler degree ranges."""
    generator = _resolve_rng(seed=seed, rng=rng)
    yaw = _sample_range(generator, yaw_range, "yaw_range")
    pitch = _sample_range(generator, pitch_range, "pitch_range")
    roll = _sample_range(generator, roll_range, "roll_range")
    return Quaternion.from_euler(yaw=yaw, pitch=pitch, roll=roll, degrees=True)


def random_uniform_rotation(
    *,
    seed: int | None = None,
    rng: random.Random | None = None,
) -> Quaternion:
    """Sample a uniformly distributed 3D orientation on SO(3) (Shoemake's method)."""
    generator = _resolve_rng(seed=seed, rng=rng)
    u1 = generator.random()
    u2 = 2.0 * math.pi * generator.random()
    u3 = 2.0 * math.pi * generator.random()
    s1 = math.sqrt(1.0 - u1)
    s2 = math.sqrt(u1)
    return Quaternion(
        w=s2 * math.cos(u3),
        x=s1 * math.sin(u2),
        y=s1 * math.cos(u2),
        z=s2 * math.sin(u3),
    ).normalized()


def random_rotation(
    mode: RotationMode = "natural",
    *,
    yaw_range: tuple[float, float] = DEFAULT_YAW_RANGE,
    pitch_range: tuple[float, float] = DEFAULT_PITCH_RANGE,
    roll_range: tuple[float, float] = DEFAULT_ROLL_RANGE,
    seed: int | None = None,
    rng: random.Random | None = None,
) -> Quaternion:
    """Sample a random rotation using either ``'natural'`` or ``'uniform'`` mode."""
    if mode == "natural":
        return random_natural_rotation(
            yaw_range=yaw_range,
            pitch_range=pitch_range,
            roll_range=roll_range,
            seed=seed,
            rng=rng,
        )
    if mode == "uniform":
        return random_uniform_rotation(seed=seed, rng=rng)
    raise ValueError(f"Unsupported rotation mode {mode!r}; expected 'natural' or 'uniform'.")


@dataclass(frozen=True, slots=True)
class RandomConfig:
    """Configuration controlling which Loomis head attributes are randomized."""

    mode: RotationMode = "natural"
    seed: int | None = None
    rotation: bool = True
    side_cut: bool = True
    face_age: bool = True
    chin_width: bool = True
    scale: bool = False
    position: bool = False
    yaw_range: tuple[float, float] = DEFAULT_YAW_RANGE
    pitch_range: tuple[float, float] = DEFAULT_PITCH_RANGE
    roll_range: tuple[float, float] = DEFAULT_ROLL_RANGE
    side_cut_range: tuple[float, float] = DEFAULT_SIDE_CUT_RANGE
    face_age_range: tuple[float, float] = DEFAULT_FACE_AGE_RANGE
    chin_width_range: tuple[float, float] = DEFAULT_CHIN_WIDTH_RANGE
    scale_range: tuple[float, float] = DEFAULT_SCALE_RANGE
    position_x_range: tuple[float, float] | None = None
    position_y_range: tuple[float, float] | None = None


def create_random_head(
    *,
    mode: RotationMode = "natural",
    seed: int | None = None,
    rng: random.Random | None = None,
    random_config: RandomConfig | None = None,
    randomize_rotation: bool | None = None,
    randomize_side_cut: bool | None = None,
    randomize_face_age: bool | None = None,
    randomize_chin_width: bool | None = None,
    randomize_scale: bool | None = None,
    randomize_position: bool | None = None,
    yaw_range: tuple[float, float] | None = None,
    pitch_range: tuple[float, float] | None = None,
    roll_range: tuple[float, float] | None = None,
    side_cut_range: tuple[float, float] | None = None,
    face_age_range: tuple[float, float] | None = None,
    chin_width_range: tuple[float, float] | None = None,
    scale_range: tuple[float, float] | None = None,
    position_x_range: tuple[float, float] | None = None,
    position_y_range: tuple[float, float] | None = None,
    yaw: float | None = None,
    pitch: float | None = None,
    roll: float | None = None,
    degrees: bool = True,
    quaternion: Quaternion | Sequence[float] | None = None,
    radius: float = config.RADIUS.default,
    scale: float | None = None,
    position: tuple[float, float] | None = None,
    side_cut: float | None = None,
    face_age: float | None = None,
    chin_width: float | None = None,
    show_face: bool = True,
    show_arrow: bool = True,
    show_silhouette: bool = True,
    show_side_rims: bool = True,
    show_side_cross: bool = True,
) -> LoomisHead:
    """Create a :class:`LoomisHead` with configurable randomized attributes.

    By default, rotation (in ``'natural'`` mode), ``side_cut``, ``face_age``,
    and ``chin_width`` are randomized. Any attribute can be locked by either
    passing an explicit value (e.g., ``side_cut=0.66``) or setting its
    ``randomize_*`` flag to ``False``.
    """
    cfg = random_config or RandomConfig(mode=mode, seed=seed)
    effective_mode = mode if random_config is None else cfg.mode
    effective_seed = seed if seed is not None else cfg.seed
    generator = _resolve_rng(seed=effective_seed if rng is None else None, rng=rng)

    do_rot = cfg.rotation if randomize_rotation is None else randomize_rotation
    do_side_cut = cfg.side_cut if randomize_side_cut is None else randomize_side_cut
    do_face_age = cfg.face_age if randomize_face_age is None else randomize_face_age
    do_chin_width = cfg.chin_width if randomize_chin_width is None else randomize_chin_width
    do_scale = cfg.scale if randomize_scale is None else randomize_scale
    do_position = cfg.position if randomize_position is None else randomize_position

    if quaternion is not None or any(v is not None for v in (yaw, pitch, roll)):
        resolved_quat = None
    elif do_rot:
        resolved_quat = random_rotation(
            effective_mode,
            yaw_range=yaw_range or cfg.yaw_range,
            pitch_range=pitch_range or cfg.pitch_range,
            roll_range=roll_range or cfg.roll_range,
            rng=generator,
        )
    else:
        resolved_quat = Quaternion.identity()

    if side_cut is not None:
        resolved_side_cut = side_cut
    elif do_side_cut:
        resolved_side_cut = _sample_range(
            generator, side_cut_range or cfg.side_cut_range, "side_cut_range"
        )
    else:
        resolved_side_cut = config.SIDE_CUT.default

    if face_age is not None:
        resolved_face_age = face_age
    elif do_face_age:
        resolved_face_age = _sample_range(
            generator, face_age_range or cfg.face_age_range, "face_age_range"
        )
    else:
        resolved_face_age = config.FACE_AGE.default

    if chin_width is not None:
        resolved_chin_width = chin_width
    elif do_chin_width:
        resolved_chin_width = _sample_range(
            generator, chin_width_range or cfg.chin_width_range, "chin_width_range"
        )
    else:
        resolved_chin_width = config.CHIN_WIDTH.default

    if scale is not None:
        resolved_scale = scale
    elif do_scale:
        resolved_scale = _sample_range(generator, scale_range or cfg.scale_range, "scale_range")
    else:
        resolved_scale = config.SCALE.default

    if position is not None:
        resolved_position: tuple[float, float] | None = position
    elif do_position:
        x_bounds = position_x_range or cfg.position_x_range
        y_bounds = position_y_range or cfg.position_y_range
        if x_bounds is None or y_bounds is None:
            raise ValueError(
                "position_x_range and position_y_range must be provided when randomize_position=True."
            )
        resolved_position = (
            _sample_range(generator, x_bounds, "position_x_range"),
            _sample_range(generator, y_bounds, "position_y_range"),
        )
    else:
        resolved_position = None

    if resolved_quat is not None:
        return LoomisHead(
            quaternion=resolved_quat,
            radius=radius,
            scale=resolved_scale,
            position=resolved_position,
            side_cut=resolved_side_cut,
            face_age=resolved_face_age,
            chin_width=resolved_chin_width,
            show_face=show_face,
            show_arrow=show_arrow,
            show_silhouette=show_silhouette,
            show_side_rims=show_side_rims,
            show_side_cross=show_side_cross,
        )

    return LoomisHead(
        yaw=yaw,
        pitch=pitch,
        roll=roll,
        degrees=degrees,
        quaternion=quaternion,
        radius=radius,
        scale=resolved_scale,
        position=resolved_position,
        side_cut=resolved_side_cut,
        face_age=resolved_face_age,
        chin_width=resolved_chin_width,
        show_face=show_face,
        show_arrow=show_arrow,
        show_silhouette=show_silhouette,
        show_side_rims=show_side_rims,
        show_side_cross=show_side_cross,
    )
