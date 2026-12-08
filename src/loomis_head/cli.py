"""Command-line interface for generating and rendering Loomis head guides."""

from __future__ import annotations

import json
import random as py_random
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

import click

from ._version import __version__
from . import config
from .head import LoomisHead
from .math3d import Quaternion
from .randomizer import (
    DEFAULT_CHIN_WIDTH_RANGE,
    DEFAULT_FACE_AGE_RANGE,
    DEFAULT_PITCH_RANGE,
    DEFAULT_ROLL_RANGE,
    DEFAULT_SCALE_RANGE,
    DEFAULT_SIDE_CUT_RANGE,
    DEFAULT_YAW_RANGE,
    create_random_head,
    random_rotation,
)
from .renderer import RenderStyle
from .sheet import StudySheet

F = TypeVar("F", bound=Callable[..., Any])


def _shared_canvas_style_options(
    *,
    default_width: int = 800,
    default_height: int = 800,
    default_background: str = config.DEFAULT_BACKGROUND,
    include_placement: bool = True,
) -> Callable[[F], F]:
    """Build a decorator attaching shared canvas, guide, anatomy, and styling options."""

    def decorator(func: F) -> F:
        options: list[Any] = [
            click.option("--width", type=int, default=default_width, show_default=True, help="Canvas width in pixels."),
            click.option("--height", type=int, default=default_height, show_default=True, help="Canvas height in pixels."),
            click.option(
                "--background",
                type=str,
                default=default_background,
                show_default=True,
                help="Background color (e.g. 'transparent', 'white', '#1E1E2E').",
            ),
            click.option(
                "--format",
                "image_format",
                type=str,
                default=None,
                help="Output format (e.g. png, pdf, webp, jpg, svg). Inferred from output filename or defaults to png.",
            ),
            click.option("--radius", type=float, default=config.RADIUS.default, show_default=True, help="Head sphere radius."),
            click.option("--scale", type=float, default=None, help="Canvas/head scale multiplier (default: 1.0)."),
        ]
        if include_placement:
            options.extend(
                [
                    click.option("--x", "pos_x", type=float, default=None, help="Center X coordinate in pixels (default: width/2)."),
                    click.option("--y", "pos_y", type=float, default=None, help="Center Y coordinate in pixels (default: height/2)."),
                ]
            )
        options.extend(
            [
                click.option("--side-cut", type=float, default=None, help="Side plane cut ratio [0.05..1.0]."),
                click.option("--face-age", type=float, default=None, help="Face proportion factor [0.0..1.0]."),
                click.option("--chin-width", type=float, default=None, help="Chin width multiplier [0.0..1.5]."),
                click.option("--face/--no-face", "show_face", default=True, show_default=True, help="Show jaw, chin, and cheekbone guides."),
                click.option("--arrow/--no-arrow", "show_arrow", default=True, show_default=True, help="Show forward direction arrow."),
                click.option("--silhouette/--no-silhouette", "show_silhouette", default=True, show_default=True, help="Show outer sphere silhouette."),
                click.option("--side-rims/--no-side-rims", "show_side_rims", default=True, show_default=True, help="Show side-plane circular rims."),
                click.option("--side-cross/--no-side-cross", "show_side_cross", default=True, show_default=True, help="Show side-plane crosshair lines."),
                click.option("--color", "stroke_color", type=str, default=config.DEFAULT_STROKE_COLOR, show_default=True, help="Default stroke color."),
                click.option("--front-color", type=str, default=None, help="Override stroke color for front lines."),
                click.option("--back-color", type=str, default=None, help="Override stroke color for back lines."),
                click.option("--arrow-color", type=str, default=None, help="Override stroke color for direction arrow."),
                click.option("--front-width", type=float, default=config.FRONT_STROKE_WIDTH.default, show_default=True, help="Front line stroke width."),
                click.option("--back-width", type=float, default=config.BACK_STROKE_WIDTH.default, show_default=True, help="Back line stroke width."),
                click.option("--front-opacity", type=float, default=1.0, show_default=True, help="Front line opacity [0.0..1.0]."),
                click.option("--back-opacity", type=float, default=config.BACK_OPACITY.default, show_default=True, help="Back line opacity [0.0..1.0]."),
                click.option("--dash", "dash_back", type=str, default="5,6", show_default=True, help="Comma-separated dash pattern for back lines."),
                click.option("--no-dash", is_flag=True, default=False, help="Draw back lines solid without dashing."),
                click.option("--samples", type=int, default=config.SAMPLES.default, show_default=True, help="Samples per circle."),
                click.option("--json-metadata", is_flag=True, default=False, help="Print resolved head parameters as JSON."),
            ]
        )
        for opt in reversed(options):
            func = opt(func)
        return func

    return decorator


def _shared_random_options(func: F) -> F:
    """Attach shared randomization controls to a Click command."""
    options = [
        click.option(
            "--mode",
            type=click.Choice(["natural", "uniform"], case_sensitive=False),
            default="natural",
            show_default=True,
            help="Random rotation mode: upright natural poses or uniform 3D orientations.",
        ),
        click.option("--seed", type=int, default=None, help="Random seed for reproducible generation."),
        click.option("--randomize-rotation/--no-randomize-rotation", default=True, show_default=True, help="Randomize head orientation."),
        click.option("--randomize-side-cut/--no-randomize-side-cut", default=True, show_default=True, help="Randomize side-plane cut."),
        click.option("--randomize-face-age/--no-randomize-face-age", default=True, show_default=True, help="Randomize face age/elongation."),
        click.option("--randomize-chin-width/--no-randomize-chin-width", default=True, show_default=True, help="Randomize chin width."),
        click.option("--randomize-scale/--no-randomize-scale", default=False, show_default=True, help="Randomize head scale."),
        click.option("--yaw-range", nargs=2, type=float, default=DEFAULT_YAW_RANGE, show_default=True, help="Min and max yaw in degrees (natural mode)."),
        click.option("--pitch-range", nargs=2, type=float, default=DEFAULT_PITCH_RANGE, show_default=True, help="Min and max pitch in degrees (natural mode)."),
        click.option("--roll-range", nargs=2, type=float, default=DEFAULT_ROLL_RANGE, show_default=True, help="Min and max roll in degrees (natural mode)."),
        click.option("--side-cut-range", nargs=2, type=float, default=DEFAULT_SIDE_CUT_RANGE, show_default=True, help="Min and max side-cut ratio."),
        click.option("--face-age-range", nargs=2, type=float, default=DEFAULT_FACE_AGE_RANGE, show_default=True, help="Min and max face-age ratio."),
        click.option("--chin-width-range", nargs=2, type=float, default=DEFAULT_CHIN_WIDTH_RANGE, show_default=True, help="Min and max chin width."),
        click.option("--scale-range", nargs=2, type=float, default=DEFAULT_SCALE_RANGE, show_default=True, help="Min and max scale when --randomize-scale is enabled."),
    ]
    for opt in reversed(options):
        func = opt(func)
    return func


def _build_style(params: dict[str, Any]) -> RenderStyle:
    dash = None if params["no_dash"] else params["dash_back"]
    return RenderStyle(
        stroke_color=params["stroke_color"],
        front_stroke_color=params["front_color"],
        back_stroke_color=params["back_color"],
        arrow_color=params["arrow_color"],
        front_stroke_width=params["front_width"],
        back_stroke_width=params["back_width"],
        front_opacity=params["front_opacity"],
        back_opacity=params["back_opacity"],
        dash_back=dash,
        samples=params["samples"],
    )


def _resolve_position(pos_x: float | None, pos_y: float | None, width: int, height: int) -> tuple[float, float] | None:
    if pos_x is None and pos_y is None:
        return None
    return (
        width * 0.5 if pos_x is None else float(pos_x),
        height * 0.5 if pos_y is None else float(pos_y),
    )


def _resolve_output_format(output: str, image_format: str | None) -> str:
    if image_format:
        return image_format.lower().lstrip(".")
    if output != "-":
        suffix = Path(output).suffix.lower().lstrip(".")
        if suffix:
            return suffix
    return "png"


def _create_random_from_params(
    params: dict[str, Any],
    *,
    seed: int | None = None,
    rng: py_random.Random | None = None,
    position: tuple[float, float] | None = None,
) -> LoomisHead:
    return create_random_head(
        mode=params["mode"].lower(),
        seed=seed,
        rng=rng,
        randomize_rotation=params["randomize_rotation"],
        randomize_side_cut=params["randomize_side_cut"],
        randomize_face_age=params["randomize_face_age"],
        randomize_chin_width=params["randomize_chin_width"],
        randomize_scale=params["randomize_scale"],
        yaw_range=params["yaw_range"],
        pitch_range=params["pitch_range"],
        roll_range=params["roll_range"],
        side_cut_range=params["side_cut_range"],
        face_age_range=params["face_age_range"],
        chin_width_range=params["chin_width_range"],
        scale_range=params["scale_range"],
        yaw=params.get("yaw"),
        pitch=params.get("pitch"),
        roll=params.get("roll"),
        quaternion=params.get("quaternion"),
        radius=params["radius"],
        scale=params["scale"],
        position=position,
        side_cut=params["side_cut"],
        face_age=params["face_age"],
        chin_width=params["chin_width"],
        show_face=params["show_face"],
        show_arrow=params["show_arrow"],
        show_silhouette=params["show_silhouette"],
        show_side_rims=params["show_side_rims"],
        show_side_cross=params["show_side_cross"],
    )


def _emit_rendered_head(
    head: LoomisHead,
    *,
    output: str,
    width: int,
    height: int,
    background: str,
    image_format: str | None,
    style: RenderStyle,
) -> None:
    fmt = _resolve_output_format(output, image_format)

    if fmt == "svg":
        dash_str = ",".join(f"{v:g}" for v in style.dash_back) if isinstance(style.dash_back, tuple) else (style.dash_back or "")
        svg_text = head.to_svg(
            width=width,
            height=height,
            stroke_color=style.front_stroke_color or style.stroke_color,
            front_stroke_width=style.front_stroke_width,
            back_stroke_width=style.back_stroke_width,
            back_opacity=style.back_opacity,
            dash_back=dash_str or None,
            background=background,
            samples=style.samples,
        )
        if output == "-":
            click.echo(svg_text, nl=False)
        else:
            out_path = Path(output)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(svg_text, encoding="utf-8")
        return

    if output == "-":
        blob = head.to_blob(
            image_format=fmt,
            width=width,
            height=height,
            background=background,
            style=style,
        )
        sys.stdout.buffer.write(blob)
        sys.stdout.buffer.flush()
    else:
        head.save(
            output,
            image_format=fmt,
            width=width,
            height=height,
            background=background,
            style=style,
        )


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(version=__version__, prog_name="loomis-head")
def main() -> None:
    """Generate and render Andrew Loomis 3D head construction guides with Wand."""


@main.command("render")
@click.option(
    "-o",
    "--output",
    type=str,
    default="loomis_head.png",
    show_default=True,
    help="Output file path, or '-' to write raw image bytes to stdout.",
)
@click.option("--yaw", type=float, default=None, help="Head yaw angle in degrees (left/right).")
@click.option("--pitch", type=float, default=None, help="Head pitch angle in degrees (up/down).")
@click.option("--roll", type=float, default=None, help="Head roll angle in degrees (tilt).")
@click.option("--quaternion", nargs=4, type=float, default=None, help="Orientation quaternion as 4 floats: W X Y Z.")
@click.option("--random", "use_random", is_flag=True, default=False, help="Randomize unspecified head parameters.")
@_shared_random_options
@_shared_canvas_style_options()
def render_cmd(**params: Any) -> None:
    """Render a single Loomis head with specific or randomized parameters."""
    if params["quaternion"] is not None and any(params[k] is not None for k in ("yaw", "pitch", "roll")):
        raise click.UsageError("Specify either --quaternion or --yaw/--pitch/--roll, not both.")

    position = _resolve_position(params["pos_x"], params["pos_y"], params["width"], params["height"])
    style = _build_style(params)

    if params["use_random"]:
        head = _create_random_from_params(
            params,
            seed=params["seed"],
            position=position,
        )
    else:
        head = LoomisHead(
            yaw=params["yaw"],
            pitch=params["pitch"],
            roll=params["roll"],
            quaternion=params["quaternion"],
            radius=params["radius"],
            scale=config.SCALE.default if params["scale"] is None else params["scale"],
            position=position,
            side_cut=config.SIDE_CUT.default if params["side_cut"] is None else params["side_cut"],
            face_age=config.FACE_AGE.default if params["face_age"] is None else params["face_age"],
            chin_width=config.CHIN_WIDTH.default if params["chin_width"] is None else params["chin_width"],
            show_face=params["show_face"],
            show_arrow=params["show_arrow"],
            show_silhouette=params["show_silhouette"],
            show_side_rims=params["show_side_rims"],
            show_side_cross=params["show_side_cross"],
        )

    _emit_rendered_head(
        head,
        output=params["output"],
        width=params["width"],
        height=params["height"],
        background=params["background"],
        image_format=params["image_format"],
        style=style,
    )

    if params["json_metadata"]:
        click.echo(json.dumps(head.to_dict(), indent=2), err=(params["output"] == "-"))


@main.command("random")
@click.option(
    "-o",
    "--output",
    type=str,
    default="loomis_head_{index:03d}.png",
    show_default=True,
    help="Output path, pattern (supports '{index}'), or '-' for single-image stdout.",
)
@click.option("-n", "--count", type=int, default=1, show_default=True, help="Number of random heads to generate.")
@click.option(
    "--metadata-file",
    type=click.Path(dir_okay=False, path_type=Path),
    default=None,
    help="Optional JSON file path to save metadata for all generated heads.",
)
@_shared_random_options
@_shared_canvas_style_options()
def random_cmd(**params: Any) -> None:
    """Generate one or more randomized Loomis heads."""
    count = params["count"]
    if count < 1:
        raise click.UsageError("--count must be at least 1.")
    output = params["output"]
    if output == "-" and count > 1:
        raise click.UsageError("Cannot write multiple images to stdout ('-'); use a filename pattern with '{index}'.")

    rng = py_random.Random(params["seed"])
    style = _build_style(params)
    position = _resolve_position(params["pos_x"], params["pos_y"], params["width"], params["height"])
    records: list[dict[str, Any]] = []

    for idx in range(1, count + 1):
        head = _create_random_from_params(params, rng=rng, position=position)

        if output == "-":
            target = "-"
        elif "{index" in output:
            target = output.format(index=idx)
        elif count == 1:
            target = output
        else:
            p = Path(output)
            target = str(p.with_name(f"{p.stem}_{idx:03d}{p.suffix}"))

        _emit_rendered_head(
            head,
            output=target,
            width=params["width"],
            height=params["height"],
            background=params["background"],
            image_format=params["image_format"],
            style=style,
        )

        entry = head.to_dict()
        entry["index"] = idx
        entry["output"] = target
        records.append(entry)

    if params["metadata_file"] is not None:
        meta_path: Path = params["metadata_file"]
        meta_path.parent.mkdir(parents=True, exist_ok=True)
        meta_path.write_text(json.dumps(records, indent=2), encoding="utf-8")

    if params["json_metadata"]:
        payload: Any = records[0] if count == 1 else records
        click.echo(json.dumps(payload, indent=2), err=(output == "-"))


@main.command("pose")
@click.option("--yaw", type=float, default=None, help="Yaw angle in degrees.")
@click.option("--pitch", type=float, default=None, help="Pitch angle in degrees.")
@click.option("--roll", type=float, default=None, help="Roll angle in degrees.")
@click.option("--quaternion", nargs=4, type=float, default=None, help="Quaternion as W X Y Z.")
@click.option("--random", "use_random", is_flag=True, default=False, help="Sample a random rotation.")
@click.option(
    "--mode",
    type=click.Choice(["natural", "uniform"], case_sensitive=False),
    default="natural",
    show_default=True,
    help="Random rotation mode when --random is enabled.",
)
@click.option("--seed", type=int, default=None, help="Random seed when --random is enabled.")
def pose_cmd(
    yaw: float | None,
    pitch: float | None,
    roll: float | None,
    quaternion: tuple[float, float, float, float] | None,
    use_random: bool,
    mode: str,
    seed: int | None,
) -> None:
    """Inspect, convert, or sample 3D head poses as JSON."""
    if use_random:
        q = random_rotation(mode=mode.lower(), seed=seed)  # type: ignore[arg-type]
    elif quaternion is not None:
        q = Quaternion.from_sequence(quaternion)
    else:
        q = Quaternion.from_euler(
            yaw=0.0 if yaw is None else yaw,
            pitch=0.0 if pitch is None else pitch,
            roll=0.0 if roll is None else roll,
            degrees=True,
        )
    y_deg, p_deg, r_deg = q.to_euler(degrees=True)
    click.echo(
        json.dumps(
            {
                "quaternion": q.as_list(),
                "euler_deg": {
                    "yaw": round(y_deg, 6),
                    "pitch": round(p_deg, 6),
                    "roll": round(r_deg, 6),
                },
            },
            indent=2,
        )
    )


@main.command("sheet")
@click.option(
    "-o",
    "--output",
    type=str,
    default="loomis_sheet.png",
    show_default=True,
    help="Output path (png, pdf, webp, svg, etc.) or '-' for binary stdout.",
)
@click.option("--columns", type=int, default=4, show_default=True, help="Number of columns (heads per row).")
@click.option(
    "--heads-per-column",
    "--rows",
    "heads_per_column",
    type=int,
    default=3,
    show_default=True,
    help="Number of heads per column (rows).",
)
@click.option(
    "--staggered/--aligned",
    default=False,
    show_default=True,
    help="Interlace odd rows horizontally with neighboring rows, or keep columns aligned.",
)
@click.option(
    "--stagger-offset",
    type=float,
    default=0.5,
    show_default=True,
    help="Horizontal shift fraction for odd rows when --staggered is enabled.",
)
@click.option(
    "--fit-mode",
    type=click.Choice(["uniform", "fit"], case_sensitive=False),
    default="uniform",
    show_default=True,
    help="Cell scaling mode: 'uniform' gives all heads the same scale; 'fit' maximizes each head in its cell.",
)
@click.option("--spacing", type=float, default=20.0, show_default=True, help="Default gap between head cells in pixels.")
@click.option("--spacing-x", type=float, default=None, help="Horizontal gap between columns in pixels.")
@click.option("--spacing-y", type=float, default=None, help="Vertical gap between rows in pixels.")
@click.option(
    "--spacing-ratio",
    type=float,
    default=None,
    help="Proportional gap relative to cell size (e.g. 0.15 = 15% of cell size; overrides --spacing).",
)
@click.option("--spacing-ratio-x", type=float, default=None, help="Horizontal proportional gap relative to cell width.")
@click.option("--spacing-ratio-y", type=float, default=None, help="Vertical proportional gap relative to cell height.")
@click.option("--margin", type=float, default=24.0, show_default=True, help="Outer canvas margin in pixels.")
@click.option("--margin-x", type=float, default=None, help="Horizontal outer margin in pixels.")
@click.option("--margin-y", type=float, default=None, help="Vertical outer margin in pixels.")
@click.option("--head-scale", type=float, default=1.0, show_default=True, help="Scale multiplier inside each cell (1.0 guarantees no overlap).")
@click.option("--dpi", type=float, default=None, help="Optional DPI metadata (recommended for PDF output, e.g. 300).")
@click.option("--show-cells/--no-cells", default=False, show_default=True, help="Draw subtle bounding boxes around each cell.")
@click.option("--cell-border-color", type=str, default="#CBD5E1", show_default=True, help="Border color when --show-cells is enabled.")
@click.option("--cell-border-width", type=float, default=1.0, show_default=True, help="Border width when --show-cells is enabled.")
@click.option(
    "--metadata-file",
    type=click.Path(dir_okay=False, path_type=Path),
    default=None,
    help="Optional JSON file path to save layout and pose metadata.",
)
@_shared_random_options
@_shared_canvas_style_options(default_width=1600, default_height=1200, default_background="white", include_placement=False)
def sheet_cmd(**params: Any) -> None:
    """Generate a multi-head study sheet (PNG, PDF, SVG, etc.)."""
    spacing_pair = (
        float(params["spacing"] if params["spacing_x"] is None else params["spacing_x"]),
        float(params["spacing"] if params["spacing_y"] is None else params["spacing_y"]),
    )
    if (
        params["spacing_ratio"] is not None
        or params["spacing_ratio_x"] is not None
        or params["spacing_ratio_y"] is not None
    ):
        base_ratio = 0.0 if params["spacing_ratio"] is None else float(params["spacing_ratio"])
        spacing_ratio_pair: tuple[float, float] | None = (
            base_ratio if params["spacing_ratio_x"] is None else float(params["spacing_ratio_x"]),
            base_ratio if params["spacing_ratio_y"] is None else float(params["spacing_ratio_y"]),
        )
    else:
        spacing_ratio_pair = None
    margin_pair = (
        float(params["margin"] if params["margin_x"] is None else params["margin_x"]),
        float(params["margin"] if params["margin_y"] is None else params["margin_y"]),
    )
    style = _build_style(params)
    random_kwargs: dict[str, Any] = {
        "randomize_rotation": params["randomize_rotation"],
        "randomize_side_cut": params["randomize_side_cut"],
        "randomize_face_age": params["randomize_face_age"],
        "randomize_chin_width": params["randomize_chin_width"],
        "randomize_scale": params["randomize_scale"],
        "yaw_range": params["yaw_range"],
        "pitch_range": params["pitch_range"],
        "roll_range": params["roll_range"],
        "side_cut_range": params["side_cut_range"],
        "face_age_range": params["face_age_range"],
        "chin_width_range": params["chin_width_range"],
        "scale_range": params["scale_range"],
        "radius": params["radius"],
        "scale": params["scale"],
        "side_cut": params["side_cut"],
        "face_age": params["face_age"],
        "chin_width": params["chin_width"],
        "show_face": params["show_face"],
        "show_arrow": params["show_arrow"],
        "show_silhouette": params["show_silhouette"],
        "show_side_rims": params["show_side_rims"],
        "show_side_cross": params["show_side_cross"],
    }

    sheet = StudySheet(
        columns=params["columns"],
        heads_per_column=params["heads_per_column"],
        width=params["width"],
        height=params["height"],
        staggered=params["staggered"],
        stagger_offset=params["stagger_offset"],
        fit_mode=params["fit_mode"].lower(),
        spacing=spacing_pair,
        spacing_ratio=spacing_ratio_pair,
        margin=margin_pair,
        head_scale=params["head_scale"],
        background=params["background"],
        style=style,
        dpi=params["dpi"],
        show_cells=params["show_cells"],
        cell_border_color=params["cell_border_color"],
        cell_border_width=params["cell_border_width"],
        mode=params["mode"].lower(),
        seed=params["seed"],
        random_kwargs=random_kwargs,
    )

    output = params["output"]
    fmt = _resolve_output_format(output, params["image_format"])
    if fmt == "svg":
        svg_text = sheet.to_svg()
        if output == "-":
            click.echo(svg_text, nl=False)
        else:
            out_path = Path(output)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(svg_text, encoding="utf-8")
    elif output == "-":
        blob = sheet.to_blob(image_format=fmt)
        sys.stdout.buffer.write(blob)
        sys.stdout.buffer.flush()
    else:
        sheet.save(output, image_format=fmt)

    if params["metadata_file"] is not None:
        meta_path: Path = params["metadata_file"]
        meta_path.parent.mkdir(parents=True, exist_ok=True)
        meta_path.write_text(json.dumps(sheet.to_dict(), indent=2), encoding="utf-8")

    if params["json_metadata"]:
        click.echo(json.dumps(sheet.to_dict(), indent=2), err=(output == "-"))
