"""纯 numpy 软光栅渲染器：把三角网格渲染成 PNG。

为什么不用 OpenGL / VTK：服务器、CI、无显卡的笔记本跑 CAD 出图，
一有 GL 上下文就废。软光栅只依赖 numpy + Pillow，在 GitHub Actions 上照样出图。

功能：正交/透视投影、Z-buffer、双光源平面着色、深度不连续描边（得到 CAD 线框感）。
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

UP_DEFAULT = np.array([0.0, 0.0, 1.0])


def normalize(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v)
    return v / n if n > 0 else v


def look_basis(direction: np.ndarray, up: np.ndarray = UP_DEFAULT):
    """direction: 由物体指向相机的单位向量。返回 (right, up_cam, cam_dir)。"""
    c = normalize(np.asarray(direction, dtype=float))
    if abs(np.dot(c, normalize(up))) > 0.999:
        up = np.array([0.0, 1.0, 0.0])
    right = normalize(np.cross(up, c))
    up_cam = normalize(np.cross(c, right))
    return right, up_cam, c


def shade(normals: np.ndarray, base_rgb, key=np.array([0.45, -0.35, 0.82]),
          fill=np.array([-0.75, 0.55, 0.2]), ambient=0.34) -> np.ndarray:
    """把面法向映射成颜色（双光源 + 环境光）。"""
    n = normals / (np.linalg.norm(normals, axis=1, keepdims=True) + 1e-12)
    k = normalize(key)
    f = normalize(fill)
    lam = np.clip(n @ k, 0, None) * 0.72 + np.clip(n @ f, 0, None) * 0.30
    inten = np.clip(ambient + lam, 0.0, 1.35)
    base = np.asarray(base_rgb, dtype=float) / 255.0
    rgb = np.clip(base[None, :] * inten[:, None], 0, 1)
    return (rgb * 255).astype(np.uint8)


class Render:
    """一次渲染的中间结果，可复用于合成与导出。

    depth_gt=True 为正确行为（投影 z 越大 = 离相机越近）。
    置为 False 可复现修正前的错误行为（渲染出物体内表面），仅供教学/复盘截图使用。
    """

    def __init__(self, width=1400, height=1000, ssaa=2, bg=(247, 247, 249),
                 depth_gt: bool = True):
        self.w = width
        self.h = height
        self.ssaa = ssaa
        self.bg = np.array(bg, dtype=np.float32)
        self.depth_gt = depth_gt
        self.W = width * ssaa
        self.H = height * ssaa
        # 深度缓冲初始为 -inf：投影 z 越大 = 离相机越近，所以"更大"才通过测试
        self.depth = np.full((self.H, self.W),
                             -np.inf if depth_gt else np.inf, dtype=np.float32)
        self.color = np.tile(self.bg, (self.H, self.W, 1)).astype(np.float32)
        self._rng = None
        self._proj = None

    # -- 相机 --------------------------------------------------------------- #
    def set_camera(self, verts_all: np.ndarray, direction, margin=0.06, zoom=1.0,
                   focus=None, span=None):
        """focus: 世界坐标视点（默认取包围盒中心）；span: 视场宽度(mm)，默认按包围盒。"""
        right, up_cam, c = look_basis(np.asarray(direction, dtype=float))
        xs = verts_all @ right
        ys = verts_all @ up_cam
        zs = verts_all @ c
        if focus is not None:
            f = np.asarray(focus, dtype=float)
            cx, cy = float(f @ right), float(f @ up_cam)
        else:
            cx, cy = 0.5 * (xs.max() + xs.min()), 0.5 * (ys.max() + ys.min())
        span_x = max(xs.max() - xs.min(), 1e-6)
        span_y = max(ys.max() - ys.min(), 1e-6)
        aspect = self.W / self.H
        if span is not None:
            scale = min(self.W, self.H) * (1 - 2 * margin) / span * zoom
        elif span_x / span_y > aspect:
            scale = self.W * (1 - 2 * margin) / span_x * zoom
        else:
            scale = self.H * (1 - 2 * margin) / span_y * zoom
        self._proj = (right, up_cam, c, cx, cy, scale, self.W / 2, self.H / 2, zs.min())

    def project(self, verts: np.ndarray):
        right, up_cam, c, cx, cy, scale, ox, oy, zmin = self._proj
        x = (verts @ right - cx) * scale + ox
        y = -(verts @ up_cam - cy) * scale + oy
        z = verts @ c - zmin + 1.0
        return np.column_stack([x, y, z])

    # -- 光栅化 ------------------------------------------------------------- #
    def add_mesh(self, verts: np.ndarray, faces: np.ndarray, color,
                 alpha=1.0, cull=True):
        """verts (N,3) 世界坐标，faces (M,3) 顶点索引。

        着色法向在世界系算（光照才对），朝向由屏幕系叉积符号决定（背面剔除才对）。
        """
        p = self.project(verts)
        tri = p[faces]                                    # (M,3,3) 屏幕系
        scr_n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        front = scr_n[:, 2] > 0                            # 屏幕 z 指向相机
        if cull:
            keep = front
            if not keep.any():
                return
            tri, faces = tri[keep], faces[keep]
            front = np.ones(len(tri), dtype=bool)
        wv = verts[faces]
        normals = np.cross(wv[:, 1] - wv[:, 0], wv[:, 2] - wv[:, 0])
        sign = np.where(front, 1.0, -1.0)[:, None]
        cols = shade(normals * sign, color)

        x0 = np.floor(tri[:, :, 0].min(1)).astype(int)
        x1 = np.ceil(tri[:, :, 0].max(1)).astype(int)
        y0 = np.floor(tri[:, :, 1].min(1)).astype(int)
        y1 = np.ceil(tri[:, :, 1].max(1)).astype(int)
        np.clip(x0, 0, self.W - 1, out=x0)
        np.clip(x1, 0, self.W - 1, out=x1)
        np.clip(y0, 0, self.H - 1, out=y0)
        np.clip(y1, 0, self.H - 1, out=y1)
        area = ((tri[:, 1, 0] - tri[:, 0, 0]) * (tri[:, 2, 1] - tri[:, 0, 1])
                - (tri[:, 2, 0] - tri[:, 0, 0]) * (tri[:, 1, 1] - tri[:, 0, 1]))

        for i in range(len(faces)):
            w = x1[i] - x0[i] + 1
            h = y1[i] - y0[i] + 1
            if w <= 0 or h <= 0 or abs(area[i]) < 1e-9:
                continue
            if w * h > 4_000_000:
                continue
            xs = np.arange(x0[i], x1[i] + 1)
            ys = np.arange(y0[i], y1[i] + 1)
            px, py = np.meshgrid(xs, ys)
            a = tri[i, 0]
            b = tri[i, 1]
            c = tri[i, 2]
            ar = area[i]
            w0 = ((b[0] - px) * (c[1] - py) - (c[0] - px) * (b[1] - py)) / ar
            w1 = ((c[0] - px) * (a[1] - py) - (a[0] - px) * (c[1] - py)) / ar
            w2 = 1.0 - w0 - w1
            mask = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not mask.any():
                continue
            zb = w0 * a[2] + w1 * b[2] + w2 * c[2]
            sub = self.depth[py[mask], px[mask]]
            closer = zb[mask] > sub if self.depth_gt else zb[mask] < sub
            if not closer.any():
                continue
            ysel = py[mask][closer]
            xsel = px[mask][closer]
            self.depth[ysel, xsel] = zb[mask][closer]
            col = cols[i].astype(np.float32)
            if alpha < 1.0:
                old = self.color[ysel, xsel]
                self.color[ysel, xsel] = old * (1 - alpha) + col[None, :] * alpha
            else:
                self.color[ysel, xsel] = col

    # -- 后处理 ------------------------------------------------------------- #
    def to_image(self, outline=(38, 44, 56), outline_alpha=0.45, tol=0.8):
        """合成 PNG：轮廓 = 剪影边缘 ∪ 深度台阶，让渲染有工程线稿的味道。"""
        img = self.color.copy()
        d = np.where(np.isfinite(self.depth), self.depth, np.nan)
        occ = np.isfinite(self.depth)
        # 剪影：占据区边界
        er = occ.copy()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            er &= np.roll(np.roll(occ, dy, 0), dx, 1)
        silhouette = occ & ~er
        # 深度台阶：前后遮挡的硬边
        df = np.where(occ, d, -1e6)
        gy = np.abs(np.diff(df, axis=0, prepend=df[:1, :]))
        gx = np.abs(np.diff(df, axis=1, prepend=df[:, :1]))
        step = (np.maximum(gx, gy) > tol) & occ
        edge = silhouette | step
        if outline is not None:
            img[edge] = img[edge] * (1 - outline_alpha) + np.array(outline, np.float32) * outline_alpha
        if self.ssaa > 1:
            img = img.reshape(self.h, self.ssaa, self.w, self.ssaa, 3).mean(axis=(1, 3))
        return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def load_stl(path: str):
    """读 ASCII STL：不引第三方库，够用且零依赖。"""
    verts, faces, cur = [], [], []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if s.startswith("vertex"):
                parts = s.split()
                cur.append([float(parts[1]), float(parts[2]), float(parts[3])])
                if len(cur) == 3:
                    faces.append([len(verts), len(verts) + 1, len(verts) + 2])
                    verts.extend(cur)
                    cur = []
    return np.array(verts, dtype=float), np.array(faces, dtype=int)
