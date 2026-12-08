"""Tests for geometry helpers and the LoomisHead model."""

import unittest
import xml.etree.ElementTree as ET

from loomis_head import LoomisHead, Quaternion, Vec3
from loomis_head.geometry import clip_to_side_band, split_by_plane_facing, split_front_back


class TestGeometryHelpers(unittest.TestCase):
    def test_split_front_back_crossing_zero(self) -> None:
        pts = [Vec3(0.0, 0.0, 1.0), Vec3(2.0, 0.0, -1.0)]
        front, back = split_front_back(pts)
        self.assertEqual(len(front), 1)
        self.assertEqual(len(back), 1)
        self.assertAlmostEqual(front[0][-1].x, 1.0, places=6)
        self.assertAlmostEqual(front[0][-1].z, 0.0, places=6)
        self.assertAlmostEqual(back[0][0].x, 1.0, places=6)

    def test_clip_to_side_band(self) -> None:
        pts = [Vec3(-2.0, 0.0, 0.0), Vec3(2.0, 0.0, 0.0)]
        clipped = clip_to_side_band(pts, 0.5)
        self.assertEqual(len(clipped), 1)
        self.assertAlmostEqual(clipped[0][0].x, -0.5, places=6)
        self.assertAlmostEqual(clipped[0][1].x, 0.5, places=6)

    def test_split_by_plane_facing(self) -> None:
        pts = [Vec3(0.0, 0.0, -1.0), Vec3(1.0, 0.0, -1.0)]
        front, back = split_by_plane_facing(pts, Vec3(0.0, 0.0, 1.0))
        self.assertEqual(len(front), 1)
        self.assertEqual(len(back), 0)

        front2, back2 = split_by_plane_facing(pts, Vec3(0.0, 0.0, -1.0))
        self.assertEqual(len(front2), 0)
        self.assertEqual(len(back2), 1)


class TestLoomisHead(unittest.TestCase):
    def test_defaults_and_clamping(self) -> None:
        head = LoomisHead(side_cut=99.0, face_age=-5.0, chin_width=10.0, scale=0.001)
        self.assertEqual(head.side_cut, 1.0)
        self.assertEqual(head.face_age, 0.0)
        self.assertEqual(head.chin_width, 1.5)
        self.assertEqual(head.scale, 0.05)

    def test_mutually_exclusive_orientation_raises(self) -> None:
        with self.assertRaises(ValueError):
            LoomisHead(yaw=10.0, quaternion=Quaternion.identity())

    def test_dict_roundtrip(self) -> None:
        head = LoomisHead.from_euler(
            yaw=25.0,
            pitch=-10.0,
            roll=5.0,
            side_cut=0.72,
            face_age=0.45,
            chin_width=0.85,
            scale=0.9,
            position=(300.0, 250.0),
            show_arrow=False,
        )
        data = head.to_dict()
        restored = LoomisHead.from_dict(data)
        self.assertAlmostEqual(restored.side_cut, 0.72, places=6)
        self.assertAlmostEqual(restored.face_age, 0.45, places=6)
        self.assertAlmostEqual(restored.chin_width, 0.85, places=6)
        self.assertAlmostEqual(restored.scale, 0.9, places=6)
        self.assertEqual(restored.position, (300.0, 250.0))
        self.assertFalse(restored.show_arrow)
        ry, rp, rr = restored.euler(degrees=True)
        self.assertAlmostEqual(ry, 25.0, places=4)
        self.assertAlmostEqual(rp, -10.0, places=4)
        self.assertAlmostEqual(rr, 5.0, places=4)

    def test_build_geometry_and_svg(self) -> None:
        head = LoomisHead.from_euler(yaw=30.0, pitch=15.0)
        geom = head.build_geometry(600, 600, samples=64)
        self.assertGreater(len(geom.front_polylines), 0)
        self.assertGreater(len(geom.back_polylines), 0)
        self.assertEqual(len(geom.arrow_polylines), 3)

        svg = head.to_svg(600, 600, background="white")
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        paths = root.findall(".//{http://www.w3.org/2000/svg}path")
        self.assertEqual(len(paths), 2)

    def test_disabled_guides(self) -> None:
        head = LoomisHead(
            show_face=False,
            show_arrow=False,
            show_silhouette=False,
            show_side_rims=False,
            show_side_cross=False,
            side_cut=1.0,
        )
        geom = head.build_geometry(400, 400, samples=32)
        self.assertEqual(geom.arrow_polylines, [])
        self.assertGreater(len(geom.front_polylines), 0)


if __name__ == "__main__":
    unittest.main()
