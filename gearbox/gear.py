"""渐开线圆柱齿轮：纯数学层（不依赖任何 CAD 内核）。

这一层存在的理由很实际：几何算错和 CAD 建模错，是两类不同的错误。
先把齿廓、啮合、干涉、接触比全部用 numpy 算清楚、写成单测，
再交给 solids.py 去长实体——出问题时能立刻定位是"数学错了"还是"建模错了"。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

HA_STAR = 1.0     # 齿顶高系数
C_STAR = 0.25     # 顶隙系数（标准齿制）


# --------------------------------------------------------------------------- #
# 渐开线函数及其反函数
# --------------------------------------------------------------------------- #
def inv(alpha: float) -> float:
    """渐开线函数 inv(α) = tanα − α。"""
    return math.tan(alpha) - alpha


def inv_arc(value: float, lo: float = 1e-9, hi: float = 1.4) -> float:
    """inv(α) 的反解：给定渐开线函数值，求压力角（二分法，够稳够快）。"""
    if value <= 0:
        return 0.0
    a, b = lo, hi
    for _ in range(80):
        mid = 0.5 * (a + b)
        if inv(mid) < value:
            a = mid
        else:
            b = mid
    return 0.5 * (a + b)


# --------------------------------------------------------------------------- #
# 单个齿轮
# --------------------------------------------------------------------------- #
@dataclass
class Gear:
    """一个标准/变位渐开线直齿轮。

    module      模数 m (mm)
    teeth       齿数 z
    x           变位系数（正变位 ↗ 齿厚增大、根切减轻）
    alpha_deg   压力角（度）
    face_width  齿宽 b (mm)
    """

    module: float
    teeth: int
    x: float = 0.0
    alpha_deg: float = 20.0
    face_width: float = 20.0
    ha_star: float = HA_STAR
    c_star: float = C_STAR
    name: str = ""

    # -- 派生量 ------------------------------------------------------------- #
    @property
    def alpha(self) -> float:
        return math.radians(self.alpha_deg)

    @property
    def r(self) -> float:
        """分度圆半径。"""
        return self.module * self.teeth / 2.0

    @property
    def d(self) -> float:
        return 2.0 * self.r

    @property
    def rb(self) -> float:
        """基圆半径。"""
        return self.r * math.cos(self.alpha)

    @property
    def ha(self) -> float:
        return self.module * (self.ha_star + self.x)

    @property
    def ra(self) -> float:
        """齿顶圆半径。"""
        return self.r + self.ha

    @property
    def hf(self) -> float:
        return self.module * (self.ha_star + self.c_star - self.x)

    @property
    def rf(self) -> float:
        """齿根圆半径（按齿条刀具切制的名义值）。"""
        return self.r - self.hf

    @property
    def s_ref(self) -> float:
        """分度圆齿厚：s = m(π/2 + 2x·tanα)。"""
        return self.module * (math.pi / 2.0 + 2.0 * self.x * math.tan(self.alpha))

    @property
    def psi_ref(self) -> float:
        """分度圆上半齿厚对应的圆心角。"""
        return self.s_ref / (2.0 * self.r)

    @property
    def z_min(self) -> float:
        """不发生根切的最小齿数：z_min = 2·ha*/sin²α。"""
        return 2.0 * self.ha_star / math.sin(self.alpha) ** 2

    @property
    def x_min(self) -> float:
        """该齿数下避免根切所需的最小变位系数。"""
        return max(0.0, (self.z_min - self.teeth) / self.z_min)

    # -- 齿廓 --------------------------------------------------------------- #
    def psi(self, radius: float) -> float:
        """半径 radius 处半齿厚圆心角。半径 < 基圆时退化为基圆值（径向引线）。"""
        r = max(radius, self.rb)
        alpha_r = math.acos(min(1.0, self.rb / r))
        return self.psi_ref + inv(self.alpha) - inv(alpha_r)

    def tip_radius_effective(self) -> float:
        """有效齿顶半径：若理论齿顶已收成尖齿/负齿厚，则截断到齿厚为零处。"""
        if self.psi(self.ra) > 1e-4:
            return self.ra
        a, b = self.rb + 1e-6, self.ra
        if self.psi(b) > 1e-4:      # 齿顶未收尖
            return b
        for _ in range(80):
            mid = 0.5 * (a + b)
            if self.psi(mid) > 0:
                a = mid
            else:
                b = mid
        return a

    def profile_points(self, flank_samples: int = 26) -> np.ndarray:
        """闭合齿廓点集（逆时针，单位 mm），可直接做 wire → face → extrude。

        齿根处理：真实齿根是刀具切出的过渡曲线（trochoid）。这里用
        「基圆处径向引线 + 齿根圆弧」近似，对干涉判断偏保守（材料略多），
        对装配渲染无影响。

        点序（逆时针绕行）：左齿面根→顶 → 齿顶圆弧 → 右齿面顶→根 → 齿根圆弧到下一齿。
        """
        ra = self.tip_radius_effective()
        r_start = max(self.rb, min(self.rf, ra))
        radii = np.linspace(r_start, ra, flank_samples)
        half = np.array([self.psi(rr) for rr in radii])          # 半齿厚圆心角
        h_root = half[0]

        def polar(r, a):
            return np.column_stack([r * np.cos(a), r * np.sin(a)])

        # 左齿面：根 → 顶（角度 -half，半径递增）
        left = polar(radii, -half)
        # 齿顶圆弧：-h_a → +h_a
        tip = polar(np.full(9, ra), np.linspace(-half[-1], half[-1], 9))
        # 右齿面：顶 → 根
        right = polar(radii[::-1], half[::-1])
        # 齿根圆弧：从本齿右齿根 +h_root 扫到下一齿左齿根 (2π/z − h_root)
        root = polar(np.full(9, max(self.rf, 1e-3)),
                     np.linspace(h_root, 2.0 * math.pi / self.teeth - h_root, 9))

        tooth = np.vstack([left, tip[1:], right[1:], root[1:]])
        # 若齿根圆小于基圆，补一段径向引线（齿根到基圆）
        if self.rf < self.rb - 1e-9:
            lead_l = polar(self.rf, -h_root)
            lead_r = polar(self.rf, h_root)
            tooth = np.vstack([lead_l, tooth, lead_r])

        # 绕轴阵列 z 次，拼成整只齿轮（首尾相接处去重）
        out = []
        for i in range(self.teeth):
            phi = 2.0 * math.pi * i / self.teeth
            c, s = math.cos(phi), math.sin(phi)
            rot = np.array([[c, -s], [s, c]])
            out.append(tooth if i == 0 else tooth[1:] @ rot.T)
        pts = np.vstack(out)
        if np.allclose(pts[-1], pts[0]):        # 齿根圆 = 起始半径时首尾会重合
            pts = pts[:-1]
        return np.vstack([pts, pts[:1]])

    def summary(self) -> dict:
        return {
            "name": self.name,
            "z": self.teeth,
            "m": round(self.module, 3),
            "x": round(self.x, 3),
            "d": round(self.d, 3),
            "da": round(2 * self.tip_radius_effective(), 3),
            "df": round(2 * self.rf, 3),
            "db": round(2 * self.rb, 3),
            "b": round(self.face_width, 2),
            "s": round(self.s_ref, 3),
            "undercut": bool(self.teeth < self.z_min - 1e-9 and self.x < self.x_min - 1e-9),
            "x_min": round(self.x_min, 3),
        }


# --------------------------------------------------------------------------- #
# 一对外啮合齿轮的啮合计算
# --------------------------------------------------------------------------- #
@dataclass
class Mesh:
    """外啮合副：中心距、啮合角、重合度、干涉判据、强度初算。"""

    pinion: Gear
    wheel: Gear
    torque_in: float = 0.0     # N·m，作用在小齿轮上（0 表示跳过强度）
    rpm_in: float = 0.0

    @property
    def ratio(self) -> float:
        return self.wheel.teeth / self.pinion.teeth

    @property
    def a_ref(self) -> float:
        """标准中心距。"""
        return self.module * (self.pinion.teeth + self.wheel.teeth) / 2.0

    @property
    def module(self) -> float:
        return self.pinion.module

    @property
    def a(self) -> float:
        """实际中心距：考虑变位后 a = a_ref + m·(x1+x2)。"""
        return self.a_ref + self.module * (self.pinion.x + self.wheel.x)

    @property
    def alpha_w(self) -> float:
        """啮合角。"""
        c = self.a_ref * math.cos(self.pinion.alpha) / self.a
        return math.acos(max(-1.0, min(1.0, c)))

    @property
    def r_w1(self) -> float:
        """小齿轮节圆半径。"""
        return self.a * self.pinion.teeth / (self.pinion.teeth + self.wheel.teeth)

    def _g(self) -> tuple[float, float]:
        """返回 (接近段 g_a, 退出段 g_r)，均从节点沿啮合线量起。

        g_a：大轮齿顶圆与啮合线交点 → 节点（进入啮合的一段）
        g_r：节点 → 小轮齿顶圆与啮合线交点（退出啮合的一段）
        """
        rw1, rw2 = self.r_w1, self.r_w2
        sin_w = math.sin(self.alpha_w)
        ra1 = self.pinion.tip_radius_effective()
        ra2 = self.wheel.tip_radius_effective()
        g_a = math.sqrt(max(ra2 ** 2 - self.wheel.rb ** 2, 0.0)) - rw2 * sin_w
        g_r = math.sqrt(max(ra1 ** 2 - self.pinion.rb ** 2, 0.0)) - rw1 * sin_w
        return g_a, g_r

    @property
    def r_w2(self) -> float:
        return self.a * self.wheel.teeth / (self.pinion.teeth + self.wheel.teeth)

    @property
    def g_a(self) -> float:
        return self._g()[0]

    @property
    def g_r(self) -> float:
        return self._g()[1]

    @property
    def epsilon_alpha(self) -> float:
        """端面重合度 εα = (g_a+g_r)/(π·m·cosα)。直齿需 > 1.2（建议 ≥1.4）。"""
        return (self.g_a + self.g_r) / (math.pi * self.module * math.cos(self.pinion.alpha))

    @property
    def t1t2(self) -> float:
        return self.a * math.sin(self.alpha_w)

    @property
    def interference(self) -> list[str]:
        """啮合干涉判据：啮合线工作段必须整体落在 T1T2 内。"""
        msgs = []
        if self.g_a < 0:
            msgs.append("接近段为负：小齿轮齿顶越过了理论啮合线端点 T2")
        if self.g_r < 0:
            msgs.append("退出段为负：大齿轮齿顶越过了理论啮合线端点 T1")
        if self.g_a + self.g_r > self.t1t2 + 1e-9:
            over = self.g_a + self.g_r - self.t1t2
            msgs.append(f"啮合线超界 {over:.3f} mm：齿顶与对方齿根相互切入")
        for g in (self.pinion, self.wheel):
            if g.teeth < g.z_min and g.x < g.x_min - 1e-9:
                msgs.append(f"{g.name or 'z'+str(g.teeth)} 齿数 {g.teeth} 有根切风险（需 x ≥ {g.x_min:.2f}）")
        if self.epsilon_alpha < 1.2:
            msgs.append(f"重合度 {self.epsilon_alpha:.3f} < 1.2（传动不平稳）")
        return msgs

    # -- 强度初算（筛选级，非校核） ----------------------------------------- #
    def _lewis_y(self, z: int) -> float:
        """AGMA 20° 全齿高齿形系数 Y 的查表插值（载荷作用于齿顶）。"""
        table = [(12, 0.245), (14, 0.277), (16, 0.296), (18, 0.309), (20, 0.322),
                 (25, 0.353), (30, 0.359), (34, 0.371), (38, 0.384), (43, 0.397),
                 (50, 0.409), (60, 0.422), (75, 0.435), (100, 0.446), (150, 0.460),
                 (300, 0.472)]
        zs = [t[0] for t in table]
        ys = [t[1] for t in table]
        return float(np.interp(z, zs, ys))

    @property
    def tangential_force(self) -> float:
        """圆周力 Ft = 2000·T1/d1 (N)，T 单位 N·m、d 单位 mm。"""
        if self.torque_in <= 0:
            return 0.0
        return 2000.0 * self.torque_in / self.pinion.d

    @property
    def bending_stress(self) -> float:
        """齿根弯曲应力（Lewis，MPa）。"""
        if self.tangential_force <= 0:
            return 0.0
        y = min(self._lewis_y(self.pinion.teeth), self._lewis_y(self.wheel.teeth))
        return self.tangential_force / (self.pinion.face_width * self.module * y)

    @property
    def contact_stress(self) -> float:
        """齿面接触应力（Hertz 简化式，MPa），钢-钢 ZE=189.8 √MPa。"""
        ft = self.tangential_force
        if ft <= 0:
            return 0.0
        u = self.ratio
        return 189.8 * math.sqrt(ft / (self.pinion.face_width * self.pinion.d) * (u + 1.0) / u)

    def summary(self) -> dict:
        return {
            "pinion": self.pinion.summary(),
            "wheel": self.wheel.summary(),
            "ratio": round(self.ratio, 4),
            "a_ref": round(self.a_ref, 3),
            "a": round(self.a, 3),
            "alpha_w_deg": round(math.degrees(self.alpha_w), 3),
            "epsilon_alpha": round(self.epsilon_alpha, 3),
            "Ft_N": round(self.tangential_force, 1),
            "sigma_b_MPa": round(self.bending_stress, 1),
            "sigma_H_MPa": round(self.contact_stress, 1),
            "interference": self.interference,
            "ok": not self.interference,
        }
