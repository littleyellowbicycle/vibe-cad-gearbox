"""渐开线齿轮的数学层单测（零依赖，直接 python tests/test_gear.py 即可跑）。

这几条断言就是当初用来抓 bug 的那几条——保留下来，避免以后改坏了没人知道。
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np

from gearbox.gear import Gear, Mesh, inv


def shoelace(p: np.ndarray) -> float:
    x, y = p[:, 0], p[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def test_involute_function():
    # inv(20°) = tan20 - 20rad = 0.014904...
    assert abs(inv(math.radians(20)) - 0.0149044) < 1e-6


def test_geometry_of_standard_gear():
    g = Gear(module=2.0, teeth=17, x=0.0)
    assert abs(g.r - 17.0) < 1e-9
    assert abs(g.rb - 17.0 * math.cos(math.radians(20))) < 1e-9
    assert abs(g.ra - 19.0) < 1e-9
    assert abs(g.rf - 14.5) < 1e-9        # rf = r - m(ha* + c*) = 17 - 2.5
    assert abs(g.z_min - 17.097) < 1e-2
    # 齿厚 s = m·π/2
    assert abs(g.s_ref - math.pi) < 1e-9


def test_profile_is_closed_and_sane():
    """齿廓必须是闭合、无自交、无长直边的多边形。

    这条断言来自一次真实的 bug：点序写反导致多边形自交，最长边 8.6 mm。
    """
    for z, x in [(17, 0.10), (51, 0.0), (12, 0.40), (120, 0.0)]:
        g = Gear(module=2.0, teeth=z, x=x)
        pts = g.profile_points()
        assert np.allclose(pts[0], pts[-1]), f"z={z} 未闭合"
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        assert seg.min() > 1e-3, f"z={z} 有零长边"
        assert seg.max() < 3.0, f"z={z} 有长直边 {seg.max():.2f} mm（多半是点序错了）"
        r = np.hypot(pts[:, 0], pts[:, 1])
        assert r.min() > g.rf - 1e-6 and r.max() < g.ra + 1e-6


def test_profile_area_matches_tooth_count():
    """面积应与齿数线性相关：A ≈ π·rf² + z·A_tooth。"""
    areas = {}
    for z in (17, 51):
        g = Gear(module=2.0, teeth=z)
        pts = g.profile_points()
        areas[z] = shoelace(pts) - math.pi * g.rf ** 2
    a1 = areas[17] / 17
    a2 = areas[51] / 51
    assert abs(a1 - a2) / a2 < 0.05, f"单齿面积不一致: {a1:.2f} vs {a2:.2f}"


def test_mesh_contact_ratio():
    m = Mesh(Gear(2.0, 17, x=0.10), Gear(2.0, 51))
    assert abs(m.a_ref - 68.0) < 1e-9
    assert 1.5 < m.epsilon_alpha < 1.75, m.epsilon_alpha
    assert m.interference == []


def test_undercut_detection():
    """z=12 不变位必根切；正变位后应通过。"""
    bad = Mesh(Gear(2.0, 12, x=0.0), Gear(2.0, 48))
    assert any("根切" in s for s in bad.interference)
    good = Mesh(Gear(2.0, 12, x=0.45), Gear(2.0, 48))
    assert not any("根切" in s for s in good.interference)


def test_strength_orders_of_magnitude():
    m = Mesh(Gear(2.0, 17, x=0.10, face_width=20), Gear(2.0, 51, face_width=20),
             torque_in=20.0)
    assert 900 < m.tangential_force < 1400          # Ft = 2000·20/34 ≈ 1176 N
    assert 80 < m.bending_stress < 120
    assert 250 < m.contact_stress < 330


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"  PASS  {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"  FAIL  {t.__name__}: {e}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
