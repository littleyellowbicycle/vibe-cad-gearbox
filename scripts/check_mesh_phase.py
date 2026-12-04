"""用布尔求交量测两轮齿的穿透体积，扫描相位找出真正"齿对齿槽"的角度。

为什么需要这个脚本
------------------
装配图最容易出的一类错是**齿相位**：齿轮都造对了，但摆在一起互相咬穿。
渲染图上很像"齿面交叉"，肉眼很难判断到底是相位错还是共面 z-fighting。
所以让几何自己回答：对两轮实体做布尔求交，穿透体积 ≈ 0 的那个相位就是对的。

用法：
    python scripts/check_mesh_phase.py            # 用 configs/A_standard_i9.json
    python scripts/check_mesh_phase.py configs/B_compact_i12.json
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gearbox.model import build_assembly
from gearbox.spec import TrainSpec
from gearbox.solids import build_gear, rotate_y_to_x, spin_about_x


def penetration(pinion, wheel, a: float, deg: float) -> float:
    w = spin_about_x(wheel, (0.0, -a), deg)
    try:
        return abs(pinion.intersect(w).val().Volume())
    except Exception:
        return float("nan")


def main() -> int:
    cfg = sys.argv[1] if len(sys.argv) > 1 else "configs/A_standard_i9.json"
    spec = TrainSpec.from_json(cfg)
    ax = spec.axis_positions()
    d = spec.shaft_diameters()
    a1 = spec.mesh(0).a

    pin = rotate_y_to_x(build_gear(spec.gear(0, "pinion"), bore_d=d[0], hub_len=2, keyway=None))
    whe_base = build_gear(spec.gear(0, "wheel"), bore_d=d[1], hub_len=4, keyway=None)

    print(f"{spec.name} | 中心距 a1 = {a1:.3f} mm | 大轮齿距 = {360/spec.stages[0].z_wheel:.3f}°")
    pitch = 360.0 / spec.stages[0].z_wheel
    results = []
    for k in range(11):
        deg = -pitch / 2 + k * pitch / 10
        v = penetration(pin, whe_base, a1, deg)
        results.append((v, deg))
        print(f"  deg={deg:+7.3f}  穿透体积={v:9.3f} mm³")

    best = min(results)
    print(f"\n最优相位 deg={best[1]:+.4f}  穿透={best[0]:.3f} mm³")
    print("结论：装配相位" + ("正确 ✅" if best[0] < 5.0 else "需要修正 ⚠️"))
    return 0 if best[0] < 5.0 else 1


if __name__ == "__main__":
    sys.exit(main())
