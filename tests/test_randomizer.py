"""Tests for natural and uniform random rotation and head generators."""

import unittest

from loomis_head import (
    LoomisHead,
    RandomConfig,
    create_random_head,
    random_natural_rotation,
    random_uniform_rotation,
)


class TestRandomizer(unittest.TestCase):
    def test_natural_rotation_seed_and_bounds(self) -> None:
        q1 = random_natural_rotation(seed=42)
        q2 = random_natural_rotation(seed=42)
        self.assertEqual(q1, q2)

        for i in range(50):
            q = random_natural_rotation(
                yaw_range=(-60.0, 60.0),
                pitch_range=(-30.0, 30.0),
                roll_range=(-15.0, 15.0),
                seed=i,
            )
            yaw, pitch, roll = q.to_euler(degrees=True)
            self.assertGreaterEqual(yaw, -60.0001)
            self.assertLessEqual(yaw, 60.0001)
            self.assertGreaterEqual(pitch, -30.0001)
            self.assertLessEqual(pitch, 30.0001)
            self.assertGreaterEqual(roll, -15.0001)
            self.assertLessEqual(roll, 15.0001)

    def test_uniform_rotation_covers_full_3d(self) -> None:
        q1 = random_uniform_rotation(seed=99)
        q2 = random_uniform_rotation(seed=99)
        self.assertEqual(q1, q2)
        self.assertAlmostEqual(q1.magnitude(), 1.0, places=6)

        # Across 100 uniform samples, some must have |yaw| > 90 or |roll| > 45
        has_rear_or_tilted = False
        for i in range(100):
            q = random_uniform_rotation(seed=1000 + i)
            yaw, pitch, roll = q.to_euler(degrees=True)
            if abs(yaw) > 90.0 or abs(roll) > 45.0 or abs(pitch) > 50.0:
                has_rear_or_tilted = True
                break
        self.assertTrue(has_rear_or_tilted)

    def test_random_head_defaults_and_selective_flags(self) -> None:
        h1 = LoomisHead.random_natural(seed=7)
        h2 = LoomisHead.random_natural(seed=7)
        self.assertEqual(h1.to_dict(), h2.to_dict())

        # Lock side_cut, face_age, chin_width while randomizing rotation
        h_rot_only = LoomisHead.random_natural(
            seed=7,
            randomize_side_cut=False,
            randomize_face_age=False,
            randomize_chin_width=False,
        )
        self.assertAlmostEqual(h_rot_only.side_cut, 0.66, places=6)
        self.assertAlmostEqual(h_rot_only.face_age, 0.75, places=6)
        self.assertAlmostEqual(h_rot_only.chin_width, 1.0, places=6)
        self.assertNotEqual(h_rot_only.quaternion.as_tuple(), (1.0, 0.0, 0.0, 0.0))

    def test_explicit_override_and_random_config(self) -> None:
        cfg = RandomConfig(
            mode="uniform",
            seed=123,
            rotation=True,
            side_cut=True,
            face_age=False,
            chin_width=True,
            scale=True,
            scale_range=(0.8, 1.2),
        )
        head = create_random_head(random_config=cfg, side_cut=0.55)
        self.assertAlmostEqual(head.side_cut, 0.55, places=6)
        self.assertAlmostEqual(head.face_age, 0.75, places=6)
        self.assertGreaterEqual(head.scale, 0.8)
        self.assertLessEqual(head.scale, 1.2)

    def test_position_randomization_requires_ranges(self) -> None:
        with self.assertRaises(ValueError):
            create_random_head(randomize_position=True)

        head = create_random_head(
            seed=5,
            randomize_position=True,
            position_x_range=(100.0, 200.0),
            position_y_range=(300.0, 400.0),
        )
        assert head.position is not None
        self.assertGreaterEqual(head.position[0], 100.0)
        self.assertLessEqual(head.position[0], 200.0)
        self.assertGreaterEqual(head.position[1], 300.0)
        self.assertLessEqual(head.position[1], 400.0)


if __name__ == "__main__":
    unittest.main()
