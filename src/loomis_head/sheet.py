"""Study sheet generator for arranging multiple Loomis heads in grids or staggered layouts."""

from __future__ import annotations

import math
import random as py_random
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from . import config
from .geometry import HeadGeometry, polyline_to_svg_path
from .head import LoomisHead
from .randomizer import RandomConfig, RotationMode, create_random_head
from .renderer import RenderStyle, _require_wand, _resolve_style, draw_geometry_on

if TYPE_CHECKING:
    from wand.image import Image

FitMode = Literal["fit", "uniform"]

_REF_PPU = 100.0


def _as_pair(value: float | Sequence[float], name: str) -> tuple[float, float]:
    if isinstance(value, (int, float)):
        v = float(value)
        if not math.isfinite(v) or v < 0.0:
            raise ValueError(f"{name} must be finite and non-negative, got {value!r}.")
        return (v, v)
    if len(value) != 2:
        raise ValueError(f"{name} must be a scalar or 2-element (x, y) sequence, got {value!r}.")
    vx, vy = float(value[0]), float(value[1])
    if not (math.isfinite(vx) and math.isfinite(vy)) or vx < 0.0 or vy < 0.0:
        raise ValueError(f"{name} entries must be finite and non-negative, got {value!r}.")
    return (vx, vy)


def _measure_unit_bounds(head: LoomisHead, samples: int = 64) -> tuple[float, float, float, float]:
    """Measure normalized 2D bounding-box ``(span_x, span_y, mid_x, mid_y)`` at 1 px/unit."""
    geom = head.build_geometry(
        1000.0,
        1000.0,
        samples=samples,
        pixels_per_unit=_REF_PPU,
        center=(0.0, 0.0),
    )
    xs: list[float] = []
    ys: list[float] = []
    for group in (geom.front_polylines, geom.back_polylines, geom.arrow_polylines):
        for poly in group:
            for pt in poly:
                xs.append(pt.x)
                ys.append(pt.y)
    if not xs or not ys:
        r = head.radius
        return (2.0 * r, 2.0 * r, 0.0, 0.0)
    min_x = min(xs) / _REF_PPU
    max_x = max(xs) / _REF_PPU
    min_y = min(ys) / _REF_PPU
    max_y = max(ys) / _REF_PPU
    span_x = max(max_x - min_x, 1e-4)
    span_y = max(max_y - min_y, 1e-4)
    mid_x = 0.5 * (min_x + max_x)
    mid_y = 0.5 * (min_y + max_y)
    return (span_x, span_y, mid_x, mid_y)


@dataclass(frozen=True, slots=True)
class SheetSlot:
    """Computed placement and scale for a single head on a study sheet."""

    index: int
    row: int
    column: int
    center_x: float
    center_y: float
    draw_center_x: float
    draw_center_y: float
    cell_width: float
    cell_height: float
    pixels_per_unit: float
    head: LoomisHead

    def build_geometry(self, *, samples: int = config.SAMPLES.default) -> HeadGeometry:
        """Compute projected 2D geometry for this slot's head."""
        return self.head.build_geometry(
            self.cell_width,
            self.cell_height,
            samples=samples,
            pixels_per_unit=self.pixels_per_unit,
            center=(self.draw_center_x, self.draw_center_y),
        )


@dataclass(frozen=True, slots=True)
class StudySheetLayout:
    """Computed grid geometry and slots for a :class:`StudySheet`."""

    width: int
    height: int
    columns: int
    rows: int
    staggered: bool
    stagger_offset: float
    fit_mode: FitMode
    spacing_x: float
    spacing_y: float
    margin_x: float
    margin_y: float
    cell_width: float
    cell_height: float
    slots: tuple[SheetSlot, ...]


def _resolve_grid_dimensions(
    *,
    num_heads: int | None,
    columns: int | None,
    rows: int | None,
    heads_per_column: int | None,
) -> tuple[int, int]:
    if rows is not None and heads_per_column is not None and rows != heads_per_column:
        raise ValueError(
            f"Conflicting 'rows' ({rows}) and 'heads_per_column' ({heads_per_column}) values."
        )
    resolved_rows = heads_per_column if heads_per_column is not None else rows

    if columns is not None and columns < 1:
        raise ValueError(f"columns must be at least 1, got {columns}.")
    if resolved_rows is not None and resolved_rows < 1:
        raise ValueError(f"rows / heads_per_column must be at least 1, got {resolved_rows}.")

    if num_heads is not None:
        if num_heads < 1:
            raise ValueError("heads sequence cannot be empty.")
        if columns is None and resolved_rows is None:
            columns = min(4, num_heads)
            resolved_rows = math.ceil(num_heads / columns)
        elif columns is None and resolved_rows is not None:
            columns = math.ceil(num_heads / resolved_rows)
        elif columns is not None and resolved_rows is None:
            resolved_rows = math.ceil(num_heads / columns)
    else:
        if columns is None:
            columns = 4
        if resolved_rows is None:
            resolved_rows = 3

    return int(columns), int(resolved_rows)


def compute_sheet_layout(
    heads: Sequence[LoomisHead],
    *,
    width: int = 1600,
    height: int = 1200,
    columns: int | None = None,
    rows: int | None = None,
    heads_per_column: int | None = None,
    staggered: bool = False,
    stagger_offset: float = 0.5,
    fit_mode: FitMode = "uniform",
    spacing: float | Sequence[float] = 20.0,
    spacing_ratio: float | Sequence[float] | None = None,
    margin: float | Sequence[float] = 24.0,
    head_scale: float = 1.0,
) -> StudySheetLayout:
    """Compute non-overlapping cell coordinates and tight scales for a study sheet."""
    w = int(width)
    h = int(height)
    if w <= 0 or h <= 0:
        raise ValueError(f"Sheet dimensions must be positive, got ({width}, {height}).")
    if head_scale <= 0.0 or not math.isfinite(head_scale):
        raise ValueError(f"head_scale must be positive and finite, got {head_scale!r}.")
    if not math.isfinite(stagger_offset) or abs(stagger_offset) > 1.0:
        raise ValueError(f"stagger_offset must be in [-1.0, 1.0], got {stagger_offset!r}.")
    if fit_mode not in ("fit", "uniform"):
        raise ValueError(f"Unsupported fit_mode {fit_mode!r}; expected 'fit' or 'uniform'.")

    cols, n_rows = _resolve_grid_dimensions(
        num_heads=len(heads),
        columns=columns,
        rows=rows,
        heads_per_column=heads_per_column,
    )

    margin_x, margin_y = _as_pair(margin, "margin")
    usable_w = w - 2.0 * margin_x
    usable_h = h - 2.0 * margin_y
    if usable_w <= 0.0 or usable_h <= 0.0:
        raise ValueError("Margins exceed sheet dimensions, leaving no drawable area.")

    has_stagger = bool(staggered) and n_rows > 1 and stagger_offset != 0.0
    extra = abs(stagger_offset) if has_stagger else 0.0

    if spacing_ratio is not None:
        rx, ry = _as_pair(spacing_ratio, "spacing_ratio")
        gaps_x = (cols - 1 + extra) if cols > 1 or extra > 0.0 else 0.0
        gaps_y = float(max(0, n_rows - 1))
        cell_w = usable_w / ((cols + extra) + gaps_x * rx)
        cell_h = usable_h / (n_rows + gaps_y * ry)
        spacing_x = rx * cell_w
        spacing_y = ry * cell_h
    else:
        spacing_x, spacing_y = _as_pair(spacing, "spacing")
        cell_w = (usable_w - (cols - 1 + extra) * spacing_x) / (cols + extra)
        cell_h = (usable_h - (n_rows - 1) * spacing_y) / n_rows

    if cell_w <= 0.0 or cell_h <= 0.0:
        raise ValueError(
            "Insufficient sheet size for the requested grid, margin, and spacing "
            f"(computed cell size: {cell_w:.1f}x{cell_h:.1f})."
        )

    pitch_x = cell_w + spacing_x
    pitch_y = cell_h + spacing_y
    base_x = margin_x + (abs(stagger_offset) * pitch_x if (has_stagger and stagger_offset < 0.0) else 0.0)

    active_heads = list(heads[: cols * n_rows])
    bounds_list = [_measure_unit_bounds(head) for head in active_heads]
    if fit_mode == "uniform" and bounds_list:
        max_span_x = max(b[0] for b in bounds_list)
        max_span_y = max(b[1] for b in bounds_list)
        uniform_ppu = min(cell_w / max_span_x, cell_h / max_span_y) * head_scale
    else:
        uniform_ppu = 0.0

    slots: list[SheetSlot] = []
    for idx, (head, (span_x, span_y, mid_x, mid_y)) in enumerate(zip(active_heads, bounds_list)):
        row = idx // cols
        col = idx % cols
        row_shift = (stagger_offset * pitch_x) if (has_stagger and (row % 2 == 1)) else 0.0
        cx = base_x + col * pitch_x + cell_w * 0.5 + row_shift
        cy = margin_y + row * pitch_y + cell_h * 0.5
        if fit_mode == "uniform":
            ppu = uniform_ppu * head.scale
        else:
            ppu = min(cell_w / span_x, cell_h / span_y) * head_scale * head.scale
        draw_cx = cx - mid_x * ppu
        draw_cy = cy - mid_y * ppu
        slots.append(
            SheetSlot(
                index=idx,
                row=row,
                column=col,
                center_x=cx,
                center_y=cy,
                draw_center_x=draw_cx,
                draw_center_y=draw_cy,
                cell_width=cell_w,
                cell_height=cell_h,
                pixels_per_unit=ppu,
                head=head,
            )
        )

    return StudySheetLayout(
        width=w,
        height=h,
        columns=cols,
        rows=n_rows,
        staggered=bool(staggered),
        stagger_offset=float(stagger_offset),
        fit_mode=fit_mode,
        spacing_x=spacing_x,
        spacing_y=spacing_y,
        margin_x=margin_x,
        margin_y=margin_y,
        cell_width=cell_w,
        cell_height=cell_h,
        slots=tuple(slots),
    )


class StudySheet:
    """Configurable multi-head study sheet rendered via Wand (PNG, PDF, etc.) or SVG."""

    def __init__(
        self,
        heads: Sequence[LoomisHead] | None = None,
        *,
        columns: int | None = None,
        rows: int | None = None,
        heads_per_column: int | None = None,
        width: int = 1600,
        height: int = 1200,
        staggered: bool = False,
        stagger_offset: float = 0.5,
        fit_mode: FitMode = "uniform",
        spacing: float | Sequence[float] = 20.0,
        spacing_ratio: float | Sequence[float] | None = None,
        margin: float | Sequence[float] = 24.0,
        head_scale: float = 1.0,
        background: str = "white",
        style: RenderStyle | None = None,
        dpi: float | None = None,
        show_cells: bool = False,
        cell_border_color: str = "#CBD5E1",
        cell_border_width: float = 1.0,
        mode: RotationMode = "natural",
        seed: int | None = None,
        random_config: RandomConfig | None = None,
        random_kwargs: dict[str, Any] | None = None,
        **style_kwargs: Any,
    ) -> None:
        if heads is None:
            cols, n_rows = _resolve_grid_dimensions(
                num_heads=None,
                columns=columns,
                rows=rows,
                heads_per_column=heads_per_column,
            )
            rng = py_random.Random(seed)
            extra_rand = dict(random_kwargs or {})
            generated: list[LoomisHead] = []
            for _ in range(cols * n_rows):
                generated.append(
                    create_random_head(
                        mode=mode,
                        rng=rng,
                        random_config=random_config,
                        **extra_rand,
                    )
                )
            resolved_heads: list[LoomisHead] = generated
        else:
            resolved_heads = list(heads)
            cols, n_rows = _resolve_grid_dimensions(
                num_heads=len(resolved_heads),
                columns=columns,
                rows=rows,
                heads_per_column=heads_per_column,
            )

        self.heads = resolved_heads
        self.background = background
        self.style = _resolve_style(style, style_kwargs)
        self.dpi = float(dpi) if dpi is not None else None
        self.show_cells = bool(show_cells)
        self.cell_border_color = cell_border_color
        self.cell_border_width = float(cell_border_width)
        self.layout = compute_sheet_layout(
            self.heads,
            width=width,
            height=height,
            columns=cols,
            rows=n_rows,
            staggered=staggered,
            stagger_offset=stagger_offset,
            fit_mode=fit_mode,
            spacing=spacing,
            spacing_ratio=spacing_ratio,
            margin=margin,
            head_scale=head_scale,
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize sheet layout and all placed head specifications to a dictionary."""
        return {
            "width": self.layout.width,
            "height": self.layout.height,
            "columns": self.layout.columns,
            "rows": self.layout.rows,
            "heads_per_column": self.layout.rows,
            "staggered": self.layout.staggered,
            "stagger_offset": self.layout.stagger_offset,
            "fit_mode": self.layout.fit_mode,
            "spacing": [self.layout.spacing_x, self.layout.spacing_y],
            "margin": [self.layout.margin_x, self.layout.margin_y],
            "cell_size": [round(self.layout.cell_width, 3), round(self.layout.cell_height, 3)],
            "background": self.background,
            "slots": [
                {
                    "index": slot.index,
                    "row": slot.row,
                    "column": slot.column,
                    "center": [round(slot.center_x, 3), round(slot.center_y, 3)],
                    "head": slot.head.to_dict(),
                }
                for slot in self.layout.slots
            ],
        }

    def draw_on(self, image: Image) -> Image:
        """Draw the study sheet onto an existing Wand ``Image`` and return it."""
        if self.show_cells and self.cell_border_width > 0.0:
            _, Drawing, Color = _require_wand()
            with Drawing() as draw:
                draw.fill_color = Color("transparent")
                draw.stroke_color = Color(self.cell_border_color)
                draw.stroke_width = self.cell_border_width
                for slot in self.layout.slots:
                    left = slot.center_x - slot.cell_width * 0.5
                    top = slot.center_y - slot.cell_height * 0.5
                    right = slot.center_x + slot.cell_width * 0.5
                    bottom = slot.center_y + slot.cell_height * 0.5
                    draw.rectangle(left=left, top=top, right=right, bottom=bottom)
                draw.draw(image)

        for slot in self.layout.slots:
            geom = slot.build_geometry(samples=self.style.samples)
            draw_geometry_on(image, geom, style=self.style)

        return image

    def render(self) -> Image:
        """Create a new Wand ``Image`` and render the entire study sheet onto it."""
        ImageCls, _, Color = _require_wand()
        image = ImageCls(
            width=self.layout.width,
            height=self.layout.height,
            background=Color(self.background),
        )
        try:
            if self.dpi is not None:
                image.resolution = (self.dpi, self.dpi)
            self.draw_on(image)
        except Exception:
            image.close()
            raise
        return image

    def to_blob(self, *, image_format: str = "png") -> bytes:
        """Render the study sheet and return encoded bytes (e.g. ``'png'``, ``'pdf'``)."""
        with self.render() as image:
            return bytes(image.make_blob(format=image_format))

    def to_png_blob(self) -> bytes:
        """Render the study sheet and return PNG-encoded bytes."""
        return self.to_blob(image_format="png")

    def to_pdf_blob(self) -> bytes:
        """Render the study sheet and return PDF-encoded bytes."""
        return self.to_blob(image_format="pdf")

    def save(self, path: str | Path, *, image_format: str | None = None) -> Path:
        """Render the study sheet and save it to ``path`` (PNG, PDF, WebP, SVG, etc.)."""
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fmt = (image_format or out_path.suffix.lstrip(".")).lower()
        if fmt == "svg":
            out_path.write_text(self.to_svg(), encoding="utf-8")
            return out_path

        with self.render() as image:
            if image_format:
                with image.convert(image_format) as converted:
                    converted.save(filename=str(out_path))
            else:
                image.save(filename=str(out_path))
        return out_path

    def to_svg(self) -> str:
        """Render the study sheet as an SVG XML string."""
        w, h = self.layout.width, self.layout.height
        front_color = self.style.front_stroke_color or self.style.stroke_color
        back_color = self.style.back_stroke_color or self.style.stroke_color
        arrow_color = self.style.arrow_color or back_color
        arrow_width = (
            self.style.arrow_stroke_width
            if self.style.arrow_stroke_width is not None
            else self.style.back_stroke_width
        )
        arrow_opacity = (
            self.style.arrow_opacity
            if self.style.arrow_opacity is not None
            else self.style.back_opacity
        )

        if isinstance(self.style.dash_back, str):
            dash_str = self.style.dash_back.strip()
        elif self.style.dash_back:
            dash_str = ",".join(f"{float(v):g}" for v in self.style.dash_back)
        else:
            dash_str = ""
        dash_attr = f' stroke-dasharray="{dash_str}"' if dash_str else ""

        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
        ]
        if self.background and self.background.lower() != "transparent":
            parts.append(f'<rect width="100%" height="100%" fill="{self.background}"/>')

        if self.show_cells and self.cell_border_width > 0.0:
            parts.append(
                f'<g fill="none" stroke="{self.cell_border_color}" stroke-width="{self.cell_border_width:g}">'
            )
            for slot in self.layout.slots:
                x = slot.center_x - slot.cell_width * 0.5
                y = slot.center_y - slot.cell_height * 0.5
                parts.append(
                    f'<rect x="{x:.3f}" y="{y:.3f}" width="{slot.cell_width:.3f}" height="{slot.cell_height:.3f}"/>'
                )
            parts.append("</g>")

        back_paths: list[str] = []
        arrow_paths: list[str] = []
        front_paths: list[str] = []
        for slot in self.layout.slots:
            geom = slot.build_geometry(samples=self.style.samples)
            back_paths.extend(polyline_to_svg_path(p) for p in geom.back_polylines)
            arrow_paths.extend(polyline_to_svg_path(p) for p in geom.arrow_polylines)
            front_paths.extend(polyline_to_svg_path(p) for p in geom.front_polylines)

        if back_paths and self.style.back_stroke_width > 0.0 and self.style.back_opacity > 0.0:
            parts.append(
                f'<path d="{"".join(back_paths)}" fill="none" stroke="{back_color}" '
                f'stroke-width="{self.style.back_stroke_width:g}" opacity="{self.style.back_opacity:g}" '
                f'stroke-linecap="{self.style.line_cap}" stroke-linejoin="{self.style.line_join}"{dash_attr}/>'
            )
        if arrow_paths and arrow_width > 0.0 and arrow_opacity > 0.0:
            parts.append(
                f'<path d="{"".join(arrow_paths)}" fill="none" stroke="{arrow_color}" '
                f'stroke-width="{arrow_width:g}" opacity="{arrow_opacity:g}" '
                f'stroke-linecap="{self.style.line_cap}" stroke-linejoin="{self.style.line_join}"{dash_attr}/>'
            )
        if front_paths and self.style.front_stroke_width > 0.0 and self.style.front_opacity > 0.0:
            parts.append(
                f'<path d="{"".join(front_paths)}" fill="none" stroke="{front_color}" '
                f'stroke-width="{self.style.front_stroke_width:g}" opacity="{self.style.front_opacity:g}" '
                f'stroke-linecap="{self.style.line_cap}" stroke-linejoin="{self.style.line_join}"/>'
            )

        parts.append("</svg>")
        return "".join(parts)


def render_study_sheet(
    heads: Sequence[LoomisHead] | None = None,
    **kwargs: Any,
) -> Image:
    """Create a :class:`StudySheet` and render it to a new Wand ``Image``."""
    return StudySheet(heads=heads, **kwargs).render()


def study_sheet_to_blob(
    heads: Sequence[LoomisHead] | None = None,
    *,
    image_format: str = "png",
    **kwargs: Any,
) -> bytes:
    """Create a :class:`StudySheet` and return encoded image bytes."""
    return StudySheet(heads=heads, **kwargs).to_blob(image_format=image_format)


def study_sheet_to_png_blob(
    heads: Sequence[LoomisHead] | None = None,
    **kwargs: Any,
) -> bytes:
    """Create a :class:`StudySheet` and return PNG-encoded bytes."""
    return StudySheet(heads=heads, **kwargs).to_png_blob()


def study_sheet_to_pdf_blob(
    heads: Sequence[LoomisHead] | None = None,
    **kwargs: Any,
) -> bytes:
    """Create a :class:`StudySheet` and return PDF-encoded bytes."""
    return StudySheet(heads=heads, **kwargs).to_pdf_blob()


def save_study_sheet(
    path: str | Path,
    heads: Sequence[LoomisHead] | None = None,
    *,
    image_format: str | None = None,
    **kwargs: Any,
) -> Path:
    """Create a :class:`StudySheet` and save it to ``path`` (PNG, PDF, etc.)."""
    return StudySheet(heads=heads, **kwargs).save(path, image_format=image_format)
