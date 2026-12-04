"""参数方案：一份 JSON 描述整台减速器，代码负责把它长成实体。

设计意图：所有"可调"的东西都在这里（模数、齿数、变位、齿宽、扭矩），
零件建模代码里不出现任何魔法数字——这样改一个 JSON 就能长出一个新方案。
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

from .gear import Gear, Mesh

# 深沟球轴承（内径 d，外径 D，宽度 B）——按国标/ISO 常用规格
BEARINGS = {
    "6004": (20, 42, 12), "6005": (25, 47, 12), "6006": (30, 55, 13),
    "6007": (35, 62, 14), "6008": (40, 68, 15),
    "6203": (17, 40, 12), "6204": (20, 47, 14), "6205": (25, 52, 15),
    "6206": (30, 62, 16), "6207": (35, 72, 17), "6208": (40, 80, 18),
    "6209": (45, 85, 19),
    "6303": (17, 47, 14), "6304": (20, 52, 15), "6305": (25, 62, 17),
    "6306": (30, 72, 19), "6307": (35, 80, 21), "6308": (40, 90, 23),
}


def pick_bearing(bore_min: float, series: str = "62") -> tuple[str, tuple[int, int, int]]:
    """按最小轴径选轴承：同系列里取第一个内径足够的规格。"""
    cands = {k: v for k, v in BEARINGS.items() if k.startswith(series)}
    for code, dims in sorted(cands.items(), key=lambda kv: kv[1][0]):
        if dims[0] >= bore_min - 1e-6:
            return code, dims
    raise ValueError(f"系列 {series} 中找不到内径 ≥ {bore_min} mm 的轴承")


def shaft_diameter(torque_nm: float, tau_allow_mpa: float = 25.0) -> float:
    """按扭转强度初定轴径：d ≥ (16T/(π·[τ]))^(1/3)。"""
    t = abs(torque_nm) * 1000.0     # N·mm
    if t <= 0:
        return 8.0
    return (16.0 * t / (math.pi * tau_allow_mpa)) ** (1.0 / 3.0)


def round_up_to(value: float, steps=(6, 8, 10, 12, 15, 17, 20, 25, 30, 35, 40, 45, 50)) -> int:
    for s in steps:
        if s >= value:
            return s
    return int(math.ceil(value))


@dataclass
class StageSpec:
    z_pinion: int
    z_wheel: int
    x_pinion: float = 0.0
    x_wheel: float = 0.0
    face_width: float = 20.0


@dataclass
class TrainSpec:
    """两级直齿圆柱齿轮减速器。"""

    name: str
    module: float
    stages: list[StageSpec]
    pressure_angle_deg: float = 20.0
    torque_in_nm: float = 20.0
    rpm_in: float = 1500.0
    wall: float = 6.0
    bearing_series: str = "62"
    clearance: float = 6.0

    # -- 由参数派生 -----------------------------------------------------------------
    @staticmethod
    def from_json(path: str | Path) -> "TrainSpec":
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        stages = [StageSpec(**s) for s in d.pop("stages")]
        return TrainSpec(stages=stages, **d)

    def gear(self, stage: int, which: str) -> Gear:
        s = self.stages[stage]
        if which == "pinion":
            return Gear(self.module, s.z_pinion, s.x_pinion, self.pressure_angle_deg,
                        s.face_width, name=f"S{stage+1}小齿轮")
        return Gear(self.module, s.z_wheel, s.x_wheel, self.pressure_angle_deg,
                    s.face_width, name=f"S{stage+1}大齿轮")

    def mesh(self, stage: int, torque: float | None = None) -> Mesh:
        t = self.torque_in_nm if torque is None else torque
        return Mesh(self.gear(stage, "pinion"), self.gear(stage, "wheel"),
                    torque_in=t, rpm_in=self.rpm_in)

    @property
    def ratio(self) -> float:
        r = 1.0
        for i in range(len(self.stages)):
            r *= self.stages[i].z_wheel / self.stages[i].z_pinion
        return r

    @property
    def total_torque_nm(self) -> float:
        return self.torque_in_nm * self.ratio

    # 三根轴：0=输入, 1=中间, 2=输出
    def shaft_torques(self) -> list[float]:
        t, out = self.torque_in_nm, [self.torque_in_nm]
        for i in range(len(self.stages)):
            t *= self.stages[i].z_wheel / self.stages[i].z_pinion
            out.append(t)
        return out

    def shaft_diameters(self) -> list[int]:
        return [round_up_to(shaft_diameter(t)) for t in self.shaft_torques()]

    def bearings(self) -> list[tuple[str, tuple[int, int, int]]]:
        return [pick_bearing(d, self.bearing_series) for d in self.shaft_diameters()]

    # 轴心坐标（X 沿轴向；Y-Z 平面布局：输入轴在上，逐级下移）
    def axis_positions(self) -> list[tuple[float, float]]:
        a1 = self.mesh(0).a
        a2 = self.mesh(1).a
        return [(0.0, 0.0), (0.0, -a1), (0.0, -a1 + a2)]

    def stage_offsets(self) -> list[float]:
        """两段齿轮在轴向上的起点（X 坐标）。"""
        b1 = self.stages[0].face_width
        gap = max(10.0, self.clearance * 1.6)
        return [0.0, b1 + gap]

    def mass_report(self) -> dict:
        return {}   # 由 CAD 层回填（需要实体体积）

    def summary(self) -> dict:
        m1 = self.mesh(0)
        m2 = self.mesh(1)
        shafts = self.shaft_diameters()
        brg = self.bearings()
        return {
            "name": self.name,
            "module": self.module,
            "alpha_deg": self.pressure_angle_deg,
            "stage1": m1.summary(),
            "stage2": m2.summary(),
            "total_ratio": round(self.ratio, 4),
            "torque_in_Nm": self.torque_in_nm,
            "torque_out_Nm": round(self.total_torque_nm, 1),
            "rpm_in": self.rpm_in,
            "rpm_out": round(self.rpm_in / self.ratio, 1),
            "shaft_d_mm": shafts,
            "bearings": [{"code": c, "d": d[0], "D": d[1], "B": d[2]} for c, d in brg],
            "axis_positions": [[round(x, 2), round(z, 2)] for x, z in self.axis_positions()],
            "ok": m1.summary()["ok"] and m2.summary()["ok"],
        }
