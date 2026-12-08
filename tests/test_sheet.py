"""Tests for StudySheet layout, non-overlapping bounds, Wand export, and SVG output."""

import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from loomis_head import (
    LoomisHead,
    StudySheet,
    compute_sheet_layout,
    save_study_sheet,
    study_sheet_to_pdf_blob,
    study_sheet_to_png_blob,
)
from tests.test_renderer import _fake_wand_modules


def _geom_bbox(slot) -> tuple[float, float, float, float]:
    geom = slot.build_geometry(samples=64)
    xs: list[float] = []
    ys: list[float] = []
    for group in (geom.front_polylines, geom.back_polylines, geom.arrow_polylines):
        for poly in group:
            for pt in poly:
                xs.append(pt.x)
                ys.append(pt.y)
    return min(xs), min(ys), max(xs), max(ys)


class TestStudySheet(unittest.TestCase):
    def test_aligned_grid_heads_never_overlap_or_clip(self) -> None:
        heads = [
            LoomisHead.random_uniform(seed=100 + i, chin_width=1.5)
            for i in range(12)
        ]
        layout = compute_sheet_layout(
            heads,
            width=1200,
            height=900,
            columns=4,
            heads_per_column=3,
            staggered=False,
            spacing=(30.0, 25.0),
            margin=40.0,
        )
        self.assertEqual(layout.columns, 4)
        self.assertEqual(layout.rows, 3)
        self.assertEqual(len(layout.slots), 12)

        boxes = [_geom_bbox(slot) for slot in layout.slots]
        for slot, (x0, y0, x1, y1) in zip(layout.slots, boxes):
            cell_left = slot.center_x - slot.cell_width * 0.5
            cell_right = slot.center_x + slot.cell_width * 0.5
            cell_top = slot.center_y - slot.cell_height * 0.5
            cell_bottom = slot.center_y + slot.cell_height * 0.5
            self.assertGreaterEqual(x0, cell_left - 1e-6)
            self.assertLessEqual(x1, cell_right + 1e-6)
            self.assertGreaterEqual(y0, cell_top - 1e-6)
            self.assertLessEqual(y1, cell_bottom + 1e-6)

        # Pairwise non-overlapping check
        for i in range(len(boxes)):
            ax0, ay0, ax1, ay1 = boxes[i]
            for j in range(i + 1, len(boxes)):
                bx0, by0, bx1, by1 = boxes[j]
                separated = (ax1 < bx0) or (bx1 < ax0) or (ay1 < by0) or (by1 < ay0)
                self.assertTrue(separated, f"Heads {i} and {j} overlapped: {boxes[i]} vs {boxes[j]}")

    def test_staggered_grid_shifts_odd_rows_and_stays_inside_margins(self) -> None:
        sheet = StudySheet(
            columns=4,
            heads_per_column=4,
            width=1600,
            height=1200,
            staggered=True,
            stagger_offset=0.5,
            spacing=32.0,
            margin=48.0,
            seed=42,
        )
        slots = sheet.layout.slots
        self.assertEqual(len(slots), 16)
        row0_x = slots[0].center_x
        row1_x = slots[4].center_x
        expected_shift = 0.5 * (sheet.layout.cell_width + sheet.layout.spacing_x)
        self.assertAlmostEqual(row1_x - row0_x, expected_shift, places=5)

        for slot in slots:
            x0, y0, x1, y1 = _geom_bbox(slot)
            self.assertGreaterEqual(x0, 48.0 - 1e-6)
            self.assertLessEqual(x1, 1600.0 - 48.0 + 1e-6)
            self.assertGreaterEqual(y0, 48.0 - 1e-6)
            self.assertLessEqual(y1, 1200.0 - 48.0 + 1e-6)

    def test_validation_errors(self) -> None:
        with self.assertRaises(ValueError):
            StudySheet(rows=2, heads_per_column=3)
        with self.assertRaises(ValueError):
            StudySheet(columns=10, width=200, height=200, spacing=50, margin=40)
        with self.assertRaises(ValueError):
            StudySheet(heads=[])

    def test_wand_png_pdf_and_svg_outputs(self) -> None:
        sheet = StudySheet(
            columns=3,
            heads_per_column=2,
            width=1000,
            height=700,
            staggered=True,
            seed=7,
            dpi=300,
            show_cells=True,
            front_stroke_color="#111111",
            back_stroke_color="#777777",
            front_opacity=0.95,
            back_opacity=0.4,
        )
        svg = sheet.to_svg()
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        rects = root.findall(".//{http://www.w3.org/2000/svg}rect")
        # 1 background rect + 6 cell rects
        self.assertEqual(len(rects), 7)

        with patch.dict(sys.modules, _fake_wand_modules()):
            png_blob = study_sheet_to_png_blob(columns=2, heads_per_column=2, seed=1)
            self.assertTrue(png_blob.startswith(b"FAKE_BLOB:png:"))

            pdf_blob = study_sheet_to_pdf_blob(columns=2, heads_per_column=2, seed=1, dpi=300)
            self.assertTrue(pdf_blob.startswith(b"FAKE_BLOB:pdf:"))

            with tempfile.TemporaryDirectory() as tmp:
                out_pdf = Path(tmp) / "sheet.pdf"
                saved = save_study_sheet(out_pdf, columns=2, heads_per_column=2, seed=5)
                self.assertEqual(saved, out_pdf)
                self.assertTrue(out_pdf.exists())


if __name__ == "__main__":
    unittest.main()
