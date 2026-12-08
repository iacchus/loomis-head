"""Wand (ImageMagick) rendering engine for Loomis head structures."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from . import config
from .geometry import HeadGeometry, Segments2

if TYPE_CHECKING:
    from wand.image import Image

    from .head import LoomisHead

LineCap = Literal["butt", "round", "square"]
LineJoin = Literal["miter", "round", "bevel"]


def _require_wand() -> tuple[Any, Any, Any]:
    """Import Wand ``Image``, ``Drawing``, and ``Color`` classes on demand."""
    try:
        from wand.color import Color
        from wand.drawing import Drawing
        from wand.image import Image
    except ImportError as exc:
        raise ImportError(
            "Wand could not load the ImageMagick MagickWand shared library. "
            "Ensure both the 'Wand' Python package and ImageMagick system libraries are installed."
        ) from exc
    return Image, Drawing, Color


def _parse_dash_array(value: Sequence[float] | str | None) -> list[float]:
    if value is None:
        return []
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return []
        parts = stripped.replace(",", " ").split()
        result = [float(p) for p in parts]
    else:
        result = [float(v) for v in value]

    if any(v < 0.0 for v in result):
        raise ValueError(f"Dash array entries must be non-negative, got {result!r}.")
    if result and all(v == 0.0 for v in result):
        return []
    return result


@dataclass(frozen=True, slots=True)
class RenderStyle:
    """Visual styling options for rendering a :class:`~loomis_head.head.LoomisHead`."""

    stroke_color: str = config.DEFAULT_STROKE_COLOR
    front_stroke_color: str | None = None
    back_stroke_color: str | None = None
    arrow_color: str | None = None
    front_stroke_width: float = config.FRONT_STROKE_WIDTH.default
    back_stroke_width: float = config.BACK_STROKE_WIDTH.default
    arrow_stroke_width: float | None = None
    front_opacity: float = 1.0
    back_opacity: float = config.BACK_OPACITY.default
    arrow_opacity: float | None = None
    dash_back: Sequence[float] | str | None = config.DEFAULT_DASH_BACK
    dash_arrow: Sequence[float] | str | None = None
    line_cap: LineCap = "round"
    line_join: LineJoin = "round"
    antialias: bool = True
    samples: int = config.SAMPLES.default

    def with_overrides(self, **kwargs: Any) -> RenderStyle:
        """Return a copy of this style with specified fields overridden."""
        if not kwargs:
            return self
        return replace(self, **kwargs)


def _resolve_style(style: RenderStyle | None, kwargs: dict[str, Any]) -> RenderStyle:
    base = style if style is not None else RenderStyle()
    if kwargs:
        return base.with_overrides(**kwargs)
    return base


def _draw_polylines(
    draw: Any,
    Color: Any,
    polylines: Segments2,
    *,
    color: str,
    width: float,
    opacity: float,
    dash_array: list[float],
) -> None:
    if not polylines or width <= 0.0 or opacity <= 0.0:
        return
    draw.push()
    try:
        draw.stroke_color = Color(color)
        draw.fill_color = Color("transparent")
        draw.stroke_width = float(width)
        draw.stroke_opacity = float(opacity)
        if dash_array:
            draw.stroke_dash_array = dash_array
        for poly in polylines:
            if len(poly) >= 2:
                draw.polyline([(pt.x, pt.y) for pt in poly])
    finally:
        draw.pop()


def draw_geometry_on(
    image: Image,
    geometry: HeadGeometry,
    *,
    style: RenderStyle | None = None,
    **style_kwargs: Any,
) -> Image:
    """Draw precomputed :class:`HeadGeometry` onto an existing Wand ``Image``."""
    _, Drawing, Color = _require_wand()
    resolved = _resolve_style(style, style_kwargs)

    front_color = resolved.front_stroke_color or resolved.stroke_color
    back_color = resolved.back_stroke_color or resolved.stroke_color
    arrow_color = resolved.arrow_color or back_color

    arrow_width = (
        resolved.arrow_stroke_width
        if resolved.arrow_stroke_width is not None
        else resolved.back_stroke_width
    )
    arrow_opacity = (
        resolved.arrow_opacity if resolved.arrow_opacity is not None else resolved.back_opacity
    )

    back_dash = _parse_dash_array(resolved.dash_back)
    arrow_dash = back_dash if resolved.dash_arrow is None else _parse_dash_array(resolved.dash_arrow)

    with Drawing() as draw:
        draw.fill_color = Color("transparent")
        draw.stroke_antialias = bool(resolved.antialias)
        draw.stroke_line_cap = resolved.line_cap
        draw.stroke_line_join = resolved.line_join

        _draw_polylines(
            draw,
            Color,
            geometry.back_polylines,
            color=back_color,
            width=resolved.back_stroke_width,
            opacity=resolved.back_opacity,
            dash_array=back_dash,
        )
        _draw_polylines(
            draw,
            Color,
            geometry.arrow_polylines,
            color=arrow_color,
            width=arrow_width,
            opacity=arrow_opacity,
            dash_array=arrow_dash,
        )
        _draw_polylines(
            draw,
            Color,
            geometry.front_polylines,
            color=front_color,
            width=resolved.front_stroke_width,
            opacity=resolved.front_opacity,
            dash_array=[],
        )
        draw.draw(image)

    return image


def draw_head(
    image: Image,
    head: LoomisHead,
    *,
    style: RenderStyle | None = None,
    **style_kwargs: Any,
) -> Image:
    """Draw ``head`` onto an existing Wand ``Image`` and return it."""
    resolved = _resolve_style(style, style_kwargs)
    geometry = head.build_geometry(image.width, image.height, samples=resolved.samples)
    return draw_geometry_on(image, geometry, style=resolved)


def render_head(
    head: LoomisHead,
    *,
    width: int = 800,
    height: int = 800,
    background: str = config.DEFAULT_BACKGROUND,
    style: RenderStyle | None = None,
    **style_kwargs: Any,
) -> Image:
    """Create a new Wand ``Image`` and render ``head`` onto it."""
    if width <= 0 or height <= 0:
        raise ValueError(f"Image dimensions must be positive integers, got ({width}, {height}).")
    ImageCls, _, Color = _require_wand()
    resolved = _resolve_style(style, style_kwargs)
    image = ImageCls(width=int(width), height=int(height), background=Color(background))
    try:
        draw_head(image, head, style=resolved)
    except Exception:
        image.close()
        raise
    return image


def to_blob(
    head: LoomisHead,
    *,
    image_format: str = "png",
    width: int = 800,
    height: int = 800,
    background: str = config.DEFAULT_BACKGROUND,
    style: RenderStyle | None = None,
    **style_kwargs: Any,
) -> bytes:
    """Render ``head`` and return encoded image bytes in ``image_format``."""
    with render_head(
        head,
        width=width,
        height=height,
        background=background,
        style=style,
        **style_kwargs,
    ) as image:
        return bytes(image.make_blob(format=image_format))


def to_png_blob(
    head: LoomisHead,
    *,
    width: int = 800,
    height: int = 800,
    background: str = config.DEFAULT_BACKGROUND,
    style: RenderStyle | None = None,
    **style_kwargs: Any,
) -> bytes:
    """Render ``head`` and return PNG-encoded bytes."""
    return to_blob(
        head,
        image_format="png",
        width=width,
        height=height,
        background=background,
        style=style,
        **style_kwargs,
    )


def save_head(
    head: LoomisHead,
    path: str | Path,
    *,
    image_format: str | None = None,
    width: int = 800,
    height: int = 800,
    background: str = config.DEFAULT_BACKGROUND,
    style: RenderStyle | None = None,
    **style_kwargs: Any,
) -> Path:
    """Render ``head`` and save the resulting image to ``path``."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with render_head(
        head,
        width=width,
        height=height,
        background=background,
        style=style,
        **style_kwargs,
    ) as image:
        if image_format:
            with image.convert(image_format) as converted:
                converted.save(filename=str(out_path))
        else:
            image.save(filename=str(out_path))
    return out_path
