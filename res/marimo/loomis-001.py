import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import random
    import marimo as mo
    from loomis_head import StudySheet, RenderStyle

    return RenderStyle, StudySheet, mo, random


@app.cell
def _(mo, random):
    sheet_cols = mo.ui.slider(1, 8, step=1, value=5, label="Colunas")
    sheet_rows = mo.ui.slider(1, 8, step=1, value=3, label="Cabeças por coluna")
    sheet_staggered = mo.ui.checkbox(value=True, label="Linhas entrelaçadas (staggered)")
    sheet_fit_mode = mo.ui.dropdown(["uniform", "fit"], value="uniform", label="Escala")
    sheet_spacing_ratio = mo.ui.slider(
        0.0, 0.8, step=0.02, value=0.10, label="Proporção espaço / cabeça"
    )
    sheet_head_scale = mo.ui.slider(
        0.5, 1.3, step=0.05, value=1.0, label="Preenchimento na célula"
    )
    sheet_margin = mo.ui.slider(0, 100, step=4, value=16, label="Margem (px)")
    sheet_w = mo.ui.number(start=400, stop=4000, step=100, value=1400, label="Width (px)")
    sheet_h = mo.ui.number(start=400, stop=4000, step=100, value=1050, label="Height (px)")
    sheet_mode = mo.ui.dropdown(["natural", "uniform"], value="natural", label="Modo")
    reroll_seed_btn = mo.ui.button(
        value=42,
        on_click=lambda _: random.randint(0, 999_999),
        label="Randomizar seed",
    )
    return (
        reroll_seed_btn,
        sheet_cols,
        sheet_fit_mode,
        sheet_h,
        sheet_head_scale,
        sheet_margin,
        sheet_mode,
        sheet_rows,
        sheet_spacing_ratio,
        sheet_staggered,
        sheet_w,
    )


@app.cell
def _(mo):
    front_color_in = mo.ui.text(value="#1E293B", label="Cor frente")
    back_color_in = mo.ui.text(value="#64748B", label="Cor trás")
    front_w_in = mo.ui.slider(1.0, 10.0, step=0.5, value=3.5, label="Espessura frente")
    back_w_in = mo.ui.slider(0.5, 8.0, step=0.5, value=2.0, label="Espessura trás")
    front_op_in = mo.ui.slider(0.1, 1.0, step=0.05, value=1.0, label="Opacidade frente")
    back_op_in = mo.ui.slider(0.0, 1.0, step=0.05, value=0.45, label="Opacidade trás")
    return (
        back_color_in,
        back_op_in,
        back_w_in,
        front_color_in,
        front_op_in,
        front_w_in,
    )


@app.cell
def _(
    back_color_in,
    back_op_in,
    back_w_in,
    front_color_in,
    front_op_in,
    front_w_in,
    mo,
    reroll_seed_btn,
    sheet_cols,
    sheet_fit_mode,
    sheet_h,
    sheet_head_scale,
    sheet_margin,
    sheet_mode,
    sheet_rows,
    sheet_spacing_ratio,
    sheet_staggered,
    sheet_w,
):
    mo.vstack(
        [
            mo.hstack([sheet_cols, sheet_rows, sheet_staggered, sheet_fit_mode]),
            mo.hstack([sheet_spacing_ratio, sheet_head_scale, sheet_margin]),
            mo.hstack([sheet_w, sheet_h, sheet_mode, reroll_seed_btn]),
            mo.hstack([front_color_in, back_color_in, front_w_in, back_w_in, front_op_in, back_op_in]),
            mo.md(f"**Seed atual:** `{int(reroll_seed_btn.value)}`"),
        ]
    )


@app.cell
def _(
    RenderStyle,
    StudySheet,
    back_color_in,
    back_op_in,
    back_w_in,
    front_color_in,
    front_op_in,
    front_w_in,
    reroll_seed_btn,
    sheet_cols,
    sheet_fit_mode,
    sheet_h,
    sheet_head_scale,
    sheet_margin,
    sheet_mode,
    sheet_rows,
    sheet_spacing_ratio,
    sheet_staggered,
    sheet_w,
):
    study_sheet = StudySheet(
        columns=sheet_cols.value,
        heads_per_column=sheet_rows.value,
        staggered=sheet_staggered.value,
        fit_mode=sheet_fit_mode.value,
        spacing_ratio=sheet_spacing_ratio.value,
        head_scale=sheet_head_scale.value,
        margin=sheet_margin.value,
        width=int(sheet_w.value),
        height=int(sheet_h.value),
        mode=sheet_mode.value,
        seed=int(reroll_seed_btn.value),
        background="#FFFFFF",
        style=RenderStyle(
            front_stroke_color=front_color_in.value,
            back_stroke_color=back_color_in.value,
            arrow_color="#E11D48",
            front_stroke_width=front_w_in.value,
            back_stroke_width=back_w_in.value,
            front_opacity=front_op_in.value,
            back_opacity=back_op_in.value,
        ),
    )
    return (study_sheet,)


@app.cell
def _(mo, study_sheet):
    mo.image(src=study_sheet.to_png_blob())


@app.cell
def _(mo, study_sheet):
    mo.download(
        data=study_sheet.to_pdf_blob(),
        filename="loomis_study_sheet.pdf",
        mimetype="application/pdf",
        label="Baixar folha de estudos em PDF",
    )


if __name__ == "__main__":
    app.run()
