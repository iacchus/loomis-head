"""3D vector and quaternion math primitives for Loomis head geometry."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

EPS = 1e-6


@dataclass(frozen=True, slots=True)
class Vec2:
    """Immutable 2D vector in screen/canvas coordinates."""

    x: float
    y: float

    def __add__(self, other: Vec2) -> Vec2:
        return Vec2(self.x + other.x, self.y + other.y)

    def __sub__(self, other: Vec2) -> Vec2:
        return Vec2(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar: float) -> Vec2:
        return Vec2(self.x * scalar, self.y * scalar)

    def __rmul__(self, scalar: float) -> Vec2:
        return self.__mul__(scalar)

    def __truediv__(self, scalar: float) -> Vec2:
        return Vec2(self.x / scalar, self.y / scalar)

    def __neg__(self) -> Vec2:
        return Vec2(-self.x, -self.y)

    def magnitude(self) -> float:
        """Return the Euclidean length of the vector."""
        return math.hypot(self.x, self.y)

    def as_tuple(self) -> tuple[float, float]:
        """Return `(x, y)` coordinates as a tuple."""
        return (self.x, self.y)


@dataclass(frozen=True, slots=True)
class Vec3:
    """Immutable 3D vector in head or camera space."""

    x: float
    y: float
    z: float

    def __add__(self, other: Vec3) -> Vec3:
        return Vec3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: Vec3) -> Vec3:
        return Vec3(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, scalar: float) -> Vec3:
        return Vec3(self.x * scalar, self.y * scalar, self.z * scalar)

    def __rmul__(self, scalar: float) -> Vec3:
        return self.__mul__(scalar)

    def __truediv__(self, scalar: float) -> Vec3:
        return Vec3(self.x / scalar, self.y / scalar, self.z / scalar)

    def __neg__(self) -> Vec3:
        return Vec3(-self.x, -self.y, -self.z)

    def dot(self, other: Vec3) -> float:
        """Return the dot product with ``other``."""
        return self.x * other.x + self.y * other.y + self.z * other.z

    def cross(self, other: Vec3) -> Vec3:
        """Return the right-handed cross product ``self x other``."""
        return Vec3(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x,
        )

    def magnitude(self) -> float:
        """Return the Euclidean length of the vector."""
        return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

    def normalized(self) -> Vec3:
        """Return a unit vector, or ``self`` if its length is zero."""
        mag = self.magnitude()
        if mag == 0.0:
            return self
        return self / mag

    def lerp(self, other: Vec3, t: float) -> Vec3:
        """Linearly interpolate from ``self`` to ``other`` at parameter ``t``."""
        return self + (other - self) * t


Mat3 = tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]


@dataclass(frozen=True, slots=True)
class Quaternion:
    """Unit quaternion representing a 3D orientation in ``(w, x, y, z)`` order."""

    w: float = 1.0
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    @classmethod
    def identity(cls) -> Quaternion:
        """Return the identity rotation quaternion."""
        return cls(1.0, 0.0, 0.0, 0.0)

    @classmethod
    def from_axis_angle(
        cls,
        axis: Vec3 | Sequence[float],
        angle: float,
        *,
        degrees: bool = False,
    ) -> Quaternion:
        """Construct a quaternion from an axis vector and rotation angle."""
        vec = axis if isinstance(axis, Vec3) else Vec3(float(axis[0]), float(axis[1]), float(axis[2]))
        unit = vec.normalized()
        if unit.magnitude() <= EPS:
            raise ValueError("Rotation axis must be non-zero.")
        rad = math.radians(angle) if degrees else float(angle)
        half = 0.5 * rad
        s = math.sin(half)
        return cls(math.cos(half), unit.x * s, unit.y * s, unit.z * s).normalized()

    @classmethod
    def from_euler(
        cls,
        yaw: float = 0.0,
        pitch: float = 0.0,
        roll: float = 0.0,
        *,
        degrees: bool = True,
    ) -> Quaternion:
        """Construct a quaternion from head yaw, pitch, and roll angles.

        Angles follow a right-handed camera-facing head convention:
        - ``yaw`` rotates left/right around the vertical ``+Y`` axis.
        - ``pitch`` nods up/down around the horizontal ``+X`` axis.
        - ``roll`` tilts around the rotated forward axis.
        """
        yaw_rad = math.radians(yaw) if degrees else float(yaw)
        pitch_rad = math.radians(pitch) if degrees else float(pitch)
        roll_rad = math.radians(roll) if degrees else float(roll)

        q_turn = cls.from_axis_angle(Vec3(0.0, 1.0, 0.0), yaw_rad) * cls.from_axis_angle(
            Vec3(1.0, 0.0, 0.0), pitch_rad
        )
        forward = q_turn.rotate(Vec3(0.0, 0.0, 1.0))
        q_roll = cls.from_axis_angle(forward, roll_rad)
        return (q_roll * q_turn).normalized()

    @classmethod
    def from_sequence(cls, values: Sequence[float]) -> Quaternion:
        """Construct a normalized quaternion from a 4-element ``(w, x, y, z)`` sequence."""
        if len(values) != 4:
            raise ValueError("Quaternion sequence must have exactly 4 elements (w, x, y, z).")
        w, x, y, z = (float(v) for v in values)
        if not all(math.isfinite(v) for v in (w, x, y, z)):
            raise ValueError("Quaternion components must be finite numbers.")
        q = cls(w, x, y, z)
        if q.magnitude() <= EPS:
            raise ValueError("Quaternion magnitude must be non-zero.")
        return q.normalized()

    def magnitude(self) -> float:
        """Return the Euclidean norm of the quaternion."""
        return math.sqrt(self.w * self.w + self.x * self.x + self.y * self.y + self.z * self.z)

    def normalized(self) -> Quaternion:
        """Return a unit-length copy of the quaternion."""
        mag = self.magnitude()
        if mag == 0.0:
            return Quaternion.identity()
        inv = 1.0 / mag
        return Quaternion(self.w * inv, self.x * inv, self.y * inv, self.z * inv)

    def conjugated(self) -> Quaternion:
        """Return the quaternion conjugate (inverse for unit quaternions)."""
        return Quaternion(self.w, -self.x, -self.y, -self.z)

    def __mul__(self, other: object) -> Quaternion:
        if not isinstance(other, Quaternion):
            return NotImplemented
        return Quaternion(
            self.w * other.w - self.x * other.x - self.y * other.y - self.z * other.z,
            self.w * other.x + self.x * other.w + self.y * other.z - self.z * other.y,
            self.w * other.y - self.x * other.z + self.y * other.w + self.z * other.x,
            self.w * other.z + self.x * other.y - self.y * other.x + self.z * other.w,
        )

    def to_matrix(self) -> Mat3:
        """Convert this quaternion into a 3x3 rotation matrix."""
        q = self.normalized()
        w, x, y, z = q.w, q.x, q.y, q.z
        xx = x * x
        yy = y * y
        zz = z * z
        xy = x * y
        xz = x * z
        yz = y * z
        wx = w * x
        wy = w * y
        wz = w * z
        return (
            (1.0 - 2.0 * (yy + zz), 2.0 * (xy - wz), 2.0 * (xz + wy)),
            (2.0 * (xy + wz), 1.0 - 2.0 * (xx + zz), 2.0 * (yz - wx)),
            (2.0 * (xz - wy), 2.0 * (yz + wx), 1.0 - 2.0 * (xx + yy)),
        )

    def rotate(self, vec: Vec3) -> Vec3:
        """Rotate a 3D vector by this quaternion."""
        m = self.to_matrix()
        return Vec3(
            m[0][0] * vec.x + m[0][1] * vec.y + m[0][2] * vec.z,
            m[1][0] * vec.x + m[1][1] * vec.y + m[1][2] * vec.z,
            m[2][0] * vec.x + m[2][1] * vec.y + m[2][2] * vec.z,
        )

    def to_euler(self, *, degrees: bool = True) -> tuple[float, float, float]:
        """Decompose this orientation into ``(yaw, pitch, roll)`` angles."""
        q = self.normalized()
        forward = q.rotate(Vec3(0.0, 0.0, 1.0))
        yaw = math.atan2(forward.x, forward.z)
        pitch = -math.asin(max(-1.0, min(1.0, forward.y)))

        turn = Quaternion.from_axis_angle(Vec3(0.0, 1.0, 0.0), yaw) * Quaternion.from_axis_angle(
            Vec3(1.0, 0.0, 0.0), pitch
        )
        right_turn = turn.rotate(Vec3(1.0, 0.0, 0.0))
        right_final = q.rotate(Vec3(1.0, 0.0, 0.0))

        right_turn = right_turn - forward * right_turn.dot(forward)
        right_final = right_final - forward * right_final.dot(forward)
        if right_turn.magnitude() <= 1e-9 or right_final.magnitude() <= 1e-9:
            roll = 0.0
        else:
            right_turn = right_turn.normalized()
            right_final = right_final.normalized()
            roll = math.atan2(
                forward.dot(right_turn.cross(right_final)),
                right_turn.dot(right_final),
            )

        if degrees:
            return (math.degrees(yaw), math.degrees(pitch), math.degrees(roll))
        return (yaw, pitch, roll)

    def as_tuple(self) -> tuple[float, float, float, float]:
        """Return ``(w, x, y, z)`` components."""
        return (self.w, self.x, self.y, self.z)

    def as_list(self) -> list[float]:
        """Return ``[w, x, y, z]`` components."""
        return [self.w, self.x, self.y, self.z]


def coerce_quaternion(value: Quaternion | Sequence[float]) -> Quaternion:
    """Convert a ``Quaternion`` or 4-element ``(w, x, y, z)`` sequence to a unit ``Quaternion``."""
    if isinstance(value, Quaternion):
        if value.magnitude() <= EPS:
            raise ValueError("Quaternion magnitude must be non-zero.")
        return value.normalized()
    return Quaternion.from_sequence(value)


def linspace(start: float, stop: float, n: int, *, endpoint: bool = False) -> list[float]:
    """Generate ``n`` evenly spaced samples between ``start`` and ``stop``."""
    if n <= 0:
        return []
    if n == 1:
        return [float(start)]
    if endpoint:
        step = (stop - start) / (n - 1)
        return [start + i * step for i in range(n)]
    step = (stop - start) / n
    return [start + i * step for i in range(n)]
