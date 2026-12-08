"""Tests for the Click CLI."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from click.testing import CliRunner

from loomis_head.cli import main
from tests.test_renderer import _fake_wand_modules


class TestCLI(unittest.TestCase):
    def setUp(self) -> None:
        self.runner = CliRunner()

    def test_help_and_pose_command(self) -> None:
        res = self.runner.invoke(main, ["--help"])
        self.assertEqual(res.exit_code, 0)
        self.assertIn("render", res.output)
        self.assertIn("random", res.output)
        self.assertIn("pose", res.output)

        pose_res = self.runner.invoke(main, ["pose", "--yaw", "30", "--pitch", "15"])
        self.assertEqual(pose_res.exit_code, 0)
        payload = json.loads(pose_res.output)
        self.assertAlmostEqual(payload["euler_deg"]["yaw"], 30.0, places=4)
        self.assertAlmostEqual(payload["euler_deg"]["pitch"], 15.0, places=4)

        rand_pose = self.runner.invoke(main, ["pose", "--random", "--mode", "uniform", "--seed", "42"])
        self.assertEqual(rand_pose.exit_code, 0)
        self.assertIn("quaternion", rand_pose.output)

    def test_render_svg_to_file_and_stdout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_svg = Path(tmp) / "head.svg"
            res = self.runner.invoke(
                main,
                ["render", "--yaw", "20", "--pitch", "10", "--format", "svg", "-o", str(out_svg)],
            )
            self.assertEqual(res.exit_code, 0, res.output)
            self.assertTrue(out_svg.exists())
            self.assertIn("<svg", out_svg.read_text(encoding="utf-8"))

        stdout_res = self.runner.invoke(
            main,
            ["render", "--yaw", "20", "--format", "svg", "-o", "-"],
        )
        self.assertEqual(stdout_res.exit_code, 0)
        self.assertIn("<svg", stdout_res.output)

    def test_render_and_random_batch_with_mocked_wand(self) -> None:
        with patch.dict(sys.modules, _fake_wand_modules()):
            with tempfile.TemporaryDirectory() as tmp:
                out_png = Path(tmp) / "head.png"
                res = self.runner.invoke(
                    main,
                    [
                        "render",
                        "--random",
                        "--mode",
                        "natural",
                        "--seed",
                        "11",
                        "--no-randomize-side-cut",
                        "--side-cut",
                        "0.66",
                        "--json-metadata",
                        "-o",
                        str(out_png),
                    ],
                )
                self.assertEqual(res.exit_code, 0, res.output)
                self.assertTrue(out_png.exists())
                meta = json.loads(res.output)
                self.assertAlmostEqual(meta["side_cut"], 0.66, places=6)

                pattern = str(Path(tmp) / "batch" / "h_{index:03d}.png")
                meta_file = Path(tmp) / "batch" / "meta.json"
                batch_res = self.runner.invoke(
                    main,
                    [
                        "random",
                        "--count",
                        "3",
                        "--mode",
                        "uniform",
                        "--seed",
                        "77",
                        "-o",
                        pattern,
                        "--metadata-file",
                        str(meta_file),
                    ],
                )
                self.assertEqual(batch_res.exit_code, 0, batch_res.output)
                for idx in (1, 2, 3):
                    self.assertTrue((Path(tmp) / "batch" / f"h_{idx:03d}.png").exists())
                records = json.loads(meta_file.read_text(encoding="utf-8"))
                self.assertEqual(len(records), 3)

                out_sheet_png = Path(tmp) / "sheet.png"
                out_sheet_meta = Path(tmp) / "sheet_meta.json"
                sheet_res = self.runner.invoke(
                    main,
                    [
                        "sheet",
                        "--columns",
                        "3",
                        "--heads-per-column",
                        "2",
                        "--staggered",
                        "--spacing",
                        "24",
                        "--fit-mode",
                        "uniform",
                        "--width",
                        "900",
                        "--height",
                        "600",
                        "--seed",
                        "42",
                        "--metadata-file",
                        str(out_sheet_meta),
                        "-o",
                        str(out_sheet_png),
                    ],
                )
                self.assertEqual(sheet_res.exit_code, 0, sheet_res.output)
                self.assertTrue(out_sheet_png.exists())
                sheet_meta = json.loads(out_sheet_meta.read_text(encoding="utf-8"))
                self.assertTrue(sheet_meta["staggered"])
                self.assertEqual(sheet_meta["columns"], 3)
                self.assertEqual(sheet_meta["heads_per_column"], 2)
                self.assertEqual(len(sheet_meta["slots"]), 6)

    def test_sheet_svg_stdout(self) -> None:
        res = self.runner.invoke(
            main,
            [
                "sheet",
                "--columns",
                "2",
                "--heads-per-column",
                "2",
                "--spacing-ratio",
                "0.2",
                "--format",
                "svg",
                "-o",
                "-",
            ],
        )
        self.assertEqual(res.exit_code, 0, res.output)
        self.assertIn("<svg", res.output)


if __name__ == "__main__":
    unittest.main()
