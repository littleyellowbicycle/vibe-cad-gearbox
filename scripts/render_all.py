"""全量重渲染（不重算 STEP）：修好深度方向后，把 6 张图全部重出。

    python scripts/render_all.py          # 全部方案
    python scripts/render_all.py --config configs/A_standard_i9.json
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from gearbox.model import build_assembly      # noqa: E402
from gearbox.scene import VIEWS, render_view  # noqa: E402
from gearbox.spec import TrainSpec            # noqa: E402

FILES = {
    "iso": "01_iso.png",
    "iso_cut": "02_iso_cut.png",
    "axial": "03_axial.png",
    "section": "04_section.png",
    "explode": "05_exploded.png",
    "detail": "06_detail.png",
}


def slug(name: str) -> str:
    keep = [c for c in name if c.isascii() and (c.isalnum() or c in "-_")]
    return "".join(keep).strip("-_") or "variant"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", nargs="*", default=None)
    args = ap.parse_args()
    cfgs = [Path(c) for c in args.config] if args.config else sorted((ROOT / "configs").glob("*.json"))
    for cfg in cfgs:
        spec = TrainSpec.from_json(cfg)
        asm = build_assembly(spec)
        out = ROOT / "out" / slug(cfg.stem) / "renders"
        print(f"=== {spec.name} ===")
        for key, fname in FILES.items():
            kw = dict(VIEWS[key])
            title = kw.pop("title", "")
            render_view(asm, out / fname, title=f"{spec.name} · {title}",
                        subtitle="CadQuery + 软光栅", **kw)


if __name__ == "__main__":
    main()
