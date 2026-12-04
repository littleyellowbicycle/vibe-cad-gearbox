"""场景层：三角化 + 出图（等轴测 / 正面 / 剖视 / 爆炸）。

渲染用的是 render.py 里的软光栅，不需要 OpenGL；同一套代码在 CI 上也能出图。
"""
from __future__ import annotations

import math
from pathlib import Path

import cadquery as cq
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .model import Assembly, explode_offsets
from .render import Render

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\msyhl.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _font(size: int):
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def tessellate(part, tol=0.25, ang=0.22) -> tuple[np.ndarray, np.ndarray]:
    verts, tris = part.shape.val().tessellate(tol, ang)
    v = np.array([[p.x, p.y, p.z] for p in verts], dtype=float) if not isinstance(verts, np.ndarray) else verts
    f = np.array([list(t)[:3] for t in tris], dtype=int) if not isinstance(tris, np.ndarray) else tris
    return v, f


def _caption(img: Image.Image, title: str, subtitle: str) -> Image.Image:
    """在图片底部压一条浅色信息带（作品集里比纯图更能说明问题）。"""
    pad = 56
    out = Image.new("RGB", (img.width, img.height + pad), (250, 250, 252))
    out.paste(img, (0, 0))
    d = ImageDraw.Draw(out)
    d.text((26, img.height + 12), title, font=_font(22), fill=(28, 36, 48))
    if subtitle:
        f = _font(15)
        w = d.textlength(subtitle, font=f)
        d.text((out.width - w - 26, img.height + 18), subtitle, font=f, fill=(110, 120, 132))
    d.line([(0, img.height), (img.width, img.height)], fill=(226, 228, 233), width=1)
    return out


def stage_contact(asm: Assembly, stage: int = 0) -> tuple[float, float, float]:
    """第 stage 级齿轮副的啮合节点坐标（用来给细节图对焦）。"""
    axes = asm.spec.axis_positions()
    (y0, z0), (y1, z1) = axes[stage], axes[stage + 1]
    x = asm.meta["gear_x"][stage] + asm.spec.stages[stage].face_width / 2
    return (x, 0.5 * (y0 + y1), 0.5 * (z0 + z1))


def render_view(asm: Assembly, path, direction, *, size=(1500, 1050),
                explode=False, hide_kinds=(), only_kinds=(), match: str | None = None,
                zoom=1.0, section_y0: float | None = None, section_x0: float | None = None,
                tol=0.25, title="", subtitle="", offsets=None,
                focus_stage: int | None = None, span: float | None = None,
                depth_gt: bool = True):
    parts = asm.parts
    if only_kinds:
        parts = [p for p in parts if p.kind in only_kinds]
    if match:
        parts = [p for p in parts if match in p.name]
    parts = [p for p in parts if p.kind not in hide_kinds]

    cache: list[tuple] = []
    soff = explode_offsets(asm) if explode else {}
    if offsets:
        soff.update(offsets)
    all_v = []
    for p in parts:
        shape = p
        if (section_y0 is not None or section_x0 is not None) and p.kind in ("housing", "cover"):
            # 剖切只切箱体与端盖，齿轮保留完整形态
            if section_x0 is not None:
                # 沿 X 切掉前端墙：相机在 -X，切掉近侧端盖与端墙，直接看进箱内
                x_cut = (asm.meta["gear_x"][0] + 1.0) if section_x0 == "front" else float(section_x0)
                box = (cq.Workplane("XY").box(4000, 3000, 3000, centered=(True, True, True))
                       .translate((x_cut + 2000, 0, 0)))
            else:
                # 沿 Y 切掉一半（纵向剖）：相机在 -Y 一侧，保留 +Y 半边才看得进箱内
                box = (cq.Workplane("XY").box(4000, 1600, 3000, centered=(True, True, True))
                       .translate((0, section_y0 + 800, 0)))
            shape = type(p)(p.name, p.shape.intersect(box), p.color, p.kind, p.material, p.side)
        try:
            v, f = tessellate(shape, tol)
        except Exception as e:
            print(f"  [warn] tessellate {p.name}: {e}")
            continue
        if len(f) == 0:
            continue
        v = v + np.array(soff.get(p.name, (0.0, 0.0, 0.0)))
        cache.append((p, v, f))
        all_v.append(v)

    if not cache:
        raise RuntimeError("no geometry to render")

    allv = np.vstack(all_v)
    r = Render(*size, ssaa=2, depth_gt=depth_gt)
    focus = stage_contact(asm, focus_stage) if focus_stage is not None else None
    r.set_camera(allv, np.asarray(direction, dtype=float), zoom=zoom,
                 focus=focus, span=span)
    for p, v, f in cache:
        r.add_mesh(v, f, p.color, cull=False)
    img = r.to_image()
    if title:
        img = _caption(img, title, subtitle)
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, optimize=True)
    print(f"  [img ] {out.name}  tris={sum(len(c[2]) for c in cache)}  {img.width}x{img.height}")
    return out


VIEWS = {
    "iso":      dict(direction=(1.25, -1.75, 0.95), title="总装 · 等轴测"),
    "iso_cut":  dict(direction=(1.35, -1.55, 0.95), section_y0=0.0, title="剖切总装 · 内部传动"),
    "axial":    dict(direction=(-1.0, 0.17, 0.085), match="S1 ", zoom=1.15,
                     title="第一级齿轮副 · 啮合状态"),
    "section":  dict(direction=(-1.0, 0.10, 0.06), section_x0="front",
                     title="箱内传动 · 剖视"),
    "explode":  dict(direction=(1.15, -1.9, 0.95), explode=True, title="爆炸图 · 零件构成"),
    "detail":   dict(direction=(-1.0, 0.17, -0.11), match="S1 ", focus_stage=0, span=90,
                     title="齿形细节 · 渐开线啮合"),
}
