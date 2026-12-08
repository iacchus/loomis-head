"""Tests for 3D vector and quaternion math primitives."""

import math
import unittest

from loomis_head.math3d import Quaternion, Vec2, Vec3, linspace


class TestVectors(unittest.TestCase):
    def test_vec2_operations(self) -> None:
        a = Vec2(3.0, 4.0)
        b = Vec2(1.0, -2.0)
        self.assertEqual(a + b, Vec2(4.0, 2.0))
        self.assertEqual(a - b, Vec2(2.0, 6.0))
        self.assertEqual(a * 2.0, Vec2(6.0, 8.0))
        self.assertEqual(2.0 * a, Vec2(6.0, 8.0))
        self.assertEqual(a / 2.0, Vec2(1.5, 2.0))
        self.assertEqual(-b, Vec2(-1.0, 2.0))
        self.assertAlmostEqual(a.magnitude(), 5.0)
        self.assertEqual(a.as_tuple(), (3.0, 4.0))

    def test_vec3_operations(self) -> None:
        x = Vec3(1.0, 0.0, 0.0)
        y = Vec3(0.0, 1.0, 0.0)
        z = x.cross(y)
        self.assertEqual(z, Vec3(0.0, 0.0, 1.0))
        self.assertAlmostEqual(x.dot(y), 0.0)
        self.assertAlmostEqual(Vec3(0.0, 3.0, 4.0).normalized().magnitude(), 1.0)
        self.assertEqual(Vec3(0.0, 0.0, 0.0).normalized(), Vec3(0.0, 0.0, 0.0))
        self.assertEqual(Vec3(0.0, 0.0, 0.0).lerp(Vec3(2.0, 4.0, 6.0), 0.25), Vec3(0.5, 1.0, 1.5))


class TestQuaternion(unittest.TestCase):
    def test_identity_and_euler_roundtrip(self) -> None:
        q = Quaternion.identity()
        self.assertEqual(q.rotate(Vec3(1.0, 2.0, 3.0)), Vec3(1.0, 2.0, 3.0))

        for yaw, pitch, roll in [
            (0.0, 0.0, 0.0),
            (35.0, 15.0, -10.0),
            (-70.0, -30.0, 20.0),
            (120.0, 25.0, -15.0),
        ]:
            q_euler = Quaternion.from_euler(yaw=yaw, pitch=pitch, roll=roll, degrees=True)
            self.assertAlmostEqual(q_euler.magnitude(), 1.0, places=6)
            ry, rp, rr = q_euler.to_euler(degrees=True)
            self.assertAlmostEqual(ry, yaw, places=5)
            self.assertAlmostEqual(rp, pitch, places=5)
            self.assertAlmostEqual(rr, roll, places=5)

    def test_yaw_rotates_forward_toward_positive_x(self) -> None:
        q = Quaternion.from_euler(yaw=90.0, pitch=0.0, roll=0.0, degrees=True)
        fwd = q.rotate(Vec3(0.0, 0.0, 1.0))
        self.assertAlmostEqual(fwd.x, 1.0, places=6)
        self.assertAlmostEqual(fwd.y, 0.0, places=6)
        self.assertAlmostEqual(fwd.z, 0.0, places=6)

    def test_validation_errors(self) -> None:
        with self.assertRaises(ValueError):
            Quaternion.from_axis_angle(Vec3(0.0, 0.0, 0.0), 45.0, degrees=True)
        with self.assertRaises(ValueError):
            Quaternion.from_sequence([1.0, 0.0, 0.0])
        with self.assertRaises(ValueError):
            Quaternion.from_sequence([0.0, 0.0, 0.0, 0.0])
        with self.assertRaises(ValueError):
            Quaternion.from_sequence([1.0, math.nan, 0.0, 0.0])

    def test_linspace(self) -> None:
        self.assertEqual(linspace(0.0, 10.0, 0), [])
        self.assertEqual(linspace(2.0, 10.0, 1), [2.0])
        self.assertEqual(linspace(0.0, 1.0, 3, endpoint=True), [0.0, 0.5, 1.0])
        self.assertEqual(linspace(0.0, 4.0, 4, endpoint=False), [0.0, 1.0, 2.0, 3.0])


if __name__ == "__main__":
    unittest.main()
