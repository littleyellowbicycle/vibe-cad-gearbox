"""参数化建模层：把 TrainSpec 长成一整套零件（齿轮 / 轴 / 轴承 / 箱体 / 端盖）。

坐标约定
--------
    轴心线沿 +X 方向；Y-Z 平面是"正面视图"。
    两级齿轮依次排在 X 上；三根轴的轴心在 Z 上逐级下降。
    齿相位在本层统一处理（旋转到"齿对齿槽"），否则装配图会咬穿。

依赖 CadQuery(OCP) —— 这一层只做几何，不做设计判断，所有尺寸都来自 spec/gear。
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import cadquery as cq
import numpy as np

from .gear import Gear
from .spec import TrainSpec

COLORS = {
    "gear": (198, 152, 104),
    "shaft": (140, 152, 168),
    "bearing": (110, 118, 130),
    "housing": (92, 122, 142),
    "cover": (120, 150, 170),
    "key": (170, 140, 90),
    "bolt": (150, 150, 155),
}
MATERIAL_DENSITY = {"gear": 7.85e-6, "shaft": 7.85e-6, "bearing": 7.85e-6,
                    "housing": 7.2e-6, "cover": 7.2e-6, "key": 7.85e-6,
                    "bolt": 7.85e-6}      # kg/mm³


@dataclass
class Part:
    name: str
    shape: cq.Workplane
    color: tuple[int, int, int]
    kind: str = "gear"
    material: str = "42CrMo"
    side: int = -1        # 轴承/端盖用：0=输入端侧, 1=输出端侧

    @property
    def volume_mm3(self) -> float:
        try:
            return abs(self.shape.val().Volume())
        except Exception:
            return 0.0

    @property
    def mass_kg(self) -> float:
        return self.volume_mm3 * MATERIAL_DENSITY.get(self.kind, 7.85e-6)


# --------------------------------------------------------------------------- #
# 基础工具
# --------------------------------------------------------------------------- #
def simplify_closed(pts: np.ndarray, tol: float = 0.004) -> list[tuple[float, float]]:
    """闭合折线做 Douglas-Peucker 精简：控制 OCP 里的边数（几千条边会拖慢实体运算）。"""
    pts = np.asarray(pts, dtype=float)
    if np.allclose(pts[0], pts[-1]):
        pts = pts[:-1]
    keep = np.zeros(len(pts), dtype=bool)
    keep[0] = keep[-1] = True

    def rdp(i: int, j: int):
        if j <= i + 1:
            return
        a, b = pts[i], pts[j]
        ab = b - a
        n = np.hypot(*ab)
        if n < 1e-12:
            d = np.linalg.norm(pts[i + 1:j] - a, axis=1)
        else:
            rel = pts[i + 1:j] - a
            d = np.abs(ab[0] * rel[:, 1] - ab[1] * rel[:, 0]) / n   # 2D 叉积的模
        k = int(np.argmax(d))
        if d[k] > tol:
            keep[i + 1 + k] = True
            rdp(i, i + 1 + k)
            rdp(i + 1 + k, j)

    rdp(0, len(pts) - 1)
    return [tuple(p) for p in pts[keep]]


def rotate_y_to_x(wp: cq.Workplane) -> cq.Workplane:
    """把沿 Z 建模的零件转成沿 X（轴心线方向）。"""
    return wp.rotate((0, 0, 0), (0, 1, 0), 90)


def spin_about_x(wp: cq.Workplane, yz: tuple[float, float], deg: float) -> cq.Workplane:
    y, z = yz
    return wp.rotate((0, y, z), (1, y, z), deg)


def direction_angle(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Y-Z 平面内由 a 指向 b 的方位角（以 atan2(Δz, Δy) 为基准）。"""
    return math.atan2(b[1] - a[1], b[0] - a[0])


def space_phase(z_teeth: int, target_phi: float) -> float:
    """旋转角：让某个"齿槽"正对 target_phi 方向（用于保证啮合不错位）。"""
    pitch = 2.0 * math.pi / z_teeth
    space0 = -math.pi / 2 + 0.5 * pitch
    return math.degrees((target_phi - space0) % pitch)


def tooth_phase(z_teeth: int, target_phi: float) -> float:
    """旋转角：让某个"齿"正对 target_phi 方向。"""
    pitch = 2.0 * math.pi / z_teeth
    tooth0 = -math.pi / 2
    return math.degrees((target_phi - tooth0) % pitch)


# --------------------------------------------------------------------------- #
# 齿轮
# --------------------------------------------------------------------------- #
def build_gear(g: Gear, bore_d: float, hub_d: float | None = None,
               hub_len: float = 0.0, keyway: tuple[float, float] | None = None,
               web_thickness: float | None = None) -> cq.Workplane:
    """齿轮毛坯：齿圈 + 轮毂 + 内孔 + 键槽。

    推断：齿宽较小时做成实心圆盘，大于 1.2 倍轮毂直径时做腹板减重。
    """
    pts = simplify_closed(g.profile_points())
    b = g.face_width
    tooth_disk = cq.Workplane("XY").polyline(pts).close().extrude(b)

    hub_d = hub_d or min(2.2 * bore_d + 6, 2.0 * g.rf)
    hub_len = hub_len or 0.0
    solid = tooth_disk
    if hub_len > 0:
        hub = cq.Workplane("XY").circle(hub_d / 2).extrude(b + 2 * hub_len).translate((0, 0, -hub_len))
        solid = solid.union(hub)

    # 内孔
    solid = solid.cut(cq.Workplane("XY").circle(bore_d / 2).extrude(b + 2 * hub_len + 2)
                      .translate((0, 0, -hub_len - 1)))

    # 键槽（GB/T 1096 平键，简化成矩形槽）：从孔壁向外挖 t 深，宽度 w
    if keyway:
        w, t = keyway
        z0 = -hub_len - 1
        slot = (cq.Workplane("XY").box(w, t, b + 2 * hub_len + 2,
                                       centered=(True, False, False))
                .translate((0, bore_d / 2, z0)))
        solid = solid.cut(slot)

    # 腹板减重：齿宽方向掏 4 个腰形孔
    if web_thickness and g.rf > bore_d and (g.rf - bore_d / 2) > 12:
        rim = 1.6 * g.module + 1.0
        r_hole = (g.rf - rim + hub_d / 2) / 2
        r_ring = (g.rf - rim - hub_d / 2) / 2 - 1.0
        if r_ring > 3.0:
            for k in range(4):
                ang = math.pi / 4 + k * math.pi / 2
                y, zz = r_hole * math.cos(ang), r_hole * math.sin(ang)
                solid = solid.cut(cq.Workplane("XY").circle(min(r_ring, g.rf * 0.12))
                                  .extrude(web_thickness * 2).translate((y, zz, -web_thickness / 2)))
    return solid


# --------------------------------------------------------------------------- #
# 轴 / 轴承 / 端盖
# --------------------------------------------------------------------------- #
def build_shaft(length: float, d: float, steps: list[tuple[float, float, float]] | None = None,
                keyway: tuple[float, float] | None = None, key_len: float = 0.0,
                key_offset: float = 0.0) -> cq.Workplane:
    """阶梯轴（沿 X 轴）。steps: [(x_start, x_end, diameter), ...] 追加到主轴径上。"""
    s = cq.Workplane("YZ").circle(d / 2).extrude(length)
    for x0, x1, dd in (steps or []):
        seg = cq.Workplane("YZ").circle(dd / 2).extrude(x1 - x0).translate((x0, 0, 0))
        s = s.union(seg)
    if keyway and key_len > 0:
        w, t = keyway
        s = s.cut(cq.Workplane("XY").box(key_len, w, t, centered=(False, True, False))
                  .translate((key_offset, 0, d / 2 - t / 2)))
    return s


def build_bearing(d: float, D: float, B: float, balls: int = 9) -> cq.Workplane:
    """简化深沟球轴承：外圈 + 内圈 + 一排滚珠（几何简化，不参与运动仿真）。"""
    ring = max(2.0, (D - d) * 0.22)
    outer = (cq.Workplane("XY").circle(D / 2).circle(D / 2 - ring).extrude(B))
    inner = (cq.Workplane("XY").circle(d / 2 + ring).circle(d / 2).extrude(B))
    part = outer.union(inner)
    ball_d = (D / 2 - ring) - (d / 2 + ring)
    if ball_d > 1.2:
        r_ball = ball_d * 0.30
        r_bc = (d / 2 + D / 2) / 2
        for k in range(balls):
            ang = 2 * math.pi * k / balls
            part = part.union(cq.Workplane("XY").sphere(r_ball)
                              .translate((r_bc * math.cos(ang), r_bc * math.sin(ang), B / 2)))
    return part


def build_end_cover(bore_d: float, boss_d: float, thick: float,
                    bolt_circle_d: float, bolt_d: float, n_bolts: int = 4) -> cq.Workplane:
    """轴承端盖（沿 X 轴）。"""
    plate = cq.Workplane("YZ").circle(boss_d / 2).extrude(thick)
    plate = plate.cut(cq.Workplane("YZ").circle(bore_d / 2).extrude(thick + 2).translate((-1, 0, 0)))
    for k in range(n_bolts):
        ang = 2 * math.pi * k / n_bolts + math.pi / 4
        y = bolt_circle_d / 2 * math.cos(ang)
        z = bolt_circle_d / 2 * math.sin(ang)
        plate = plate.cut(cq.Workplane("YZ").circle(bolt_d / 2).extrude(thick + 2)
                          .translate((-1, y, z)))
    return plate
