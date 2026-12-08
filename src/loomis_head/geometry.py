"""3D polyline clipping, splitting, and curve construction utilities."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from .math3d import EPS, Vec2, Vec3, linspace

Poly2 = list[Vec2]
Poly3 = list[Vec3]
Segments2 = list[Poly2]
Segments3 = list[Poly3]


@dataclass(frozen=True, slots=True)
class HeadGeometry:
    """Projected 2D polylines representing a Loomis head on a canvas."""

    front_polylines: Segments2
    back_polylines: Segments2
    arrow_polylines: Segments2
    width: float
    height: float


def cubic_bezier(p0: Vec3, c1: Vec3, c2: Vec3, p3: Vec3, steps: int = 64) -> Poly3:
    """Sample a 3D cubic Bezier curve into ``steps + 1`` points."""
    curve: Poly3 = []
    for i in range(steps + 1):
        t = i / float(steps)
        u = 1.0 - t
        uu = u * u
        tt = t * t
        u3 = uu * u
        u2t3 = 3.0 * uu * t
        ut23 = 3.0 * u * tt
        t3 = tt * t
        curve.append(
            Vec3(
                u3 * p0.x + u2t3 * c1.x + ut23 * c2.x + t3 * p3.x,
                u3 * p0.y + u2t3 * c1.y + ut23 * c2.y + t3 * p3.y,
                u3 * p0.z + u2t3 * c1.z + ut23 * c2.z + t3 * p3.z,
            )
        )
    return curve


def orthonormal_basis_from_normal(normal: Vec3 | Sequence[float]) -> tuple[Vec3, Vec3]:
    """Compute an orthonormal basis ``(u, v)`` spanning the plane orthogonal to ``normal``."""
    n = normal if isinstance(normal, Vec3) else Vec3(float(normal[0]), float(normal[1]), float(normal[2]))
    n = n.normalized()
    axes = (Vec3(1.0, 0.0, 0.0), Vec3(0.0, 1.0, 0.0), Vec3(0.0, 0.0, 1.0))
    ref = min(axes, key=lambda ax: abs(n.dot(ax)))
    u = n.cross(ref).normalized()
    v = n.cross(u)
    return u, v


def circle_on_plane(
    normal: Vec3 | Sequence[float],
    center: Vec3 | Sequence[float],
    radius: float,
    samples: int = 256,
) -> Poly3:
    """Generate a closed 3D polyline approximating a circle on a given plane."""
    u, v = orthonormal_basis_from_normal(normal)
    c_vec = center if isinstance(center, Vec3) else Vec3(float(center[0]), float(center[1]), float(center[2]))
    ur = u * radius
    vr = v * radius
    pts: Poly3 = []
    for t in linspace(0.0, 2.0 * math.pi, samples + 1, endpoint=True):
        ct, st = math.cos(t), math.sin(t)
        pts.append(
            Vec3(
                c_vec.x + ur.x * ct + vr.x * st,
                c_vec.y + ur.y * ct + vr.y * st,
                c_vec.z + ur.z * ct + vr.z * st,
            )
        )
    if len(pts) > 1:
        pts[-1] = pts[0]
    return pts


def split_front_back(
    pts_cam: Sequence[Vec3],
    z_eps: float = EPS,
) -> tuple[Segments3, Segments3]:
    """Split a camera-space polyline into front (``z >= 0``) and back (``z < 0``) segments."""
    n = len(pts_cam)
    if n < 2:
        return [], []

    z = [0.0 if abs(p.z) < z_eps else p.z for p in pts_cam]

    front: Segments3 = []
    back: Segments3 = []
    buf: Poly3 = []
    is_front: bool | None = None

    def push(seg: Poly3, flag: bool | None) -> None:
        if flag is None or len(seg) < 2:
            return
        if flag:
            front.append(list(seg))
        else:
            back.append(list(seg))

    for i in range(n):
        pi, zi = pts_cam[i], z[i]
        if i == 0:
            buf = [pi]
            is_front = zi >= 0.0
            continue

        pj, zj = pts_cam[i - 1], z[i - 1]

        if zj == 0.0 and zi == 0.0:
            buf.append(pi)
            continue

        if (zj >= 0.0) != (zi >= 0.0):
            denom = zj - zi
            if abs(denom) < EPS:
                pc = pj
            else:
                t = max(0.0, min(1.0, zj / denom))
                pc = pj.lerp(pi, t)
            buf.append(pc)
            push(buf, is_front)
            buf = [pc, pi]
            is_front = zi >= 0.0
        else:
            buf.append(pi)

    push(buf, is_front)
    return front, back


def clip_to_side_band(poly_head: Sequence[Vec3], d: float) -> Segments3:
    """Clip a head-space polyline to the side-plane band ``|x| <= d``."""
    segs: Segments3 = []
    n = len(poly_head)
    if n < 2:
        return segs

    def intersect_x(p0: Vec3, p1: Vec3, xb: float) -> Vec3 | None:
        dx = p1.x - p0.x
        if abs(dx) < EPS:
            return None
        t = (xb - p0.x) / dx
        if 0.0 <= t <= 1.0:
            return p0.lerp(p1, t)
        return None

    def inside_x(p: Vec3) -> bool:
        return abs(p.x) <= d

    cur: Poly3 = []
    p_prev = poly_head[0]
    inside_prev = inside_x(p_prev)
    if inside_prev:
        cur = [p_prev]

    for i in range(1, n):
        p = poly_head[i]
        inside = inside_x(p)

        if inside_prev and inside:
            cur.append(p)
        elif inside_prev and not inside:
            xb = d if p.x > d else -d
            pc = intersect_x(p_prev, p, xb)
            if pc is not None:
                cur.append(pc)
            if cur:
                segs.append(cur)
            cur = []
        elif not inside_prev and inside:
            xb = d if p_prev.x > d else -d
            pc = intersect_x(p_prev, p, xb)
            cur = ([pc] if pc is not None else []) + [p]
        else:
            crosses = (p_prev.x < -d and p.x > d) or (p_prev.x > d and p.x < -d)
            if crosses:
                pa = intersect_x(p_prev, p, -d)
                pb = intersect_x(p_prev, p, d)
                if pa is not None and pb is not None:
                    segs.append([pa, pb])

        p_prev = p
        inside_prev = inside

    if cur:
        segs.append(cur)
    return segs


def split_by_plane_facing(
    pts_cam: Sequence[Vec3],
    plane_normal_cam: Vec3,
) -> tuple[Segments3, Segments3]:
    """Classify a planar polyline as front or back using its camera-space plane normal."""
    nz = float(plane_normal_cam.z)
    if nz > EPS:
        return [list(pts_cam)], []
    if nz < -EPS:
        return [], [list(pts_cam)]
    return split_front_back(pts_cam)


def polyline_to_svg_path(xy: Sequence[Vec2]) -> str:
    """Serialize a 2D polyline to an SVG ``M ... L ...`` path command string."""
    if not xy:
        return ""
    parts = [f"M {xy[0].x:.3f},{xy[0].y:.3f}"]
    for pt in xy[1:]:
        parts.append(f"L {pt.x:.3f},{pt.y:.3f}")
    return " ".join(parts) + " "
