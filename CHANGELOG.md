# Changelog

## 0.1.0

- Initial release of `loomis-head`.
- Implemented 3D Loomis head construction model (`LoomisHead`) with Euler and quaternion orientation support.
- Added separate `natural` and `uniform` 3D rotation randomizers with seed support and selective attribute randomization (`RandomConfig`, `create_random_head`).
- Added Wand rendering backend (`render_head`, `draw_head`, `to_blob`, `to_png_blob`, `save_head`, `RenderStyle`) plus pure-Python SVG export (`to_svg`).
- Added Click CLI (`loomis-head render`, `loomis-head random`, `loomis-head sheet`, `loomis-head pose`).
- Added `StudySheet` for multi-head PNG/PDF/SVG study sheets with aligned or staggered rows, configurable heads per column, spacing, margins, and non-overlapping cell scaling.
