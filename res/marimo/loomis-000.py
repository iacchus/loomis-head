import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _():
    from loomis_head import LoomisHead, RenderStyle, StudySheet

    return LoomisHead, RenderStyle, StudySheet


@app.cell
def _(LoomisHead):
    # Pose específica (yaw, pitch, roll em graus)
    head = LoomisHead.from_euler(yaw=30.0, pitch=15.0, roll=-5.0)
    head.save("cabeca.png", width=800, height=800, background="white")

    # Pose aleatória natural (padrão) ou uniforme 3D, com seed
    head_nat = LoomisHead.random_natural()
    head_uni = LoomisHead.random_uniform()

    # Obter blob PNG ou Image do Wand
    _png_bytes = head_nat.to_png_blob(width=512, height=512)
    img = head_nat.render(width=512, height=512, background="transparent")
    return (img,)


@app.cell
def _(img, mo):
    mo.image(img.make_blob(format="png"))


@app.cell
def _(mo):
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
    return (
        chin_width_slider,
        face_age_slider,
        pitch_slider,
        roll_slider,
        show_arrow_cb,
        show_face_cb,
        show_side_cross_cb,
        show_side_rims_cb,
        show_silhouette_cb,
        side_cut_slider,
        yaw_slider,
    )


@app.cell
def _(
    LoomisHead,
    RenderStyle,
    chin_width_slider,
    face_age_slider,
    mo,
    pitch_slider,
    roll_slider,
    show_arrow_cb,
    show_face_cb,
    show_side_cross_cb,
    show_side_rims_cb,
    show_silhouette_cb,
    side_cut_slider,
    yaw_slider,
):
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


@app.cell
def _(mo):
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
    return (
        mode_dropdown,
        rand_chin_width_cb,
        rand_face_age_cb,
        rand_side_cut_cb,
        seed_input,
    )


@app.cell
def _(
    StudySheet,
    mo,
    mode_dropdown,
    rand_chin_width_cb,
    rand_face_age_cb,
    rand_side_cut_cb,
    seed_input,
):
    example_sheet = StudySheet(
        columns=4,
        heads_per_column=2,
        width=1120,
        height=560,
        fit_mode="fit",
        spacing_ratio=0.12,
        margin=20,
        background="#F8FAFC",
        mode=mode_dropdown.value,
        seed=int(seed_input.value),
        random_kwargs={
            "randomize_side_cut": rand_side_cut_cb.value,
            "randomize_face_age": rand_face_age_cb.value,
            "randomize_chin_width": rand_chin_width_cb.value,
        },
        stroke_color="#1E293B",
        front_stroke_width=3.0,
        back_stroke_width=1.8,
        back_opacity=0.5,
    )

    sheet_heads = [slot.head.euler(degrees=True) for slot in example_sheet.layout.slots]

    mo.vstack(
        [
            mo.image(src=example_sheet.to_png_blob()),
            mo.md(
                "Ângulos (yaw, pitch, roll): "
                + ", ".join(f"`({y:.1f}°, {p:.1f}°, {r:.1f}°)`" for y, p, r in sheet_heads)
            ),
        ]
    )


@app.cell
def _(LoomisHead, mo, seed_input):
    svg_head = LoomisHead.random_natural(seed=int(seed_input.value))
    svg_markup = svg_head.to_svg(
        width=420,
        height=420,
        background="white",
        stroke_color="#6A54E7",
    )
    mo.Html(svg_markup)


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
