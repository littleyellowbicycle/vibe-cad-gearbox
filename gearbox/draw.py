"""二维输出：DXF（零依赖手写）+ SVG 工程图。

不引 ezdxf 是有意的：DXF 的 ENTITIES 段足够简单，
自己写一个 60 行的写出器，反而让"AI 写的 CAD 二次开发脚本"这件事更透明。
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from .gear import Gear


def write_dxf(polylines: list[tuple[str, np.ndarray]], path: str | Path,
              closed: bool = True) -> Path:
    """写 R12 版 DXF：每条 (图层名, Nx2 点集) 变成一条 POLYLINE。"""
    out: list[str] = []
    add = out.append
    add("0"); add("SECTION"); add("2"); add("HEADER")
    add("9"); add("$ACADVER"); add("1"); add("AC1009")
    add("0"); add("ENDSEC")
    add("0"); add("SECTION"); add("2"); add("ENTITIES")
    for layer, pts in polylines:
        pts = np.asarray(pts, dtype=float)
        add("0"); add("POLYLINE"); add("8"); add(layer)
        add("66"); add("1")            # 后跟 VERTEX
        add("70"); add("1" if closed else "0")
        add("10"); add("0.0"); add("20"); add("0.0"); add("30"); add("0.0")
        for x, y in pts:
            add("0"); add("VERTEX"); add("8"); add(layer)
            add("10"); add(f"{x:.5f}"); add("20"); add(f"{y:.5f}"); add("30"); add("0.0")
        add("0"); add("SEQEND"); add("8"); add(layer)
    add("0"); add("ENDSEC"); add("0"); add("EOF")
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\r\n".join(out) + "\r\n", encoding="ascii")
    return p


def circle_poly(r: float, n: int = 180, cx: float = 0.0, cy: float = 0.0) -> np.ndarray:
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.column_stack([cx + r * np.cos(t), cy + r * np.sin(t)])


def gear_dxf(g: Gear, path, bore_d: float = 0.0) -> Path:
    """齿廓 + 分度圆 + 基圆 + 内孔的 DXF（可直接进激光/线切割）。"""
    lines = [("PROFILE", g.profile_points(flank_samples=18))]
    lines.append(("PITCH", circle_poly(g.r)))
    lines.append(("BASE", circle_poly(g.rb)))
    lines.append(("TIP", circle_poly(g.tip_radius_effective())))
    if bore_d > 0:
        lines.append(("BORE", circle_poly(bore_d / 2)))
    return write_dxf(lines, path)


# --------------------------------------------------------------------------- #
# SVG：一张带标注的齿廓工程图
# --------------------------------------------------------------------------- #
def gear_svg(g: Gear, path, bore_d: float = 0.0, stage: str = "") -> Path:
    pts = g.profile_points(flank_samples=18)
    r_max = g.ra * 1.18
    size = 760
    s = size / (2 * r_max)

    def X(x):
        return size / 2 + x * s

    def Y(y):
        return size / 2 - y * s

    d_attr = " ".join(f"{X(x):.2f},{Y(y):.2f}" for x, y in pts)
    circles = [
        (g.r, "#c0392b", "4 4", "分度圆 d"),
        (g.rb, "#7f8c8d", "2 6", "基圆 db"),
        (g.rf, "#95a5a6", "6 3", "齿根圆 df"),
        (g.tip_radius_effective(), "#2c3e50", "10 4", "齿顶圆 da"),
    ]
    circ_svg = "\n".join(
        f'<circle cx="{size/2:.1f}" cy="{size/2:.1f}" r="{r*s:.2f}" fill="none" '
        f'stroke="{c}" stroke-width="1" stroke-dasharray="{dash}"/>'
        for r, c, dash, _ in circles)

    bore_svg = (f'<circle cx="{size/2:.1f}" cy="{size/2:.1f}" r="{bore_d/2*s:.2f}" '
                f'fill="none" stroke="#34495e" stroke-width="1.5"/>') if bore_d else ""

    rows = [
        ("模数 m", f"{g.module:g} mm"),
        ("齿数 z", f"{g.teeth}"),
        ("压力角 α", f"{g.alpha_deg:g}°"),
        ("变位系数 x", f"{g.x:+.2f}"),
        ("分度圆 d", f"{g.d:.2f} mm"),
        ("齿顶圆 da", f"{g.tip_radius_effective()*2:.2f} mm"),
        ("齿根圆 df", f"{g.rf*2:.2f} mm"),
        ("基圆 db", f"{g.rb*2:.2f} mm"),
        ("齿宽 b", f"{g.face_width:.1f} mm"),
        ("分度圆齿厚 s", f"{g.s_ref:.2f} mm"),
    ]
    table = "\n".join(
        f'<text x="16" y="{60 + i*20}" class="kv">{k}</text>'
        f'<text x="150" y="{60 + i*20}" class="vv">{v}</text>'
        for i, (k, v) in enumerate(rows))

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{size + 300}" height="{size + 70}" viewBox="0 0 {size + 300} {size + 70}">
  <style>
    .bg {{ fill: #fbfbfc; }}
    .kv {{ font: 13px "Segoe UI", sans-serif; fill: #5b6672; }}
    .vv {{ font: 13px Consolas, monospace; fill: #1f2933; }}
    .t  {{ font: 600 16px "Segoe UI", sans-serif; fill: #1f2933; }}
    .s  {{ font: 12px "Segoe UI", sans-serif; fill: #7b8794; }}
    .lab{{ font: 11px Consolas, monospace; fill: #5b6672; }}
  </style>
  <rect class="bg" x="0" y="0" width="{size + 300}" height="{size + 70}"/>
  <g transform="translate(0,34)">
    {circ_svg}
    {bore_svg}
    <line x1="{size/2 - g.ra*1.14*s:.1f}" y1="{size/2}" x2="{size/2 + g.ra*1.14*s:.1f}" y2="{size/2}" stroke="#2c3e50" stroke-width="0.8" stroke-dasharray="18 4 3 4"/>
    <line x1="{size/2}" y1="{size/2 - g.ra*1.14*s:.1f}" x2="{size/2}" y2="{size/2 + g.ra*1.14*s:.1f}" stroke="#2c3e50" stroke-width="0.8" stroke-dasharray="18 4 3 4"/>
    <polygon points="{d_attr}" fill="#f4e7d3" fill-opacity="0.85" stroke="#2c3e50" stroke-width="0.9"/>
    <text x="{size/2 - 40}" y="{size - 8}" class="lab">{stage or g.name}</text>
  </g>
  <g transform="translate({size + 6}, 0)">
    <text x="10" y="26" class="t">齿轮参数表</text>
    <text x="10" y="44" class="s">标准渐开线直齿 · ISO 53 基本齿条</text>
    {table}
  </g>
</svg>'''
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(svg, encoding="utf-8")
    return p
