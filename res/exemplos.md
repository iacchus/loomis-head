Aqui estão exemplos completos e prontos para colar em células de um notebook **marimo** (sem colisão de nomes de variáveis entre células).

> **Observação:** Os exemplos com `to_png_blob()` / `render()` / `draw_on()` usam **Wand** e exigem o **ImageMagick** (`libMagickWand`) instalado no sistema (ex.: `sudo pacman -S imagemagick`). A última célula mostra uma alternativa em SVG puro com `to_svg()`, que funciona mesmo sem ImageMagick.

---

### Célula 1 — Imports

```python
import marimo as mo
from loomis_head import LoomisHead, RenderStyle
```

---

### Célula 2 — Controles interativos (sliders e opções)

```python
yaw_slider = mo.ui.slider(-180, 180, step=1, value=30, label="Yaw (°)")
pitch_slider = mo.ui.slider(-90, 90, step=1, value=15, label="Pitch (°)")
roll_slider = mo.ui.slider(-90, 90, step=1, value=-5, label="Roll (°)")

side_cut_slider = mo.ui.slider(0.05, 1.0, step=0.01, value=0.66, label="Side cut")
face_age_slider = mo.ui.slider(0.0, 1.0, step=0.05, value=0.75, label="Face age")
chin_width_slider = mo.ui.slider(0.0, 1.5, step=0.05, value=1.0, label="Chin width")

show_face_cb = mo.ui.checkbox(value=True, label="Face")
show_arrow_cb = mo.ui.checkbox(value=True, label="Arrow")
show_silhouette_cb = mo.ui.checkbox(value=True, label="Silhouette")
show_side_rims_cb = mo.ui.checkbox(value=True, label="Side rims")
show_side_cross_cb = mo.ui.checkbox(value=True, label="Side cross")

mo.vstack(
    [
        mo.hstack([yaw_slider, pitch_slider, roll_slider]),
        mo.hstack([side_cut_slider, face_age_slider, chin_width_slider]),
        mo.hstack(
            [
                show_face_cb,
                show_arrow_cb,
                show_silhouette_cb,
                show_side_rims_cb,
                show_side_cross_cb,
            ]
        ),
    ]
)
```

---

### Célula 3 — Renderização reativa com Wand (`to_png_blob`)

```python
interactive_head = LoomisHead.from_euler(
    yaw=yaw_slider.value,
    pitch=pitch_slider.value,
    roll=roll_slider.value,
    side_cut=side_cut_slider.value,
    face_age=face_age_slider.value,
    chin_width=chin_width_slider.value,
    show_face=show_face_cb.value,
    show_arrow=show_arrow_cb.value,
    show_silhouette=show_silhouette_cb.value,
    show_side_rims=show_side_rims_cb.value,
    show_side_cross=show_side_cross_cb.value,
)

interactive_style = RenderStyle(
    front_stroke_color="#4F46E5",
    back_stroke_color="#6366F1",
    arrow_color="#EC4899",
    front_stroke_width=4.0,
    back_stroke_width=2.0,
    back_opacity=0.55,
    dash_back=(6.0, 6.0),
)

png_bytes = interactive_head.to_png_blob(
    width=512,
    height=512,
    background="white",
    style=interactive_style,
)

mo.hstack(
    [
        mo.image(src=png_bytes, width=420),
        mo.json(interactive_head.to_dict()),
    ],
    align="center",
)
```

---

### Célula 4 — Controles do gerador aleatório (`natural` vs `uniform`)

```python
mode_dropdown = mo.ui.dropdown(
    options=["natural", "uniform"],
    value="natural",
    label="Modo de rotação",
)
seed_input = mo.ui.number(start=0, stop=999999, step=1, value=42, label="Seed")
rand_side_cut_cb = mo.ui.checkbox(value=True, label="Randomizar side_cut")
rand_face_age_cb = mo.ui.checkbox(value=True, label="Randomizar face_age")
rand_chin_width_cb = mo.ui.checkbox(value=True, label="Randomizar chin_width")

mo.hstack(
    [
        mode_dropdown,
        seed_input,
        rand_side_cut_cb,
        rand_face_age_cb,
        rand_chin_width_cb,
    ]
)
```

---

### Célula 5 — Folha de estudos com várias cabeças numa única `wand.image.Image` (`draw_on`)

```python
from wand.color import Color
from wand.image import Image

cols, rows = 4, 2
cell_size = 280
sheet_w, sheet_h = cols * cell_size, rows * cell_size

with Image(width=sheet_w, height=sheet_h, background=Color("#F8FAFC")) as sheet:
    sheet_heads = []
    for idx in range(cols * rows):
        col = idx % cols
        row = idx // cols
        cx = (col + 0.5) * cell_size
        cy = (row + 0.5) * cell_size

        h = LoomisHead.random(
            mode=mode_dropdown.value,
            seed=int(seed_input.value) + idx,
            randomize_side_cut=rand_side_cut_cb.value,
            randomize_face_age=rand_face_age_cb.value,
            randomize_chin_width=rand_chin_width_cb.value,
            scale=0.85,
            position=(cx, cy),
        )
        h.draw_on(
            sheet,
            stroke_color="#1E293B",
            front_stroke_width=3.0,
            back_stroke_width=1.8,
            back_opacity=0.5,
        )
        sheet_heads.append(h.euler(degrees=True))

    sheet_blob = bytes(sheet.make_blob(format="png"))

mo.vstack(
    [
        mo.image(src=sheet_blob),
        mo.md(
            "Ângulos (yaw, pitch, roll): "
            + ", ".join(f"`({y:.1f}°, {p:.1f}°, {r:.1f}°)`" for y, p, r in sheet_heads)
        ),
    ]
)
```

---

### Célula 6 — Alternativa em SVG puro (funciona mesmo sem ImageMagick)

```python
svg_head = LoomisHead.random_natural(seed=int(seed_input.value))
svg_markup = svg_head.to_svg(
    width=420,
    height=420,
    background="white",
    stroke_color="#6A54E7",
)
mo.Html(svg_markup)
```
