# loomis-head

# PLEASE RENAME ME !!!!!!!!!!!!

1.... A Python library and CLI for generating and rendering 3D **Andrew Loomis head construction guides** using [Wand](https://docs.wand-py.org/) (ImageMagick).

It supports both **explicit** poses (Euler angles or quaternions) and **randomized** poses with two distinct rotation modes (`natural` upright poses and `uniform` 3D SO(3) orientations), selective parameter randomization, reproducible seeds, rendering to new or existing Wand `Image` objects, PNG/raster blobs, file output, and SVG export.

![](res/loomis_study_sheet.png)

## Features

- **3D Loomis head construction**: cranial sphere silhouette, side-plane cuts, side rims, side crosshairs, brow/midline, jawline, chin, cheekbones, and forward direction arrow.
- **Depth-aware line styling**: automatically splits geometry into front-facing solid lines and back-facing dashed, semi-transparent lines.
- **Flexible rotation input**: specify orientations with `(yaw, pitch, roll)` in degrees/radians or `[w, x, y, z]` quaternions.
- **Two separate random rotation modes** (with `seed` support):
  - **Natural mode** (`random_natural_rotation` / `LoomisHead.random_natural`): samples upright human head poses within configurable yaw, pitch, and roll bounds.
  - **Uniform mode** (`random_uniform_rotation` / `LoomisHead.random_uniform`): samples mathematically uniform 3D orientations across $SO(3)$ (including upside-down and rear views).
- **Selective randomization**: randomizes rotation, `side_cut`, `face_age`, and `chin_width` by default, while allowing any parameter to be locked or overridden.
- **Rich Wand integration**:
  - Create and return a `wand.image.Image`
  - Draw directly onto an existing `wand.image.Image`
  - Export encoded bytes via `to_png_blob()` / `to_blob(image_format=...)`
  - Save directly to disk (`png`, `webp`, `jpg`, etc.)
- **Click CLI (`loomis-head`)**: render specific heads, batch-generate randomized datasets with JSON metadata, or convert/sample poses.

## Installation

### System Requirement

`Wand` requires the **ImageMagick** shared library (`libMagickWand`) installed on your system:

- **Arch Linux**: `sudo pacman -S imagemagick`
- **Debian / Ubuntu**: `sudo apt install libmagickwand-dev`
- **macOS (Homebrew)**: `brew install imagemagick`
- **Windows**: install ImageMagick and set `MAGICK_HOME` (see the [Wand installation guide](https://docs.wand-py.org/en/latest/guide/install.html)).

### Editable / Local Installation

```bash
git clone https://github.com/iacchus/loomis-head.git
cd loomis-head
pip install -e .
```

## Quick Start (Python API)

### 1. Render a Specific Pose to a File

```python
from loomis_head import LoomisHead

head = LoomisHead.from_euler(
    yaw=30.0,
    pitch=15.0,
    roll=-5.0,
    side_cut=0.66,
    face_age=0.75,
    chin_width=1.0,
)
head.save("head_30_15.png", width=800, height=800, background="white")
```

You can also construct from a quaternion `(w, x, y, z)`:

```python
head = LoomisHead.from_quaternion([0.9239, 0.0, 0.3827, 0.0])
```

### 2. Get PNG Bytes Programmatically (Blob)

```python
from loomis_head import LoomisHead

head = LoomisHead.from_euler(yaw=-35.0, pitch=10.0)
png_bytes = head.to_png_blob(width=512, height=512, background="transparent")

# Or export any ImageMagick-supported format:
webp_bytes = head.to_blob(image_format="webp", width=512, height=512, background="#1e1e2e")
```

### 3. Work Directly with a Wand `Image`

Create a new `wand.image.Image`:

```python
from loomis_head import LoomisHead, RenderStyle

head = LoomisHead.from_euler(yaw=25.0, pitch=-12.0)
style = RenderStyle(
    stroke_color="#2563EB",
    front_stroke_width=5.0,
    back_stroke_width=2.5,
    back_opacity=0.45,
    dash_back=(6.0, 6.0),
)

with head.render(width=1024, height=1024, background="white", style=style) as img:
    # Apply any additional Wand image operations here
    img.save(filename="styled_head.png")
```

Draw onto an **existing** `wand.image.Image` (for example, placing multiple heads on one sheet):

```python
from wand.color import Color
from wand.image import Image
from loomis_head import LoomisHead

with Image(width=1200, height=400, background=Color("#F8FAFC")) as sheet:
    positions = [(200, 200), (600, 200), (1000, 200)]
    for idx, pos in enumerate(positions):
        head = LoomisHead.random_natural(seed=100 + idx, scale=0.65, position=pos)
        head.draw_on(sheet, stroke_color="#334155", front_stroke_width=3.5)
    sheet.save(filename="study_sheet.png")
```

### 4. Random Generation (Natural vs Uniform Modes)

#### Natural Mode (Default)

Generates upright human head orientations within configurable degree ranges (`yaw` in `[-85, 85]`, `pitch` in `[-45, 45]`, `roll` in `[-25, 25]` by default), plus randomized `side_cut`, `face_age`, and `chin_width`:

```python
from loomis_head import LoomisHead

# Reproducible natural pose with all structural parameters randomized
head = LoomisHead.random_natural(seed=42)

# Custom angle bounds
head_34 = LoomisHead.random_natural(
    seed=7,
    yaw_range=(-60.0, 60.0),
    pitch_range=(-25.0, 30.0),
    roll_range=(-10.0, 10.0),
)
```

#### Uniform 3D Mode

Generates mathematically uniform orientations across all of $SO(3)$ (including upside-down and rear views):

```python
from loomis_head import LoomisHead

head = LoomisHead.random_uniform(seed=42)
```

#### Selective Randomization

By default, `rotation`, `side_cut`, `face_age`, and `chin_width` are all randomized. Disable or override any individual attribute:

```python
from loomis_head import LoomisHead, RandomConfig, create_random_head

# Only randomize rotation; keep anatomical defaults
head_rot_only = LoomisHead.random_natural(
    seed=12,
    randomize_side_cut=False,
    randomize_face_age=False,
    randomize_chin_width=False,
)

# Override a specific value while randomizing everything else
head_fixed_cut = LoomisHead.random_natural(seed=12, side_cut=0.66)

# Or use a reusable RandomConfig
cfg = RandomConfig(
    mode="natural",
    seed=99,
    rotation=True,
    side_cut=True,
    face_age=False,
    chin_width=True,
    scale=True,
    scale_range=(0.8, 1.2),
)
head_from_cfg = create_random_head(random_config=cfg)
```

### 5. Multi-Head Study Sheets (PNG, PDF, SVG, Blobs)

Generate non-overlapping practice sheets with aligned or staggered (interlaced) rows, configurable columns, heads per column (`rows` / `heads_per_column`), spacing, margins, colors, stroke widths, opacity, and output format (`png`, `pdf`, `webp`, `svg`):

```python
from loomis_head import LoomisHead, RenderStyle, StudySheet

# Auto-generated random natural heads in an interlaced (brick/staggered) grid
sheet = StudySheet(
    columns=4,
    heads_per_column=3,   # 3 heads per column (12 heads total)
    staggered=True,       # interlace odd rows with neighboring rows
    stagger_offset=0.5,
    width=1800,
    height=1350,
    fit_mode="uniform",   # 'uniform' keeps all heads the same size; 'fit' maximizes per cell
    spacing_ratio=0.12,   # gap = 12% of each cell size (or use pixel spacing=(36, 40))
    margin=32,
    head_scale=1.0,       # multiplier inside cell (increase >1.0 or decrease <1.0 to tune density)
    background="#FFFFFF",
    mode="natural",
    seed=42,
    style=RenderStyle(
        front_stroke_color="#1E293B",
        back_stroke_color="#64748B",
        arrow_color="#E11D48",
        front_stroke_width=3.5,
        back_stroke_width=2.0,
        front_opacity=1.0,
        back_opacity=0.45,
        dash_back=(5.0, 5.0),
    ),
)

sheet.save("study_sheet.png")
sheet.save("study_sheet.pdf")   # or: pdf_bytes = sheet.to_pdf_blob()
png_bytes = sheet.to_png_blob() # programmatic PNG blob

# Or arrange an explicit list of custom heads:
custom_heads = [LoomisHead.from_euler(yaw=y, pitch=10) for y in (-60, -30, 0, 30, 60, 90)]
custom_sheet = StudySheet(heads=custom_heads, columns=3, heads_per_column=2, staggered=False)
custom_sheet.save("turnaround.png")
```

### 6. Pure Vector / SVG Fallback (No ImageMagick Required)

```python
from loomis_head import LoomisHead

head = LoomisHead.from_euler(yaw=40.0, pitch=15.0)
svg_markup = head.to_svg(width=600, height=600, background="white")

# Study sheets also support pure SVG:
sheet_svg = StudySheet(columns=4, heads_per_column=3, staggered=True, seed=42).to_svg()
```

## Quick Start (CLI)

```bash
# Render a specific head pose
loomis-head render --yaw 35 --pitch 15 --roll -5 --background white -o head.png

# Write raw PNG bytes to stdout
loomis-head render --yaw -25 --pitch 10 -o - > head.png

# Generate 10 random natural heads with metadata JSON
loomis-head random -n 10 --mode natural --seed 42 -o "heads/head_{index:03d}.png" --metadata-file heads/meta.json

# Generate a staggered study sheet in PNG or PDF
loomis-head sheet --columns 4 --heads-per-column 3 --staggered --spacing 36 --width 1600 --height 1200 --seed 42 -o sheet.png
loomis-head sheet --columns 4 --heads-per-column 3 --dpi 300 -o printable_sheet.pdf

# Generate a uniform 3D random head with fixed side-cut
loomis-head random --mode uniform --no-randomize-side-cut --side-cut 0.66 -o uniform.png

# Convert or sample poses
loomis-head pose --yaw 30 --pitch 15
loomis-head pose --random --mode natural --seed 123
```

See [docs/cli.md](docs/cli.md) and [docs/api.md](docs/api.md) for complete documentation.

## Parameters Reference

| Parameter | Range | Default | Description |
| --- | --- | --- | --- |
| `radius` | `0.05 .. 10.0` | `1.0` | Base sphere radius in local 3D units |
| `scale` | `0.05 .. 5.0` | `1.0` | Canvas scale multiplier (`0.3 * min(w, h) * scale`) |
| `position` | `(x, y)` or `None` | `None` | Center on canvas in pixels (`None` = canvas center) |
| `side_cut` | `0.05 .. 1.0` | `0.66` | Side-plane distance ratio from center (`1.0` disables side cuts) |
| `face_age` | `0.0 .. 1.0` | `0.75` | Jaw/face elongation factor (`0.0` = child-like, `1.0` = elongated) |
| `chin_width` | `0.0 .. 1.5` | `1.0` | Chin width multiplier (`0.0` = pointed, `1.5` = wide) |
| `show_face` | `bool` | `True` | Toggle jaw, chin, and cheekbone construction lines |
| `show_arrow` | `bool` | `True` | Toggle forward-facing direction arrow |
| `show_silhouette` | `bool` | `True` | Toggle outer sphere silhouette circle |
| `show_side_rims` | `bool` | `True` | Toggle circular side-plane rims |
| `show_side_cross` | `bool` | `True` | Toggle side-plane crosshairs |

## License

MIT License — see [LICENSE](LICENSE).
