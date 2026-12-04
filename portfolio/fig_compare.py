"""作品集配图：三方案对比（质量 / 箱体容积 / 传动比），数据从 metrics.json 读。"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "portfolio" / "img"
OUT.mkdir(parents=True, exist_ok=True)

keys = [("A_standard_i9", "A 标准型"), ("B_compact_i12", "B 紧凑高传动比"), ("C_inline_i9", "C 同轴输出")]
names, mass, vol, ratio = [], [], [], []
for d, label in keys:
    m = json.loads((ROOT / "out" / d / "metrics.json").read_text(encoding="utf-8"))
    meta = m["meta"]
    names.append(label)
    mass.append(m["mass_kg"])
    vol.append(meta["outer_len"] * meta["W"] * meta["H"] / 1e6)
    ratio.append(m["spec"]["total_ratio"])

fig, axes = plt.subplots(1, 2, figsize=(11.0, 3.5), dpi=200)
fig.patch.set_facecolor("#ffffff")
colors = ["#b06a2c", "#37576e", "#8a8f96"]

for ax, vals, title, unit, fmt in (
    (axes[0], mass, "总质量", "kg", "{:.2f}"),
    (axes[1], vol, "箱体外形容积", "L", "{:.2f}"),
):
    bars = ax.bar(names, vals, color=colors, width=0.56, zorder=3)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + max(vals) * 0.03, fmt.format(v),
                ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#1f2933")
    ax.set_title(f"{title}（{unit}）", fontsize=11, color="#3d4650", pad=8)
    ax.set_ylim(0, max(vals) * 1.22)
    ax.grid(axis="y", color="#e8ebef", lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#cfd5dc")
    ax.tick_params(colors="#5d6672", labelsize=8.6, length=0)
    ax.set_yticks([])

fig.text(0.5, -0.04,
         "同一套代码、只改 JSON：B 用更小模数把质量压掉 36%，同时把传动比从 9.0 提到 12.6",
         ha="center", fontsize=9.2, color="#77808c")
fig.tight_layout()
out = OUT / "fig_compare.png"
fig.savefig(out, facecolor="white", bbox_inches="tight")
print(f"  [img] {out.name}  mass={mass} vol={[round(v,2) for v in vol]} ratio={ratio}")
