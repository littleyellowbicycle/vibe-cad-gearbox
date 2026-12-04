"""生成作品集"过程页"要用的三组对照图：失败态 vs 修复态。

三组都是当时真实发生过的错误，这里用同样的相机重新复现一遍——
不是画示意图，是同一套代码把 bug 重新跑出来。

    python portfolio/fig_failures.py        # 用 .venv 的 python 跑
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import cadquery as cq
import numpy as np

from gearbox.gear import Gear
from gearbox.model import build_assembly
from gearbox.render import Render
from gearbox.scene import tessellate
from gearbox.solids import build_gear, rotate_y_to_x, spin_about_x
from gearbox.spec import TrainSpec

OUT = ROOT / "portfolio" / "img"
OUT.mkdir(parents=True, exist_ok=True)

CAM = np.array([-1.0, 0.17, -0.11])
COL_GEAR = (198, 152, 104)
COL_HOUS = (92, 122, 142)


def shot(parts, path, direction=CAM, size=(1100, 1100), focus=None, span=52.0,
         tol=0.18, depth_gt=True):
    """parts: [(Workplane, rgb), ...]"""
    r = Render(*size, ssaa=2, bg=(252, 252, 253), depth_gt=depth_gt)
    vs, fs = [], []
    for shape, color in parts:
        v, f = tessellate(type("P", (), {"shape": shape})(), tol)
        if len(f) == 0:
            continue
        vs.append((v, f, color))
    allv = np.vstack([v for v, _, _ in vs])
    r.set_camera(allv, direction, focus=focus, span=span)
    for v, f, c in vs:
        r.add_mesh(v, f, c, cull=False)
    img = r.to_image()
    img.save(path, optimize=True)
    print(f"  [img] {Path(path).name}  tris={sum(len(f) for _, f, _ in vs)}")


# --------------------------------------------------------------------------- #
# 1) 键槽切得太深 —— 小齿轮的齿圈被切穿
# --------------------------------------------------------------------------- #
def keyway_pair():
    g = Gear(2.0, 17, x=0.10, face_width=20, name="S1 pinion")
    clean = build_gear(g, bore_d=20, hub_len=2, keyway=None)
    # 复现原 bug：矩形从孔壁开始量，却写成了 bore_d/2 + t，于是多切半个孔径
    bug = (cq.Workplane("XY").box(6.0, 20 / 2 + 3.5, 40, centered=(True, False, False))
           .translate((0, 10, -8)))
    broken = clean.cut(bug)
    good = build_gear(g, bore_d=20, hub_len=2, keyway=(6.0, 3.5))
    cam_focus = (0, 0, 10)                       # 齿轮沿 X 展开 [0,20]，取中点
    front = (-1.0, 0.06, 0.04)                   # 接近正视：齿圈被切穿最清楚
    shot([(rotate_y_to_x(broken), COL_GEAR)], OUT / "p_keyway_bad.png",
         direction=front, focus=cam_focus, span=46)
    shot([(rotate_y_to_x(good), COL_GEAR)], OUT / "p_keyway_good.png",
         direction=front, focus=cam_focus, span=46)


# --------------------------------------------------------------------------- #
# 2) 深度缓冲方向反了 —— 渲染出来的是物体内表面
# --------------------------------------------------------------------------- #
def depth_pair():
    """必须用剖切场景对比：整机外壳会把差别盖住，只有切开才看得出
    "一个能看到齿轮、一个只能看到内表面"。"""
    from gearbox.scene import render_view

    spec = TrainSpec.from_json(ROOT / "configs" / "A_standard_i9.json")
    asm = build_assembly(spec)
    kw = dict(direction=(1.35, -1.55, 0.95), section_y0=0.0, size=(1100, 800), tol=0.4)
    render_view(asm, OUT / "p_depth_bad.png", depth_gt=False, **kw)
    render_view(asm, OUT / "p_depth_good.png", depth_gt=True, **kw)


# --------------------------------------------------------------------------- #
# 3) 齿相位差半个齿距 —— 两轮互相咬穿
# --------------------------------------------------------------------------- #
def phase_pair():
    spec = TrainSpec.from_json(ROOT / "configs" / "A_standard_i9.json")
    a1 = spec.mesh(0).a
    d = spec.shaft_diameters()
    pin = rotate_y_to_x(build_gear(spec.gear(0, "pinion"), bore_d=d[0], hub_len=2, keyway=None))
    whe = build_gear(spec.gear(0, "wheel"), bore_d=d[1], hub_len=4, keyway=None)
    pitch = 360.0 / spec.stages[0].z_wheel
    focus = (10.0, 0.0, -a1 / 2)

    bad_wheel = spin_about_x(rotate_y_to_x(whe).translate((0, 0, -a1)), (0.0, -a1), pitch / 2)
    good_wheel = spin_about_x(rotate_y_to_x(whe).translate((0, 0, -a1)), (0.0, -a1), 0.0)
    for tag, w in (("bad", bad_wheel), ("good", good_wheel)):
        shot([(pin, COL_GEAR), (w, COL_GEAR)], OUT / f"p_phase_{tag}.png",
             focus=focus, span=78)


if __name__ == "__main__":
    print("复现失败态 …")
    keyway_pair()
    depth_pair()
    phase_pair()
