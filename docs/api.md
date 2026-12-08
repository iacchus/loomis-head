# Python API Reference

## Model: `LoomisHead`

```python
from loomis_head import LoomisHead
```

### Constructors

- `LoomisHead(*, yaw=None, pitch=None, roll=None, degrees=True, quaternion=None, radius=1.0, scale=1.0, position=None, side_cut=0.66, face_age=0.75, chin_width=1.0, show_face=True, show_arrow=True, show_silhouette=True, show_side_rims=True, show_side_cross=True)`
- `LoomisHead.from_euler(yaw=0.0, pitch=0.0, roll=0.0, *, degrees=True, **kwargs)`
- `LoomisHead.from_quaternion(quaternion, **kwargs)`
- `LoomisHead.random_natural(*, seed=None, **kwargs)`
- `LoomisHead.random_uniform(*, seed=None, **kwargs)`
- `LoomisHead.random(*, mode="natural", seed=None, **kwargs)`
- `LoomisHead.from_dict(data)`

### Orientation Methods

- `head.set_euler(yaw=0.0, pitch=0.0, roll=0.0, *, degrees=True) -> LoomisHead`
- `head.set_quaternion(quaternion) -> LoomisHead`
- `head.euler(*, degrees=True) -> tuple[float, float, float]`
- `head.to_dict() -> dict`

### Geometry & Vector Export

- `head.build_geometry(width=800.0, height=800.0, *, samples=256) -> HeadGeometry`
  Returns `HeadGeometry(front_polylines, back_polylines, arrow_polylines, width, height)` where each polyline is a `list[Vec2]`.
- `head.to_svg(width=800, height=800, *, stroke_color="#6A54E7", front_stroke_width=4.0, back_stroke_width=2.5, back_opacity=0.6, dash_back=(5.0, 6.0), background=None, samples=256) -> str`

### Wand Rendering Methods

- `head.render(*, width=800, height=800, background="transparent", style=None, **style_kwargs) -> wand.image.Image`
- `head.draw_on(image, *, style=None, **style_kwargs) -> wand.image.Image`
- `head.to_blob(*, image_format="png", width=800, height=800, background="transparent", style=None, **style_kwargs) -> bytes`
- `head.to_png_blob(*, width=800, height=800, background="transparent", style=None, **style_kwargs) -> bytes`
- `head.save(path, *, image_format=None, width=800, height=800, background="transparent", style=None, **style_kwargs) -> pathlib.Path`

## Rendering Functions & `RenderStyle`

```python
from loomis_head import (
    RenderStyle,
    draw_geometry_on,
    draw_head,
    render_head,
    save_head,
    to_blob,
    to_png_blob,
)
```

### `RenderStyle` Fields

| Field | Default | Description |
| --- | --- | --- |
| `stroke_color` | `"#6A54E7"` | Base stroke color for all lines |
| `front_stroke_color` | `None` | Override color for front lines |
| `back_stroke_color` | `None` | Override color for back lines |
| `arrow_color` | `None` | Override color for forward arrow (defaults to back color) |
| `front_stroke_width` | `4.0` | Stroke width in pixels for front lines |
| `back_stroke_width` | `2.5` | Stroke width in pixels for back lines (`0` hides back lines) |
| `arrow_stroke_width` | `None` | Stroke width for forward arrow (defaults to `back_stroke_width`) |
| `front_opacity` | `1.0` | Opacity of front lines (`0.0 .. 1.0`) |
| `back_opacity` | `0.6` | Opacity of back lines (`0.0 .. 1.0`) |
| `arrow_opacity` | `None` | Opacity of forward arrow (defaults to `back_opacity`) |
| `dash_back` | `(5.0, 6.0)` | Dash array (`Sequence[float]`, `"5,6"`, or `None`/`()` for solid) |
| `dash_arrow` | `None` | Dash array for arrow (`None` inherits `dash_back`; `()`/`""` forces solid) |
| `line_cap` | `"round"` | `"butt"`, `"round"`, or `"square"` |
| `line_join` | `"round"` | `"miter"`, `"round"`, or `"bevel"` |
| `antialias` | `True` | Enable stroke anti-aliasing |
| `samples` | `256` | Number of segments per circle (`16 .. 1024`) |

## Randomization API

```python
from loomis_head import (
    RandomConfig,
    create_random_head,
    random_natural_rotation,
    random_rotation,
    random_uniform_rotation,
)
```

- `random_natural_rotation(*, yaw_range=(-85.0, 85.0), pitch_range=(-45.0, 45.0), roll_range=(-25.0, 25.0), seed=None, rng=None) -> Quaternion`
- `random_uniform_rotation(*, seed=None, rng=None) -> Quaternion`
- `random_rotation(mode="natural", *, yaw_range=..., pitch_range=..., roll_range=..., seed=None, rng=None) -> Quaternion`
- `create_random_head(*, mode="natural", seed=None, rng=None, random_config=None, randomize_rotation=None, randomize_side_cut=None, randomize_face_age=None, randomize_chin_width=None, randomize_scale=None, randomize_position=None, ...)`

### Randomization Defaults

When `create_random_head` (or `LoomisHead.random*`) is called without overrides:

- `mode="natural"`
- `randomize_rotation=True`
- `randomize_side_cut=True` (`(0.50, 0.85)`)
- `randomize_face_age=True` (`(0.10, 1.00)`)
- `randomize_chin_width=True` (`(0.40, 1.35)`)
- `randomize_scale=False`
- `randomize_position=False`

Passing an explicit value (e.g. `side_cut=0.66`) always overrides randomization for that parameter.

## Study Sheets: `StudySheet`

```python
from loomis_head import (
    StudySheet,
    StudySheetLayout,
    SheetSlot,
    compute_sheet_layout,
    render_study_sheet,
    save_study_sheet,
    study_sheet_to_blob,
    study_sheet_to_pdf_blob,
    study_sheet_to_png_blob,
)
```

### Constructor

```python
StudySheet(
    heads=None,                 # Sequence[LoomisHead] or None to auto-generate
    *,
    columns=None,               # Number of columns (default: 4)
    rows=None,                  # Number of rows (heads per column; default: 3)
    heads_per_column=None,      # Explicit alias for rows
    width=1600,                 # Output image width in pixels
    height=1200,                # Output image height in pixels
    staggered=False,            # False = aligned columns; True = interlaced odd rows
    stagger_offset=0.5,         # Horizontal pitch fraction for odd rows when staggered
    fit_mode="uniform",         # 'uniform' (same size across sheet) or 'fit' (maximize each cell)
    spacing=20.0,               # Scalar or (spacing_x, spacing_y) between cells in pixels
    spacing_ratio=None,         # Optional proportional gap relative to cell size (e.g. 0.15 = 15%)
    margin=24.0,                # Scalar or (margin_x, margin_y) outer border margin
    head_scale=1.0,             # In-cell scale multiplier (1.0 fills the cell tightly)
    background="white",         # Canvas background color
    style=None,                 # RenderStyle (or pass style kwargs directly)
    dpi=None,                   # Optional DPI metadata (e.g. 300 for PDF output)
    show_cells=False,           # Draw subtle cell bounding boxes
    cell_border_color="#CBD5E1",
    cell_border_width=1.0,
    mode="natural",             # Random mode when heads=None
    seed=None,                  # Random seed when heads=None
    random_config=None,         # Optional RandomConfig when heads=None
    random_kwargs=None,         # Extra kwargs forwarded to create_random_head
    **style_kwargs,             # Any RenderStyle field overrides
)
```

### Methods

- `sheet.render() -> wand.image.Image`
- `sheet.draw_on(image) -> wand.image.Image`
- `sheet.to_blob(*, image_format="png") -> bytes`
- `sheet.to_png_blob() -> bytes`
- `sheet.to_pdf_blob() -> bytes`
- `sheet.save(path, *, image_format=None) -> pathlib.Path` (supports PNG, PDF, WebP, SVG, etc.)
- `sheet.to_svg() -> str`
- `sheet.to_dict() -> dict`

## Math Primitives

```python
from loomis_head import Quaternion, Vec2, Vec3
```

- `Vec2(x, y)` and `Vec3(x, y, z)` support vector arithmetic, `magnitude()`, `normalized()`, `dot()`, `cross()`, `lerp()`.
- `Quaternion(w=1.0, x=0.0, y=0.0, z=0.0)` supports:
  - `Quaternion.identity()`
  - `Quaternion.from_axis_angle(axis, angle, *, degrees=False)`
  - `Quaternion.from_euler(yaw=0.0, pitch=0.0, roll=0.0, *, degrees=True)`
  - `Quaternion.from_sequence(values)`
  - `to_euler(*, degrees=True)`, `to_matrix()`, `rotate(vec)`, `conjugated()`, `normalized()`.
