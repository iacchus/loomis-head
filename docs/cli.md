# CLI Reference (`loomis-head`)

After installing the package, the `loomis-head` command is available on your `PATH`.

```bash
loomis-head --help
```

## Commands

### `loomis-head render`

Render a single Loomis head using specific angles/quaternions or optional randomization.

```bash
# Default front-facing head saved to loomis_head.png
loomis-head render

# Specific Euler rotation with white background and custom colors
loomis-head render \
  --yaw 35 --pitch 15 --roll -8 \
  --width 1000 --height 1000 \
  --background white \
  --front-color "#1D4ED8" \
  --back-color "#93C5FD" \
  --front-width 5 \
  --back-width 2.5 \
  -o head.png

# Specific quaternion orientation
loomis-head render --quaternion 0.9239 0.0 0.3827 0.0 -o quat_head.png

# Output raw PNG bytes to stdout
loomis-head render --yaw -30 --pitch 20 -o - > piped.png

# Output SVG directly (does not require ImageMagick)
loomis-head render --yaw 25 --pitch -10 --format svg -o head.svg

# Randomize inside render while keeping side-cut fixed
loomis-head render --random --mode natural --seed 42 --no-randomize-side-cut --side-cut 0.66 --json-metadata -o rand.png
```

### `loomis-head random`

Generate one or more randomized heads with full control over which attributes are randomized.

```bash
# Generate 20 natural-pose heads + metadata JSON
loomis-head random \
  --count 20 \
  --mode natural \
  --seed 42 \
  --background "#FFFFFF" \
  -o "dataset/head_{index:03d}.png" \
  --metadata-file dataset/metadata.json

# Uniform 3D orientation mode (all angles, including upside-down)
loomis-head random --mode uniform --seed 7 -o uniform_head.png --json-metadata

# Randomize only rotation (lock anatomical proportions)
loomis-head random \
  --no-randomize-side-cut \
  --no-randomize-face-age \
  --no-randomize-chin-width \
  --seed 99 \
  -o pose_only.png

# Disable arrow and side crosshairs
loomis-head random --no-arrow --no-side-cross -o minimal.png
```

### `loomis-head sheet`

Generate a multi-head study sheet in PNG, PDF, WebP, SVG, etc.

```bash
# Default 4x3 aligned study sheet (non-overlapping)
loomis-head sheet -o study_sheet.png

# Interlaced/staggered rows with proportional spacing (15% of cell size)
loomis-head sheet \
  --columns 5 \
  --heads-per-column 4 \
  --staggered \
  --stagger-offset 0.5 \
  --fit-mode uniform \
  --spacing-ratio 0.15 \
  --head-scale 1.0 \
  --width 2400 \
  --height 1800 \
  --margin 40 \
  --background "#FFFFFF" \
  --front-color "#0F172A" \
  --back-color "#64748B" \
  --front-width 4.0 \
  --back-width 2.0 \
  --front-opacity 1.0 \
  --back-opacity 0.45 \
  --seed 42 \
  -o staggered_sheet.png

# Printable PDF study sheet at 300 DPI
loomis-head sheet --columns 4 --heads-per-column 5 --dpi 300 --width 2480 --height 3508 -o a4_study.pdf

# Pure SVG study sheet (no ImageMagick required)
loomis-head sheet --columns 3 --heads-per-column 3 --staggered --format svg -o sheet.svg
```

### `loomis-head pose`

Inspect, convert, or sample head orientations as JSON.

```bash
# Convert Euler angles to quaternion
loomis-head pose --yaw 45 --pitch -15 --roll 10

# Convert quaternion to Euler angles
loomis-head pose --quaternion 0.9239 0.0 0.3827 0.0

# Sample a random natural or uniform pose
loomis-head pose --random --mode natural --seed 42
loomis-head pose --random --mode uniform --seed 42
```
