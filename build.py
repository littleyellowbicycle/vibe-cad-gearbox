#!/usr/bin/env python
"""一键构建：读 configs/*.json → 算 → 建模 → 出图 → 出图纸 → 出报告。

    python build.py                 # 全部方案，含渲染
    python build.py --no-render     # 只出 STEP/STL/DXF/报告（CI 用，快）
    python build.py --only configs/A_standard_i9.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from gearbox.model import build_assembly           # noqa: E402
from gearbox.report import write_comparison, write_spec_md   # noqa: E402
from gearbox.draw import gear_dxf, gear_svg        # noqa: E402
from gearbox.spec import TrainSpec                 # noqa: E402


def slug(name: str) -> str:
    keep = [c for c in name if c.isascii() and (c.isalnum() or c in "-_")]
    s = "".join(keep).strip("-_")
    return s or "variant"


def export_all(spec: TrainSpec, asm, out: Path, render: bool) -> dict[str, str]:
    import cadquery as cq

    (out / "step").mkdir(parents=True, exist_ok=True)
    (out / "stl").mkdir(parents=True, exist_ok=True)
    (out / "dxf").mkdir(parents=True, exist_ok=True)
    (out / "svg").mkdir(parents=True, exist_ok=True)

    # ---- 整机 STEP（带颜色）----
    assy = cq.Assembly(name=slug(spec.name))
    for p in asm.parts:
        assy.add(p.shape, name=p.name, color=cq.Color(*(c / 255 for c in p.color)))
    asm_step = out / "step" / "assembly.step"
    t0 = time.time()
    assy.save(str(asm_step), exportType="STEP")
    print(f"  [step] assembly.step {time.time()-t0:.1f}s")

    # ---- 单件 STEP + STL ----
    for p in asm.parts:
        fn = slug(p.name) or "part"
        cq.exporters.export(p.shape, str(out / "step" / f"{fn}.step"))
        cq.exporters.export(p.shape, str(out / "stl" / f"{fn}.stl"))

    # ---- 齿轮 DXF / SVG ----
    images = {}
    for i in range(len(spec.stages)):
        for which, ax_i in (("pinion", i), ("wheel", i + 1)):
            g = spec.gear(i, which)
            tag = f"S{i+1}_{which}_z{g.teeth}"
            gear_dxf(g, out / "dxf" / f"{tag}.dxf", bore_d=spec.shaft_diameters()[ax_i])
            gear_svg(g, out / "svg" / f"{tag}.svg", bore_d=spec.shaft_diameters()[ax_i],
                     stage=f"第{i+1}级 {'小' if which=='pinion' else '大'}齿轮  z={g.teeth}")
            images[f"S{i+1} {which}"] = f"../svg/{tag}.svg"

    # ---- 渲染 ----
    if render:
        from gearbox.scene import VIEWS, render_view
        files = {"iso": "01_iso.png", "iso_cut": "02_iso_cut.png", "axial": "03_axial.png",
                 "section": "04_section.png", "explode": "05_exploded.png",
                 "detail": "06_detail.png"}
        for key, fname in files.items():
            kw = dict(VIEWS[key])
            title = kw.pop("title", "")
            try:
                render_view(asm, out / "renders" / fname, title=f"{spec.name} · {title}",
                            subtitle="CadQuery + 软光栅", **kw)
                images[fname.replace('.png', '')] = f"../renders/{fname}"
            except Exception as e:
                print(f"  [warn] render {key}: {e}")
    return images


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--out", default="out")
    args = ap.parse_args()

    cfgs = sorted((ROOT / "configs").glob("*.json"))
    if args.only:
        cfgs = [Path(c) for c in args.only]

    out_root = ROOT / args.out
    specs, asms = [], []
    t_all = time.time()
    for cfg in cfgs:
        spec = TrainSpec.from_json(cfg)
        d = out_root / slug(cfg.stem)
        d.mkdir(parents=True, exist_ok=True)
        print(f"\n=== {spec.name} ===")
        t0 = time.time()
        asm = build_assembly(spec)
        print(f"  parts={len(asm.parts)}  mass={asm.total_mass_kg:.2f} kg  "
              f"build={time.time()-t0:.1f}s")
        images = export_all(spec, asm, d, render=not args.no_render)
        write_spec_md(spec, asm, d, images)
        specs.append(spec)
        asms.append(asm)

    if len(specs) > 1:
        write_comparison(specs, asms, out_root)
    print(f"\n完成：{len(specs)} 个方案，用时 {time.time()-t_all:.1f}s → {out_root}")


if __name__ == "__main__":
    main()
