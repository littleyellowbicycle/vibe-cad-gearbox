"""作品集"数学层"配图：单齿渐开线齿廓 + 特征圆 + 关键量标注。

用系统 python（有 matplotlib）跑：
    python portfolio/fig_profile.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle

from gearbox.gear import Gear

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 11

OUT = ROOT / "portfolio" / "img"
OUT.mkdir(parents=True, exist_ok=True)

g = Gear(module=2.0, teeth=17, x=0.10, face_width=20, name="S1 小齿轮")
pts = g.profile_points(flank_samples=40)

fig, ax = plt.subplots(figsize=(7.0, 6.0), dpi=240)
ax.set_facecolor("#fbfbfc")
fig.patch.set_facecolor("#fbfbfc")

# 齿廓
ax.fill(pts[:, 0], pts[:, 1], color="#c69868", alpha=0.30, lw=0)
ax.plot(pts[:, 0], pts[:, 1], color="#6b4a2a", lw=1.1)

# 特征圆
circles = [
    (g.r, "#c0392b", (0, (6, 3)), f"分度圆 d={g.d:.1f}"),
    (g.rb, "#2980b9", (0, (2, 3)), f"基圆 db={2*g.rb:.1f}"),
    (g.rf, "#7f8c8d", (0, (6, 2, 1, 2)), f"齿根圆 df={2*g.rf:.1f}"),
    (g.tip_radius_effective(), "#2c3e50", (0, (10, 3)), f"齿顶圆 da={2*g.tip_radius_effective():.1f}"),
]
for r, c, ls, lab in circles:
    ax.add_patch(Circle((0, 0), r, fill=False, ec=c, lw=1.2, ls=ls, label=lab))

# 单齿的渐开线展开示意（从基圆切点拉一条切线）
t = math.radians(38)
bx, by = g.rb * math.cos(t), g.rb * math.sin(t)
ex, ey = bx + g.rb * math.tan(t) * (-math.sin(t)), by + g.rb * math.tan(t) * math.cos(t)
ax.plot([bx, ex], [by, ey], color="#8e44ad", lw=1.0, ls=":")
ax.annotate("渐开线由基圆切线\n纯滚动展开生成", xy=((bx + ex) / 2, (by + ey) / 2),
            xytext=(6, 15), fontsize=8.6, color="#8e44ad",
            arrowprops=dict(arrowstyle="->", color="#8e44ad", lw=0.8))

ax.add_patch(Circle((0, 0), 20 / 2, fill=False, ec="#34495e", lw=1.1, ls="-"))
ax.text(0, -1.2, "内孔 Ø20", ha="center", va="center", fontsize=8.4, color="#34495e")

ax.plot([-g.ra * 1.12, g.ra * 1.12], [0, 0], color="#2c3e50", lw=0.7, ls=(0, (18, 4, 3, 4)))
ax.plot([0, 0], [-g.ra * 1.12, g.ra * 1.12], color="#2c3e50", lw=0.7, ls=(0, (18, 4, 3, 4)))

ax.set_aspect("equal")
lim = g.ra * 1.16
ax.set_xlim(-lim, lim)
ax.set_ylim(-lim, lim)
ax.axis("off")
ax.set_title(f"渐开线齿廓 · m={g.module:g}  z={g.teeth}  x={g.x:+.2f}  α={g.alpha_deg:g}°",
             fontsize=12, color="#1f2933", pad=10)
ax.legend(loc="lower right", fontsize=8, frameon=False, bbox_to_anchor=(1.02, -0.02))

fig.tight_layout()
out = OUT / "fig_involute.png"
fig.savefig(out, facecolor=fig.get_facecolor(), bbox_inches="tight")
print(f"  [img] {out.name}")
