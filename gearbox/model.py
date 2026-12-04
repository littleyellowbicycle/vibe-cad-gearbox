"""装配层：把零件摆到正确位置、对齐齿相位、算爆炸视图偏移。

这里最容易出错的是齿相位：齿轮 0 号齿如果正好顶在对面齿轮的齿上，
装配图看着就"咬穿"了。space_phase/tooth_phase 就是为这件事准备的。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import cadquery as cq

from .spec import TrainSpec
from .solids import (COLORS, Part, build_bearing, build_end_cover, build_gear,
                     build_shaft, direction_angle, rotate_y_to_x, space_phase,
                     spin_about_x, tooth_phase)

KEYWAY = (6.0, 3.5)     # 简化平键槽（宽 × 深）


@dataclass
class Assembly:
    spec: TrainSpec
    parts: list[Part] = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    def add(self, part: Part):
        self.parts.append(part)

    def by_kind(self, kind: str) -> list[Part]:
        return [p for p in self.parts if p.kind == kind]

    @property
    def total_mass_kg(self) -> float:
        return sum(p.mass_kg for p in self.parts)

    def mass_table(self) -> list[dict]:
        return [{"name": p.name, "kind": p.kind, "volume_cm3": round(p.volume_mm3 / 1000, 2),
                 "mass_kg": round(p.mass_kg, 3)} for p in self.parts]


def build_assembly(spec: TrainSpec) -> Assembly:
    """两级减速器总装。坐标：X 轴向，Y-Z 为正面视图。"""
    asm = Assembly(spec=spec)
    b = [s.face_width for s in spec.stages]
    offsets = spec.stage_offsets()
    axes = spec.axis_positions()
    shafts_d = spec.shaft_diameters()
    bearings = spec.bearings()
    t = spec.wall

    # ---------------- 轴向布局 ----------------
    # 端墙厚度要能容下轴承座：t_end ≥ 轴承宽 B + 余量（否则轴承会凸出箱体）
    t_end = max(t, max(bb[1][2] for bb in bearings) + 3.0)
    inner_len = offsets[-1] + b[-1] + spec.clearance
    outer_len = inner_len + 2 * t_end
    x0 = 0.0                                  # 箱体外端面
    x_in0 = x0 + t_end                        # 内腔起点
    gear_x = [x_in0 + off for off in offsets]

    # ---------------- 箱体轮廓尺寸 ----------------
    zs = []
    for i in range(len(spec.stages)):
        for which, ax in (("pinion", axes[i]), ("wheel", axes[i + 1])):
            g = spec.gear(i, which)
            zs.append((ax[1] - g.ra, ax[1] + g.ra))
    z_min = min(z[0] for z in zs) - spec.clearance
    z_max = max(z[1] for z in zs) + spec.clearance
    y_half = max(max(abs(a[0]) for a in axes) + max(g.ra for g in
                    [spec.gear(i, w) for i in range(len(spec.stages)) for w in ("pinion", "wheel")]),
                 20.0) + spec.clearance
    H = (z_max - z_min) + 2 * t
    W = 2 * y_half + 2 * t
    zc = 0.5 * (z_max + z_min)

    # ---------------- 箱体（筒体 + 两端轴承座） ----------------
    body = (cq.Workplane("YZ").rect(W, H, centered=(True, True)).extrude(outer_len)
            .translate((x0, 0, zc)))
    cavity = (cq.Workplane("YZ").rect(W - 2 * t, H - 2 * t, centered=(True, True))
              .extrude(inner_len).translate((x_in0, 0, zc)))
    housing = body.cut(cavity)
    # 轴承孔（只在两端端墙内切，直径比轴承外径大 1.2 mm 作为配合余量）
    for i, ax in enumerate(axes):
        D = bearings[i][1][1]
        for xa in (x0 - 1.0, x0 + outer_len - t_end - 1.0):
            housing = housing.cut(cq.Workplane("YZ").circle(D / 2 + 0.6).extrude(t_end + 2)
                                  .translate((xa + 1.0, ax[0], ax[1])))
    # 底脚（安装面）+ 4 个地脚螺栓孔
    foot_h, foot_w = 10.0, W + 16.0
    feet = (cq.Workplane("XY").box(outer_len * 0.8, foot_w, foot_h, centered=(True, True, False))
            .translate((x0 + outer_len / 2, 0, zc - H / 2 - foot_h)))
    housing = housing.union(feet)
    for fx in (-1, 1):
        for fy in (-1, 1):
            housing = housing.cut(cq.Workplane("XY").circle(4.5).extrude(foot_h + 2)
                                  .translate((x0 + outer_len / 2 + fx * outer_len * 0.28,
                                              fy * foot_w * 0.32, zc - H / 2 - foot_h)))
    asm.add(Part("箱体 Housing", housing, COLORS["housing"], "housing", "HT250"))

    # ---------------- 齿轮 ----------------
    for i in range(len(spec.stages)):
        for which, ax_i in (("pinion", i), ("wheel", i + 1)):
            g = spec.gear(i, which)
            other = axes[i + 1] if which == "pinion" else axes[i]
            shaft_d = shafts_d[ax_i]
            hub_len = 4.0 if which == "wheel" else 2.0
            shape = build_gear(g, bore_d=shaft_d, hub_len=hub_len,
                               keyway=KEYWAY if g.rf - 2.0 > shaft_d else None,
                               web_thickness=b[i] if which == "wheel" and g.rf > 55 else None)
            shape = rotate_y_to_x(shape).translate((gear_x[i], axes[ax_i][0], axes[ax_i][1]))
            # 相位：小轮齿正对对方，大轮齿槽正对对方
            ang = direction_angle(axes[ax_i], other)
            deg = tooth_phase(g.teeth, ang) if which == "pinion" else space_phase(g.teeth, ang)
            shape = spin_about_x(shape, axes[ax_i], deg)
            asm.add(Part(f"S{i+1} {which} z={g.teeth}", shape, COLORS["gear"], "gear"))

    # ---------------- 轴 ----------------
    for i, (ax, d) in enumerate(zip(axes, shafts_d)):
        steps = []
        # 轴承台肩：两侧各做一段 Ø(d+3) 的定位轴肩
        steps.append((x0 + t_end * 0.55, x0 + t_end * 1.25, d + 3))
        steps.append((x0 + outer_len - t_end * 1.25, x0 + outer_len - t_end * 0.55, d + 3))
        shaft = build_shaft(outer_len + 26, d, steps=steps,
                            keyway=None)
        shaft = shaft.translate((x0 - 13.0, ax[0], ax[1]))
        asm.add(Part(f"轴 {i+1}", shaft, COLORS["shaft"], "shaft"))

    # ---------------- 轴承 + 端盖 ----------------
    for i, ax in enumerate(axes):
        code, (d, D, B) = bearings[i]
        for side, xa in ((0, x0 + t_end - B - 1.0), (1, x0 + outer_len - t_end + 1.0)):
            brg = build_bearing(d, D, B).translate((xa, ax[0], ax[1]))
            asm.add(Part(f"轴承 {code} #{i+1}-{side+1}", brg, COLORS["bearing"], "bearing", "GCr15", side))
            cap = build_end_cover(d + 1.0, D + 16, 7.0, D + 10, 6.0, 4)
            x_cap = x0 - 7.0 if side == 0 else x0 + outer_len
            cap = cap.translate((x_cap, ax[0], ax[1]))
            asm.add(Part(f"端盖 Ø{D + 16} #{i+1}-{side+1}", cap, COLORS["cover"], "cover", "HT200", side))

    asm.meta.update({
        "outer_len": round(outer_len, 2),
        "inner_len": round(inner_len, 2),
        "W": round(W, 2), "H": round(H, 2), "t": t,
        "z_center": round(zc, 2),
        "gear_x": [round(x, 2) for x in gear_x],
        "x0": x0,
        "foot_h": foot_h,
    })
    return asm


def explode_offsets(asm: Assembly) -> dict[str, tuple[float, float, float]]:
    """爆炸图位移：箱体整体拉向一侧、端盖/轴承沿轴向外拉、两级齿轮错开。

    只让端盖"稍微挪一点"是看不出装配关系的——箱体必须让开，传动链才能露出来。
    """
    out = {}
    L = asm.meta["outer_len"]
    W = asm.meta["W"]
    for p in asm.parts:
        s = 1.0 if p.side == 1 else -1.0
        if p.kind == "housing":
            out[p.name] = (0.0, -W * 1.15, -L * 0.22)
        elif p.kind == "cover":
            out[p.name] = (s * L * 0.62, 0.0, 0.0)
        elif p.kind == "bearing":
            out[p.name] = (s * L * 0.30, 0.0, 0.0)
        elif p.kind == "gear":
            # 第一级向 -X、第二级向 +X，两级沿轴分开
            out[p.name] = (-L * 0.10, 0.0, 0.0) if p.name.startswith("S1") else (L * 0.12, 0.0, 0.0)
        elif p.kind == "shaft":
            out[p.name] = (0.0, 0.0, -L * 0.03)
        else:
            out[p.name] = (0.0, 0.0, 0.0)
    return out
