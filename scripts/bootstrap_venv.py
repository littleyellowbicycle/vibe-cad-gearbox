#!/usr/bin/env python
"""一键装好 CadQuery 运行环境（不依赖 pip 的依赖解析）。

背景
----
本机 pip 在解析 cadquery 的依赖树时会 CPU 空转（`--no-deps` 也救不回来：
400+ 秒 CPU、零字节落盘）。而 wheel 本质上就是个 zip，所以我们自己做
"取包 → 解压 → 重定位"三件事，30 秒装完。

两个必须知道的细节
------------------
1. **`.data/platlib` 重定位**：`cadquery-ocp` 的 225 个 DLL 放在
   `<pkg>.data/platlib/` 里，pip 会搬到 site-packages 根目录；手工解压不搬，
   就会 `ImportError: DLL load failed while importing OCP`。
2. **`vtkmodules` 不能删**：OCP 7.7.2 依赖它，删了同样 import 失败。

用法
----
    python scripts/bootstrap_venv.py            # 建 .venv 并装好
    python scripts/bootstrap_venv.py --check    # 只检查现有环境
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

# 索引：国内用清华镜像，海外可以用官方 PyPI
INDEXES = [
    "https://pypi.tuna.tsinghua.edu.cn/simple",
    "https://pypi.org/simple",
]

# (包名, 文件名前缀约束) —— 版本全部锁定，避免"今天能跑明天崩"
PACKAGES = [
    ("numpy", "numpy-"),
    ("pillow", "pillow-"),
    ("ezdxf", "ezdxf-"),
    ("multimethod", "multimethod-"),
    ("typish", "typish-"),
    ("path", "path-"),
    ("pyparsing", "pyparsing-"),
    ("typing-extensions", "typing_extensions-"),
    ("fonttools", "fonttools-"),
    ("nlopt", "nlopt-"),
    ("casadi", "casadi-"),
    ("cadquery", "cadquery-2.5.2"),
    ("cadquery-ocp", "cadquery_ocp-7.7.2"),
]

ROOT = Path(__file__).resolve().parent.parent
VENV = ROOT / ".venv"
CACHE = ROOT / "_wheels"

# Windows 控制台默认 cp1252，本脚本会打中文；先兜底成 UTF-8（CI 上尤其必要）
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def site_packages(venv: Path) -> Path:
    return venv / ("Lib/site-packages" if sys.platform == "win32" else "lib/python3.12/site-packages")


def find_wheel(name: str, prefix: str) -> tuple[str, str]:
    """在索引页里挑一个当前平台可用的 wheel，返回 (文件名, 绝对 URL)。"""
    tags = ["cp312", "abi3", "none-any"]
    bad = ("musllinux", "macos", "manylinux", "linux_", "i686", "arm64", "win32")
    for index in INDEXES:
        base = f"{index}/{name}/"
        try:
            with urllib.request.urlopen(base, timeout=45) as r:
                html = r.read().decode("utf-8", "ignore")
        except Exception:
            continue
        best = None
        for href in re.findall(r'href="([^"]+\.whl)', html):
            fn = href.rsplit("/", 1)[-1].split("#")[0]
            if not fn.startswith(prefix):
                continue
            if sys.platform == "win32" and "win_amd64" not in fn and "none-any" not in fn:
                continue
            if any(b in fn for b in bad):
                continue
            if not any(t in fn for t in tags):
                continue
            best = (fn, urllib.parse.urljoin(base, href))
        if best:
            return best
    raise SystemExit(f"[error] 找不到 {name} 的 wheel：{prefix}")


def install_wheel(url: str, fn: str, sp: Path) -> None:
    CACHE.mkdir(exist_ok=True)
    local = CACHE / fn
    if not local.exists():
        urllib.request.urlretrieve(url, local)
        print(f"[get ] {fn}  {local.stat().st_size/1e6:.1f} MB")
    with tempfile.TemporaryDirectory() as td:
        with zipfile.ZipFile(local) as z:
            z.extractall(td)
        td_p = Path(td)
        # 1) 先搬运 .data/{purelib,platlib}（关键步骤，见模块 docstring）
        moved = 0
        for data_dir in td_p.glob("*.data"):
            for scheme in ("purelib", "platlib"):
                src = data_dir / scheme
                if not src.is_dir():
                    continue
                for f in src.rglob("*"):
                    if f.is_file():
                        dst = sp / f.relative_to(src)
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(f, dst)
                        moved += 1
        # 2) 再搬运普通 site-packages 布局
        for item in td_p.iterdir():
            if item.name.endswith(".data"):
                continue
            dst = sp / item.name
            if item.is_dir():
                shutil.copytree(item, dst, dirs_exist_ok=True)
            else:
                shutil.copy2(item, dst)
        print(f"[ok  ] {fn}  (data files: {moved})")


def check(sp: Path) -> bool:
    py = VENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    code = ("import cadquery as cq;"
            "b = cq.Workplane('XY').box(10,10,10);"
            "print('cadquery', cq.__version__, '| box volume', round(b.val().Volume(),1))")
    r = subprocess.run([str(py), "-c", code], capture_output=True, text=True)
    print((r.stdout or r.stderr).strip())
    return r.returncode == 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只检查环境，不安装")
    args = ap.parse_args()

    sp = site_packages(VENV)
    if args.check:
        if not sp.exists():
            print("[!] 还没有 .venv，先不带 --check 跑一次")
            return 1
        return 0 if check(sp) else 1

    if not (VENV / "Scripts").exists() and not (VENV / "bin").exists():
        print(f"[venv] 创建 {VENV}")
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)

    for name, prefix in PACKAGES:
        try:
            fn, url = find_wheel(name, prefix)
            install_wheel(url, fn, sp)
        except SystemExit as e:
            print(e)
        except Exception as e:                     # 单个包失败不影响其它包
            print(f"[warn] {name}: {e}")

    print("\n[verify]")
    return 0 if check(sp) else 1


if __name__ == "__main__":
    sys.exit(main())
