"""Loomis Head: Andrew Loomis 3D head construction guide generator using Wand."""

from ._version import __version__
from .config import (
    BACK_OPACITY,
    BACK_STROKE_WIDTH,
    CHIN_WIDTH,
    FACE_AGE,
    FRONT_STROKE_WIDTH,
    RADIUS,
    SAMPLES,
    SCALE,
    SIDE_CUT,
    Limit,
)
from .geometry import HeadGeometry
from .head import LoomisHead
from .math3d import Quaternion, Vec2, Vec3
from .randomizer import (
    RandomConfig,
    RotationMode,
    create_random_head,
    random_natural_rotation,
    random_rotation,
    random_uniform_rotation,
)
from .renderer import (
    RenderStyle,
    draw_geometry_on,
    draw_head,
    render_head,
    save_head,
    to_blob,
    to_png_blob,
)
from .sheet import (
    FitMode,
    SheetSlot,
    StudySheet,
    StudySheetLayout,
    compute_sheet_layout,
    render_study_sheet,
    save_study_sheet,
    study_sheet_to_blob,
    study_sheet_to_pdf_blob,
    study_sheet_to_png_blob,
)

__all__ = [
    "__version__",
    "BACK_OPACITY",
    "BACK_STROKE_WIDTH",
    "CHIN_WIDTH",
    "FACE_AGE",
    "FRONT_STROKE_WIDTH",
    "FitMode",
    "HeadGeometry",
    "Limit",
    "LoomisHead",
    "Quaternion",
    "RADIUS",
    "RandomConfig",
    "RenderStyle",
    "RotationMode",
    "SAMPLES",
    "SCALE",
    "SIDE_CUT",
    "SheetSlot",
    "StudySheet",
    "StudySheetLayout",
    "Vec2",
    "Vec3",
    "compute_sheet_layout",
    "create_random_head",
    "draw_geometry_on",
    "draw_head",
    "random_natural_rotation",
    "random_rotation",
    "random_uniform_rotation",
    "render_head",
    "render_study_sheet",
    "save_head",
    "save_study_sheet",
    "study_sheet_to_blob",
    "study_sheet_to_pdf_blob",
    "study_sheet_to_png_blob",
    "to_blob",
    "to_png_blob",
]
