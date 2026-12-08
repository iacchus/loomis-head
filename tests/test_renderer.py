"""Tests for Wand rendering integration (mocked and optional live ImageMagick)."""

from __future__ import annotations

import sys
import tempfile
import types
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from loomis_head import LoomisHead, RenderStyle


class _FakeColor:
    def __init__(self, spec: str) -> None:
        self.spec = spec


class _FakeImage:
    def __init__(self, width: int = 800, height: int = 800, background: Any = None) -> None:
        self.width = width
        self.height = height
        self.background = background
        self.closed = False
        self.draw_records: list[dict[str, Any]] = []
        self.saved_paths: list[str] = []
        self.converted_formats: list[str] = []

    def __enter__(self) -> _FakeImage:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def close(self) -> None:
        self.closed = True

    def make_blob(self, format: str = "png") -> bytes:
        return f"FAKE_BLOB:{format}:{self.width}x{self.height}:{len(self.draw_records)}".encode("ascii")

    def convert(self, fmt: str) -> _FakeImage:
        self.converted_formats.append(fmt)
        return self

    def save(self, filename: str) -> None:
        self.saved_paths.append(filename)
        Path(filename).write_bytes(self.make_blob("png"))


class _FakeDrawing:
    def __init__(self) -> None:
        self.stroke_color: Any = None
        self.fill_color: Any = None
        self.stroke_width: float = 1.0
        self.stroke_opacity: float = 1.0
        self.stroke_dash_array: list[float] | None = None
        self.stroke_antialias: bool = True
        self.stroke_line_cap: str = "butt"
        self.stroke_line_join: str = "miter"
        self._stack: list[dict[str, Any]] = []
        self.polylines: list[dict[str, Any]] = []

    def __enter__(self) -> _FakeDrawing:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        return None

    def push(self) -> None:
        self._stack.append(
            {
                "stroke_color": self.stroke_color,
                "fill_color": self.fill_color,
                "stroke_width": self.stroke_width,
                "stroke_opacity": self.stroke_opacity,
                "stroke_dash_array": self.stroke_dash_array,
            }
        )

    def pop(self) -> None:
        state = self._stack.pop()
        self.stroke_color = state["stroke_color"]
        self.fill_color = state["fill_color"]
        self.stroke_width = state["stroke_width"]
        self.stroke_opacity = state["stroke_opacity"]
        self.stroke_dash_array = state["stroke_dash_array"]

    def polyline(self, points: list[tuple[float, float]]) -> None:
        self.polylines.append(
            {
                "points": list(points),
                "color": getattr(self.stroke_color, "spec", None),
                "width": self.stroke_width,
                "opacity": self.stroke_opacity,
                "dash": list(self.stroke_dash_array) if self.stroke_dash_array else [],
            }
        )

    def draw(self, image: _FakeImage) -> None:
        image.draw_records.extend(self.polylines)


def _fake_wand_modules() -> dict[str, Any]:
    wand_pkg = types.ModuleType("wand")
    wand_color = types.ModuleType("wand.color")
    wand_drawing = types.ModuleType("wand.drawing")
    wand_image = types.ModuleType("wand.image")
    wand_color.Color = _FakeColor  # type: ignore[attr-defined]
    wand_drawing.Drawing = _FakeDrawing  # type: ignore[attr-defined]
    wand_image.Image = _FakeImage  # type: ignore[attr-defined]
    return {
        "wand": wand_pkg,
        "wand.color": wand_color,
        "wand.drawing": wand_drawing,
        "wand.image": wand_image,
    }


def _live_wand_available() -> bool:
    try:
        from wand.image import Image  # noqa: F401
        return True
    except ImportError:
        return False


class TestRendererMocked(unittest.TestCase):
    def test_render_draw_blob_and_save(self) -> None:
        head = LoomisHead.from_euler(yaw=30.0, pitch=15.0)
        style = RenderStyle(
            front_stroke_color="#111111",
            back_stroke_color="#888888",
            arrow_color="#FF0000",
            front_stroke_width=5.0,
            back_stroke_width=2.0,
            back_opacity=0.5,
            dash_back=(4.0, 5.0),
        )

        with patch.dict(sys.modules, _fake_wand_modules()):
            img = head.render(width=500, height=400, background="white", style=style)
            self.assertEqual((img.width, img.height), (500, 400))
            self.assertGreater(len(img.draw_records), 0)
            front_recs = [r for r in img.draw_records if r["color"] == "#111111"]
            back_recs = [r for r in img.draw_records if r["color"] == "#888888"]
            arrow_recs = [r for r in img.draw_records if r["color"] == "#FF0000"]
            self.assertGreater(len(front_recs), 0)
            self.assertGreater(len(back_recs), 0)
            self.assertEqual(len(arrow_recs), 3)
            self.assertEqual(front_recs[0]["dash"], [])
            self.assertEqual(back_recs[0]["dash"], [4.0, 5.0])

            # Draw onto existing image
            canvas = _FakeImage(width=1000, height=600)
            head.draw_on(canvas, stroke_color="#00AA00")
            self.assertGreater(len(canvas.draw_records), 0)

            # Blob output
            png_blob = head.to_png_blob(width=320, height=240)
            self.assertTrue(png_blob.startswith(b"FAKE_BLOB:png:320x240:"))

            # File save
            with tempfile.TemporaryDirectory() as tmp:
                out_file = Path(tmp) / "nested" / "out.webp"
                saved = head.save(out_file, image_format="webp", width=300, height=300)
                self.assertEqual(saved, out_file)
                self.assertTrue(out_file.exists())


class TestRendererLive(unittest.TestCase):
    @unittest.skipUnless(_live_wand_available(), "ImageMagick shared library not installed")
    def test_live_wand_png_blob(self) -> None:
        head = LoomisHead.from_euler(yaw=35.0, pitch=10.0)
        blob = head.to_png_blob(width=256, height=256, background="white")
        self.assertTrue(blob.startswith(b"\x89PNG\r\n\x1a\n"))


if __name__ == "__main__":
    unittest.main()
