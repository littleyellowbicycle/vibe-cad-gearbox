"""报告层：把计算与几何结果写成 Markdown（这是招聘方能直接读的部分）。"""
from __future__ import annotations

import json
from pathlib import Path

from .model import Assembly
from .spec import TrainSpec

SIGMA_B_ALLOW = 240.0     # MPa，调质 42CrMo 的弯曲疲劳许用（筛选级取值）
SIGMA_H_ALLOW = 1200.0    # MPa，点蚀许用（调质+磨齿）


def stage_table(spec: TrainSpec) -> str:
    rows = ["| 级 | 小齿轮 z₁ | 大齿轮 z₂ | m | 变位 x₁/x₂ | b | 中心距 a | 传动比 i | 重合度 εα | 结果 |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for i in range(len(spec.stages)):
        m = spec.mesh(i)
        r = m.summary()
        p, w = r["pinion"], r["wheel"]
        ok = "✅" if r["ok"] else "⚠️"
        rows.append(
            f"| {i+1} | {p['z']} | {w['z']} | {spec.module:g} | {p['x']:+.2f} / {w['x']:+.2f} | "
            f"{p['b']:g} | {r['a']:.2f} | {r['ratio']:.2f} | {r['epsilon_alpha']:.3f} | {ok} |")
    return "\n".join(rows)


def strength_table(spec: TrainSpec) -> str:
    rows = ["| 级 | 圆周力 Ft (N) | 齿根弯曲 σF (MPa) | 许用 | 齿面接触 σH (MPa) | 许用 | 判定 |",
            "|---|---|---|---|---|---|---|"]
    for i in range(len(spec.stages)):
        r = spec.mesh(i).summary()
        b_ok = r["sigma_b_MPa"] <= SIGMA_B_ALLOW
        h_ok = r["sigma_H_MPa"] <= SIGMA_H_ALLOW
        mark = "✅ 通过" if (b_ok and h_ok) else "⚠️ 超限"
        rows.append(f"| {i+1} | {r['Ft_N']:.0f} | {r['sigma_b_MPa']:.1f} | {SIGMA_B_ALLOW:g} | "
                    f"{r['sigma_H_MPa']:.1f} | {SIGMA_H_ALLOW:g} | {mark} |")
    return "\n".join(rows)


def bom_table(asm: Assembly) -> str:
    rows = ["| 零件 | 类别 | 体积 (cm³) | 质量 (kg) | 材料 |", "|---|---|---|---|---|"]
    total = 0.0
    for p in asm.parts:
        v = p.volume_mm3 / 1000.0
        m = p.mass_kg
        total += m
        rows.append(f"| {p.name} | {p.kind} | {v:.2f} | {m:.3f} | {p.material} |")
    rows.append(f"| **合计** | | | **{total:.3f}** | |")
    return "\n".join(rows)


def write_spec_md(spec: TrainSpec, asm: Assembly, out: Path, images: dict[str, str]) -> Path:
    m1, m2 = spec.mesh(0), spec.mesh(1)
    issues = m1.interference + m2.interference
    warns = "\n".join(f"- ⚠️ {x}" for x in issues) if issues else "- ✅ 无根切、无啮合干涉、重合度达标"
    imgs = "\n".join(f"![{k}]({v})\n" for k, v in images.items())
    md = f"""# {spec.name}

> 由 `configs/*.json` 参数驱动生成，全部数值来自脚本计算，非手工填写。

## 1. 总体参数

| 项目 | 数值 |
|---|---|
| 模数 m | {spec.module:g} mm |
| 压力角 α | {spec.pressure_angle_deg:g}° |
| 总传动比 i | {spec.ratio:.3f} |
| 输入扭矩 / 转速 | {spec.torque_in_nm:g} N·m / {spec.rpm_in:g} r/min |
| 输出扭矩 / 转速 | {spec.total_torque_nm:.1f} N·m / {spec.rpm_in/spec.ratio:.1f} r/min |
| 三轴轴径 (计算) | {', '.join(f'Ø{d}' for d in spec.shaft_diameters())} mm |
| 轴承 | {', '.join(b[0] for b in spec.bearings())} |
| 箱体外形 (L×W×H) | {asm.meta['outer_len']:.1f} × {asm.meta['W']:.1f} × {asm.meta['H']:.1f} mm |
| 总质量 | {asm.total_mass_kg:.2f} kg |

## 2. 齿轮参数与啮合校核

{stage_table(spec)}

## 3. 强度初算（筛选级）

{strength_table(spec)}

> 说明：弯曲按 Lewis 齿形系数（AGMA 20° 全齿高查表插值）、接触按 Hertz 简化式，
> 用于**方案筛选**，不做最终校核（正式设计需按 GB/T 3480 计入动载、偏载、寿命系数）。

## 4. 结构检查

{warns}

## 5. BOM

{bom_table(asm)}

## 6. 图纸与模型

{imgs}
"""
    p = out / "spec.md"
    p.write_text(md, encoding="utf-8")
    (out / "metrics.json").write_text(
        json.dumps({"spec": spec.summary(), "mass_kg": round(asm.total_mass_kg, 3),
                    "meta": asm.meta, "bom": asm.mass_table()},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def write_comparison(specs: list[TrainSpec], asms: list[Assembly], out: Path) -> Path:
    rows = ["| 方案 | 模数 m | 级数配置 (z) | 总传动比 | 中心距 a₁/a₂ | 箱体容积 (L) | 总质量 (kg) | εα (级1/级2) |",
            "|---|---|---|---|---|---|---|---|"]
    for s, a in zip(specs, asms):
        zs = " × ".join(f"{st.z_pinion}/{st.z_wheel}" for st in s.stages)
        a1, a2 = s.mesh(0).a, s.mesh(1).a
        vol = a.meta["outer_len"] * a.meta["W"] * a.meta["H"] / 1e6
        rows.append(f"| {s.name} | {s.module:g} | {zs} | {s.ratio:.2f} | {a1:.1f} / {a2:.1f} | "
                    f"{vol:.3f} | {a.total_mass_kg:.2f} | "
                    f"{s.mesh(0).epsilon_alpha:.2f} / {s.mesh(1).epsilon_alpha:.2f} |")
    md = "# 参数方案对比\n\n同一套建模代码，只改 JSON 参数，得到不同设计：\n\n" + "\n".join(rows) + "\n"
    p = out / "comparison.md"
    p.write_text(md, encoding="utf-8")
    return p
