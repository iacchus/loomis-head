"""Core 3D Loomis head construction model and geometry projection."""

from __future__ import annotations

import math
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from . import config
from .geometry import (
    HeadGeometry,
    Poly2,
    Poly3,
    Segments2,
    circle_on_plane,
    clip_to_side_band,
    cubic_bezier,
    polyline_to_svg_path,
    split_by_plane_facing,
    split_front_back,
)
from .math3d import EPS, Quaternion, Vec2, Vec3, coerce_quaternion

if TYPE_CHECKING:
    from wand.image import Image

    from .renderer import RenderStyle


def _validate_finite(value: float, name: str) -> float:
    num = float(value)
    if not math.isfinite(num):
        raise ValueError(f"{name} must be a finite number, got {value!r}.")
    return num


class LoomisHead:
    """3D Andrew Loomis head construction guide model.

    Represents the proportions, visibility toggles, canvas placement, and 3D
    orientation of a Loomis head, and projects its guide lines into 2D front,
    back, and directional-arrow polylines.
    """

    def __init__(
        self,
        *,
        yaw: float | None = None,
        pitch: float | None = None,
        roll: float | None = None,
        degrees: bool = True,
        quaternion: Quaternion | Sequence[float] | None = None,
        radius: float = config.RADIUS.default,
        scale: float = config.SCALE.default,
        position: tuple[float, float] | None = None,
        side_cut: float = config.SIDE_CUT.default,
        face_age: float = config.FACE_AGE.default,
        chin_width: float = config.CHIN_WIDTH.default,
        show_face: bool = True,
        show_arrow: bool = True,
        show_silhouette: bool = True,
        show_side_rims: bool = True,
        show_side_cross: bool = True,
    ) -> None:
        if quaternion is not None and any(v is not None for v in (yaw, pitch, roll)):
            raise ValueError("Specify either 'quaternion' or Euler angles ('yaw', 'pitch', 'roll'), not both.")

        self.radius = radius
        self.scale = scale
        self.position = position
        self.side_cut = side_cut
        self.face_age = face_age
        self.chin_width = chin_width
        self.show_face = bool(show_face)
        self.show_arrow = bool(show_arrow)
        self.show_silhouette = bool(show_silhouette)
        self.show_side_rims = bool(show_side_rims)
        self.show_side_cross = bool(show_side_cross)

        if quaternion is not None:
            self.quaternion = coerce_quaternion(quaternion)
        elif any(v is not None for v in (yaw, pitch, roll)):
            self.quaternion = Quaternion.from_euler(
                yaw=0.0 if yaw is None else yaw,
                pitch=0.0 if pitch is None else pitch,
                roll=0.0 if roll is None else roll,
                degrees=degrees,
            )
        else:
            self.quaternion = Quaternion.identity()

    @classmethod
    def from_euler(
        cls,
        yaw: float = 0.0,
        pitch: float = 0.0,
        roll: float = 0.0,
        *,
        degrees: bool = True,
        **kwargs: Any,
    ) -> LoomisHead:
        """Create a ``LoomisHead`` oriented by yaw, pitch, and roll angles."""
        return cls(yaw=yaw, pitch=pitch, roll=roll, degrees=degrees, **kwargs)

    @classmethod
    def from_quaternion(
        cls,
        quaternion: Quaternion | Sequence[float],
        **kwargs: Any,
    ) -> LoomisHead:
        """Create a ``LoomisHead`` oriented by a ``(w, x, y, z)`` quaternion."""
        return cls(quaternion=quaternion, **kwargs)

    @classmethod
    def random_natural(
        cls,
        *,
        seed: int | None = None,
        **kwargs: Any,
    ) -> LoomisHead:
        """Create a ``LoomisHead`` using the natural-pose randomizer."""
        from .randomizer import create_random_head

        return create_random_head(mode="natural", seed=seed, **kwargs)

    @classmethod
    def random_uniform(
        cls,
        *,
        seed: int | None = None,
        **kwargs: Any,
    ) -> LoomisHead:
        """Create a ``LoomisHead`` using the uniform 3D-orientation randomizer."""
        from .randomizer import create_random_head

        return create_random_head(mode="uniform", seed=seed, **kwargs)

    @classmethod
    def random(
        cls,
        *,
        mode: Literal["natural", "uniform"] = "natural",
        seed: int | None = None,
        **kwargs: Any,
    ) -> LoomisHead:
        """Create a randomized ``LoomisHead`` in either ``'natural'`` or ``'uniform'`` mode."""
        from .randomizer import create_random_head

        return create_random_head(mode=mode, seed=seed, **kwargs)

    @property
    def radius(self) -> float:
        """Sphere base radius in local 3D units."""
        return self._radius

    @radius.setter
    def radius(self, value: float) -> None:
        self._radius = config.RADIUS.clamp(_validate_finite(value, "radius"))

    @property
    def scale(self) -> float:
        """Canvas scale multiplier relative to ``0.3 * min(width, height)``."""
        return self._scale

    @scale.setter
    def scale(self, value: float) -> None:
        self._scale = config.SCALE.clamp(_validate_finite(value, "scale"))

    @property
    def position(self) -> tuple[float, float] | None:
        """Optional ``(x, y)`` canvas center in pixels; ``None`` centers on the canvas."""
        return self._position

    @position.setter
    def position(self, value: tuple[float, float] | Sequence[float] | None) -> None:
        if value is None:
            self._position = None
            return
        if len(value) != 2:
            raise ValueError("position must be a 2-element (x, y) sequence or None.")
        px = _validate_finite(value[0], "position[0]")
        py = _validate_finite(value[1], "position[1]")
        self._position = (px, py)

    @property
    def side_cut(self) -> float:
        """Normalized side-plane cut distance from sphere center (``0.05`` to ``1.0``)."""
        return self._side_cut

    @side_cut.setter
    def side_cut(self, value: float) -> None:
        self._side_cut = config.SIDE_CUT.clamp(_validate_finite(value, "side_cut"))

    @property
    def face_age(self) -> float:
        """Normalized facial proportion factor (``0.0`` child-like to ``1.0`` elongated)."""
        return self._face_age

    @face_age.setter
    def face_age(self, value: float) -> None:
        self._face_age = config.FACE_AGE.clamp(_validate_finite(value, "face_age"))

    @property
    def chin_width(self) -> float:
        """Chin width multiplier (``0.0`` pointed to ``1.5`` wide)."""
        return self._chin_width

    @chin_width.setter
    def chin_width(self, value: float) -> None:
        self._chin_width = config.CHIN_WIDTH.clamp(_validate_finite(value, "chin_width"))

    @property
    def quaternion(self) -> Quaternion:
        """Current 3D head orientation as a unit quaternion."""
        return self._quaternion

    @quaternion.setter
    def quaternion(self, value: Quaternion | Sequence[float]) -> None:
        self._quaternion = coerce_quaternion(value)

    def set_quaternion(self, quaternion: Quaternion | Sequence[float]) -> LoomisHead:
        """Update the head orientation from a quaternion and return ``self``."""
        self.quaternion = quaternion
        return self

    def set_euler(
        self,
        yaw: float = 0.0,
        pitch: float = 0.0,
        roll: float = 0.0,
        *,
        degrees: bool = True,
    ) -> LoomisHead:
        """Update the head orientation from Euler angles and return ``self``."""
        self.quaternion = Quaternion.from_euler(yaw=yaw, pitch=pitch, roll=roll, degrees=degrees)
        return self

    def euler(self, *, degrees: bool = True) -> tuple[float, float, float]:
        """Return the current orientation as ``(yaw, pitch, roll)``."""
        return self.quaternion.to_euler(degrees=degrees)

    def to_dict(self) -> dict[str, Any]:
        """Serialize model parameters and orientation into a JSON-friendly dictionary."""
        yaw, pitch, roll = self.euler(degrees=True)
        return {
            "radius": self.radius,
            "scale": self.scale,
            "position": list(self.position) if self.position is not None else None,
            "side_cut": self.side_cut,
            "face_age": self.face_age,
            "chin_width": self.chin_width,
            "guides": {
                "face": self.show_face,
                "arrow": self.show_arrow,
                "silhouette": self.show_silhouette,
                "side_rims": self.show_side_rims,
                "side_cross": self.show_side_cross,
            },
            "quaternion": self.quaternion.as_list(),
            "euler_deg": {
                "yaw": round(yaw, 6),
                "pitch": round(pitch, 6),
                "roll": round(roll, 6),
            },
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LoomisHead:
        """Construct a ``LoomisHead`` from a dictionary produced by :meth:`to_dict`."""
        guides = data.get("guides", {}) if isinstance(data.get("guides"), dict) else {}
        pos_raw = data.get("position")
        position = (float(pos_raw[0]), float(pos_raw[1])) if pos_raw is not None else None

        kwargs: dict[str, Any] = {
            "radius": data.get("radius", config.RADIUS.default),
            "scale": data.get("scale", config.SCALE.default),
            "position": position,
            "side_cut": data.get("side_cut", config.SIDE_CUT.default),
            "face_age": data.get("face_age", config.FACE_AGE.default),
            "chin_width": data.get("chin_width", config.CHIN_WIDTH.default),
            "show_face": guides.get("face", data.get("show_face", True)),
            "show_arrow": guides.get("arrow", data.get("show_arrow", True)),
            "show_silhouette": guides.get("silhouette", data.get("show_silhouette", True)),
            "show_side_rims": guides.get("side_rims", data.get("show_side_rims", True)),
            "show_side_cross": guides.get("side_cross", data.get("show_side_cross", True)),
        }
        if "quaternion" in data and data["quaternion"] is not None:
            kwargs["quaternion"] = data["quaternion"]
        elif isinstance(data.get("euler_deg"), dict):
            e = data["euler_deg"]
            kwargs["yaw"] = e.get("yaw", 0.0)
            kwargs["pitch"] = e.get("pitch", 0.0)
            kwargs["roll"] = e.get("roll", 0.0)
            kwargs["degrees"] = True
        return cls(**kwargs)

    def _to_camera(self, pts: Sequence[Vec3]) -> Poly3:
        q = self.quaternion
        return [q.rotate(p) for p in pts]

    def _to_screen(
        self,
        pts_cam: Sequence[Vec3],
        width: float,
        height: float,
        *,
        pixels_per_unit: float | None = None,
        center: tuple[float, float] | None = None,
    ) -> Poly2:
        if center is not None:
            px, py = float(center[0]), float(center[1])
        elif self.position is not None:
            px, py = self.position
        else:
            px, py = width * 0.5, height * 0.5
        scale_px = (
            float(pixels_per_unit)
            if pixels_per_unit is not None
            else min(width, height) * 0.3 * self.scale
        )
        return [Vec2(p.x * scale_px + px, py - p.y * scale_px) for p in pts_cam]

    def _emit_segments(
        self,
        segments: Sequence[Poly3],
        width: float,
        height: float,
        front_polylines: Segments2,
        back_polylines: Segments2,
        plane_normal_cam: Vec3 | None = None,
        *,
        pixels_per_unit: float | None = None,
        center: tuple[float, float] | None = None,
    ) -> None:
        for segment in segments:
            segment_cam = self._to_camera(segment)
            if plane_normal_cam is None:
                fsegs, bsegs = split_front_back(segment_cam)
            else:
                fsegs, bsegs = split_by_plane_facing(segment_cam, plane_normal_cam)
            for seg in bsegs:
                poly = self._to_screen(
                    seg, width, height, pixels_per_unit=pixels_per_unit, center=center
                )
                if len(poly) >= 2:
                    back_polylines.append(poly)
            for seg in fsegs:
                poly = self._to_screen(
                    seg, width, height, pixels_per_unit=pixels_per_unit, center=center
                )
                if len(poly) >= 2:
                    front_polylines.append(poly)

    def _jaw_points(self, side: float, d_geom: float, rim_r: float) -> tuple[Vec3, Vec3, Vec3]:
        r = self.radius
        age = self.face_age
        jaw_length = 0.8 * (1.22 * r - rim_r) * (0.65 + 0.35 * age)
        jaw_angle = math.radians(10.0)
        front_extension_length = r
        front_down_angle = math.radians(12.0 + 8.0 * age)
        front_inward_angle = math.radians(15.0)

        p0 = Vec3(side * d_geom, -rim_r, 0.0)
        p1 = Vec3(
            side * d_geom - side * jaw_length * math.tan(jaw_angle),
            -rim_r - jaw_length,
            0.0,
        )
        raw_x = p1.x - side * front_extension_length * math.tan(front_inward_angle)
        if raw_x * side < 0.0:
            raw_x = 0.0
        p2 = Vec3(
            raw_x * self.chin_width,
            p1.y - front_extension_length * math.tan(front_down_angle),
            p1.z + front_extension_length,
        )
        return p0, p1, p2

    def build_geometry(
        self,
        width: float = 800.0,
        height: float = 800.0,
        *,
        samples: int = config.SAMPLES.default,
        pixels_per_unit: float | None = None,
        center: tuple[float, float] | None = None,
    ) -> HeadGeometry:
        """Compute projected 2D polylines for all enabled Loomis head guides."""
        w = float(width)
        h = float(height)
        if w <= 0.0 or h <= 0.0:
            raise ValueError(f"Canvas dimensions must be positive, got ({width}, {height}).")
        if pixels_per_unit is not None and pixels_per_unit <= 0.0:
            raise ValueError(f"pixels_per_unit must be positive, got {pixels_per_unit!r}.")
        n_samples = int(config.SAMPLES.clamp(samples))

        r = self.radius
        cut_off = self.side_cut >= config.SIDE_CUT.maximum - 1e-9
        d = self.side_cut * r
        d_geom = min(self.side_cut, config.SIDE_CUT_GEOMETRY_MAX) * r
        rim_r = math.sqrt(max(r * r - d_geom * d_geom, EPS))

        nx = Vec3(1.0, 0.0, 0.0)
        ny = Vec3(0.0, 1.0, 0.0)
        n_view = Vec3(0.0, 0.0, 1.0)
        n_sil_head = self.quaternion.conjugated().rotate(n_view)

        n_plus_cam = self.quaternion.rotate(nx)
        n_minus_cam = self.quaternion.rotate(-nx)

        curves: list[Poly3] = []
        if self.show_silhouette:
            curves.append(circle_on_plane(n_sil_head, Vec3(0.0, 0.0, 0.0), r, n_samples))
        curves.append(circle_on_plane(nx, Vec3(0.0, 0.0, 0.0), r, n_samples))
        curves.append(circle_on_plane(ny, Vec3(0.0, 0.0, 0.0), r, n_samples))

        rims_plus: list[Poly3] = []
        rims_minus: list[Poly3] = []
        if self.show_side_rims and not cut_off:
            rims_plus.append(circle_on_plane(nx, Vec3(d, 0.0, 0.0), rim_r, n_samples))
            rims_minus.append(circle_on_plane(nx, Vec3(-d, 0.0, 0.0), rim_r, n_samples))

        crosses_plus: list[Poly3] = []
        crosses_minus: list[Poly3] = []
        if self.show_side_cross and not cut_off:
            crosses_plus.extend(
                [
                    [Vec3(d, -rim_r, 0.0), Vec3(d, rim_r, 0.0)],
                    [Vec3(d, 0.0, -rim_r), Vec3(d, 0.0, rim_r)],
                ]
            )
            crosses_minus.extend(
                [
                    [Vec3(-d, -rim_r, 0.0), Vec3(-d, rim_r, 0.0)],
                    [Vec3(-d, 0.0, -rim_r), Vec3(-d, 0.0, rim_r)],
                ]
            )

        jaw_curves: list[Poly3] = []
        jaw_front_endpoints: dict[float, Vec3] = {}
        for side in (-1.0, 1.0):
            p0, p1, p2 = self._jaw_points(side, d_geom, rim_r)
            c1 = p0 + (p1 - p0) * 0.9
            c2 = p2 - (p2 - p1) * 0.9
            jaw_curves.append(cubic_bezier(p0, c1, c2, p2))
            jaw_front_endpoints[side] = p2

        jaw_front_connector = [jaw_front_endpoints[-1.0], jaw_front_endpoints[1.0]]
        chin_midpoint = (jaw_front_endpoints[-1.0] + jaw_front_endpoints[1.0]) * 0.5
        front_center_guide = [Vec3(0.0, 0.0, r), chin_midpoint]

        cheekbone_curves: list[Poly3] = []
        for side in (-1.0, 1.0):
            cheek_rim_touch = Vec3(side * d_geom, 0.0, rim_r)
            cheek_end = jaw_front_endpoints[side]
            delta = cheek_end - cheek_rim_touch
            cheek_c1 = Vec3(
                cheek_rim_touch.x + 0.22 * delta.x,
                cheek_rim_touch.y + 0.30 * delta.y,
                cheek_rim_touch.z + 0.22 * delta.z,
            )
            cheek_c2 = Vec3(
                cheek_rim_touch.x + 0.78 * delta.x,
                cheek_rim_touch.y + 0.78 * delta.y,
                cheek_rim_touch.z + 0.78 * delta.z,
            )
            cheekbone_curves.append(cubic_bezier(cheek_rim_touch, cheek_c1, cheek_c2, cheek_end))

        front_polylines: Segments2 = []
        back_polylines: Segments2 = []

        for curve in curves:
            segments = [curve] if cut_off else clip_to_side_band(curve, d)
            self._emit_segments(
                segments,
                w,
                h,
                front_polylines,
                back_polylines,
                pixels_per_unit=pixels_per_unit,
                center=center,
            )

        if self.show_face:
            for jaw_curve in jaw_curves:
                self._emit_segments(
                    [jaw_curve],
                    w,
                    h,
                    front_polylines,
                    back_polylines,
                    pixels_per_unit=pixels_per_unit,
                    center=center,
                )
            self._emit_segments(
                [jaw_front_connector],
                w,
                h,
                front_polylines,
                back_polylines,
                pixels_per_unit=pixels_per_unit,
                center=center,
            )
            self._emit_segments(
                [front_center_guide],
                w,
                h,
                front_polylines,
                back_polylines,
                pixels_per_unit=pixels_per_unit,
                center=center,
            )
            for cheekbone_curve in cheekbone_curves:
                self._emit_segments(
                    [cheekbone_curve],
                    w,
                    h,
                    front_polylines,
                    back_polylines,
                    pixels_per_unit=pixels_per_unit,
                    center=center,
                )

        for rim in rims_plus:
            self._emit_segments(
                [rim],
                w,
                h,
                front_polylines,
                back_polylines,
                n_plus_cam,
                pixels_per_unit=pixels_per_unit,
                center=center,
            )
        for rim in rims_minus:
            self._emit_segments(
                [rim],
                w,
                h,
                front_polylines,
                back_polylines,
                n_minus_cam,
                pixels_per_unit=pixels_per_unit,
                center=center,
            )
        for seg in crosses_plus:
            self._emit_segments(
                [seg],
                w,
                h,
                front_polylines,
                back_polylines,
                n_plus_cam,
                pixels_per_unit=pixels_per_unit,
                center=center,
            )
        for seg in crosses_minus:
            self._emit_segments(
                [seg],
                w,
                h,
                front_polylines,
                back_polylines,
                n_minus_cam,
                pixels_per_unit=pixels_per_unit,
                center=center,
            )

        arrow_polylines: Segments2 = []
        if self.show_arrow:
            base2 = self._to_screen(
                self._to_camera([Vec3(0.0, 0.0, 0.0)]),
                w,
                h,
                pixels_per_unit=pixels_per_unit,
                center=center,
            )[0]
            tip2 = self._to_screen(
                self._to_camera([Vec3(0.0, 0.0, 1.15 * r)]),
                w,
                h,
                pixels_per_unit=pixels_per_unit,
                center=center,
            )[0]
            dv = tip2 - base2
            length = dv.magnitude()
            if length > 1.0:
                u = dv / length
                normal = Vec2(-u.y, u.x)
                head_len = 0.04 * (pixels_per_unit / 0.3 if pixels_per_unit is not None else min(w, h))
                head_wid = 0.55 * head_len
                p_left = tip2 - u * head_len + normal * head_wid
                p_right = tip2 - u * head_len - normal * head_wid
                arrow_polylines.extend(
                    [
                        [base2, tip2],
                        [tip2, p_left],
                        [tip2, p_right],
                    ]
                )

        return HeadGeometry(
            front_polylines=front_polylines,
            back_polylines=back_polylines,
            arrow_polylines=arrow_polylines,
            width=w,
            height=h,
        )

    def to_svg(
        self,
        width: int = 800,
        height: int = 800,
        *,
        stroke_color: str = config.DEFAULT_STROKE_COLOR,
        front_stroke_width: float = config.FRONT_STROKE_WIDTH.default,
        back_stroke_width: float = config.BACK_STROKE_WIDTH.default,
        back_opacity: float = config.BACK_OPACITY.default,
        dash_back: Sequence[float] | str | None = config.DEFAULT_DASH_BACK,
        background: str | None = None,
        samples: int = config.SAMPLES.default,
    ) -> str:
        """Render the head geometry as an SVG XML string."""
        geom = self.build_geometry(width, height, samples=samples)
        back_all = list(geom.back_polylines) + list(geom.arrow_polylines)
        back_d = "".join(polyline_to_svg_path(poly) for poly in back_all)
        front_d = "".join(polyline_to_svg_path(poly) for poly in geom.front_polylines)

        if isinstance(dash_back, str):
            dash_str = dash_back.strip()
        elif dash_back:
            dash_str = ",".join(f"{float(v):g}" for v in dash_back)
        else:
            dash_str = ""
        dash_attr = f' stroke-dasharray="{dash_str}"' if dash_str else ""

        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(width)}" height="{int(height)}" '
            f'viewBox="0 0 {int(width)} {int(height)}">',
        ]
        if background and background.lower() != "transparent":
            parts.append(f'<rect width="100%" height="100%" fill="{background}"/>')
        parts.append(f'<g title="loomis-head" fill="none" stroke="{stroke_color}">')
        if back_d and back_stroke_width > 0:
            parts.append(
                f'<path d="{back_d}" stroke-width="{back_stroke_width:g}" '
                f'stroke-linecap="round" stroke-linejoin="round"{dash_attr} opacity="{back_opacity:g}"/>'
            )
        if front_d and front_stroke_width > 0:
            parts.append(
                f'<path d="{front_d}" stroke-width="{front_stroke_width:g}" '
                f'stroke-linecap="round" stroke-linejoin="round"/>'
            )
        parts.append("</g></svg>")
        return "".join(parts)

    def draw_on(
        self,
        image: Image,
        *,
        style: RenderStyle | None = None,
        **style_kwargs: Any,
    ) -> Image:
        """Draw this head onto an existing Wand ``Image`` and return it."""
        from .renderer import draw_head

        return draw_head(image, self, style=style, **style_kwargs)

    def render(
        self,
        *,
        width: int = 800,
        height: int = 800,
        background: str = config.DEFAULT_BACKGROUND,
        style: RenderStyle | None = None,
        **style_kwargs: Any,
    ) -> Image:
        """Render this head onto a new Wand ``Image`` and return it."""
        from .renderer import render_head

        return render_head(self, width=width, height=height, background=background, style=style, **style_kwargs)

    def to_blob(
        self,
        *,
        image_format: str = "png",
        width: int = 800,
        height: int = 800,
        background: str = config.DEFAULT_BACKGROUND,
        style: RenderStyle | None = None,
        **style_kwargs: Any,
    ) -> bytes:
        """Render this head and return encoded image bytes in ``image_format``."""
        from .renderer import to_blob

        return to_blob(
            self,
            image_format=image_format,
            width=width,
            height=height,
            background=background,
            style=style,
            **style_kwargs,
        )

    def to_png_blob(
        self,
        *,
        width: int = 800,
        height: int = 800,
        background: str = config.DEFAULT_BACKGROUND,
        style: RenderStyle | None = None,
        **style_kwargs: Any,
    ) -> bytes:
        """Render this head and return PNG bytes."""
        return self.to_blob(
            image_format="png",
            width=width,
            height=height,
            background=background,
            style=style,
            **style_kwargs,
        )

    def save(
        self,
        path: str | Path,
        *,
        image_format: str | None = None,
        width: int = 800,
        height: int = 800,
        background: str = config.DEFAULT_BACKGROUND,
        style: RenderStyle | None = None,
        **style_kwargs: Any,
    ) -> Path:
        """Render this head and save it to ``path``."""
        from .renderer import save_head

        return save_head(
            self,
            path,
            image_format=image_format,
            width=width,
            height=height,
            background=background,
            style=style,
            **style_kwargs,
        )
