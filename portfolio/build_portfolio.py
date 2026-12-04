"""生成作品集 PDF：HTML（A4 横版 8 页）→ 用 Edge 无头模式打印成 PDF。

    python portfolio/build_portfolio.py

产物：
    portfolio/portfolio.pdf
    portfolio/portfolio.html（可单独打开/改样式）
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = ROOT / "portfolio"
IMG = PORT / "img"
HTML = PORT / "portfolio.html"
PDF = PORT / "portfolio.pdf"

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

# 图表来源（仓库里的成品渲染）
R = ROOT / "out" / "A_standard_i9" / "renders"


def loc() -> int:
    """统计手写代码行数（不含注释空行），作品集里用真实数字。"""
    total = 0
    for p in list((ROOT / "gearbox").glob("*.py")) + [ROOT / "build.py"]:
        for line in p.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s and not s.startswith("#"):
                total += 1
    return total


CAPTION_H = 56     # render.py 在图片底部加的信息带高度


def prep_images() -> None:
    """裁掉渲染图底部的信息带，得到作品集排版用的纯净图。

    不裁的话，`object-fit: cover` 会在容器里露出半截标题文字。
    """
    from PIL import Image

    IMG.mkdir(parents=True, exist_ok=True)
    for src in sorted(R.glob("*.png")):
        dst = IMG / f"r_{src.name}"
        im = Image.open(src)
        w, h = im.size
        im.crop((0, 0, w, h - CAPTION_H)).save(dst, optimize=True)
    print(f"[img ] {len(list(R.glob('*.png')))} 张渲染图已去标题条 → {IMG.name}/r_*.png")


CSS = """
@page { size: 297mm 210mm; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { background: #eef0f3; }
body {
  font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
  color: #1f2933; -webkit-font-smoothing: antialiased;
}
.page {
  position: relative; width: 297mm; height: 210mm; background: #fff;
  overflow: hidden; page-break-after: always; break-after: page;
  margin: 0 auto; display: block;
}
.page:last-child { page-break-after: auto; }
.pad { padding: 16mm 18mm; height: 100%; display: flex; flex-direction: column; }
.mono { font-family: Consolas, "Courier New", monospace; }
.accent { color: #b06a2c; }
.cool { color: #37576e; }
.muted { color: #77808c; }
h1 { font-size: 46pt; line-height: 1.06; letter-spacing: -1.2pt; font-weight: 700; }
h2 { font-size: 20pt; font-weight: 700; letter-spacing: -0.3pt; }
h3 { font-size: 11.5pt; font-weight: 700; }
.kicker { font-size: 9.5pt; letter-spacing: 3pt; text-transform: uppercase; color: #b06a2c; font-weight: 700; }
.lead { font-size: 12.5pt; line-height: 1.75; color: #3d4650; }
.small { font-size: 8.6pt; line-height: 1.6; color: #6b7480; }
.hr { height: 1px; background: #e3e6ea; }
.pagefoot {
  position: absolute; left: 18mm; right: 18mm; bottom: 8mm;
  display: flex; justify-content: space-between; align-items: baseline;
  font-size: 8pt; color: #9aa3ad; border-top: 1px solid #e8ebef; padding-top: 2.5mm;
  white-space: nowrap;
}
.grid { display: grid; gap: 5mm; }
img { display: block; width: 100%; height: 100%; object-fit: cover; }
.card { background: #f7f8fa; border: 1px solid #e6e9ee; border-radius: 2mm; }
table { width: 100%; border-collapse: collapse; font-size: 8.8pt; }
th { text-align: left; font-weight: 700; color: #55606c; border-bottom: 1.2px solid #cfd5dc; padding: 2mm 2mm; }
td { padding: 1.9mm 2mm; border-bottom: 0.6px solid #eceff3; }
td.num, th.num { text-align: right; font-family: Consolas, monospace; }
.ok { color: #2e7d4f; font-weight: 700; }
.warn { color: #b06a2c; font-weight: 700; }
.tag { display: inline-block; font-family: Consolas, monospace; font-size: 7.6pt;
       background: #eef1f5; color: #4a5560; padding: 0.8mm 2mm; border-radius: 1mm; }
"""


def page_cover() -> str:
    return f"""
<section class="page">
  <div style="display:flex; height:100%;">
    <div style="width:52%; padding:18mm 14mm 18mm 18mm; display:flex; flex-direction:column; justify-content:space-between;">
      <div>
        <div class="kicker">Vibe Coding × CAD · 作品集</div>
        <h1 style="margin-top:9mm;">参数化<br>两级齿轮<br>减速器</h1>
        <div style="margin-top:7mm; width:26mm; height:2.2px; background:#b06a2c;"></div>
        <p class="lead" style="margin-top:6mm; max-width:88%;">
          不画一张草图。用自然语言指挥 AI 写 CadQuery 脚本，
          从渐开线公式一路算到可被 SolidWorks 打开的 STEP。
        </p>
      </div>
      <div>
        <div class="grid" style="grid-template-columns: repeat(2, 1fr); gap:4mm 6mm; margin-bottom:8mm;">
          <div><div class="mono" style="font-size:19pt; font-weight:700;">{loc()}+</div><div class="small">行手写代码</div></div>
          <div><div class="mono" style="font-size:19pt; font-weight:700;">20</div><div class="small">个零件 / 整机装配</div></div>
          <div><div class="mono" style="font-size:19pt; font-weight:700;">3</div><div class="small">套参数方案</div></div>
          <div><div class="mono" style="font-size:19pt; font-weight:700;">7</div><div class="small">条数学层单测</div></div>
        </div>
        <div class="small">
          <span class="tag">CadQuery 2.5.2</span>
          <span class="tag">OCP 7.7.2</span>
          <span class="tag">numpy 软光栅</span>
          <span class="tag">MIT</span>
        </div>
      </div>
    </div>
    <div style="width:48%; background:#e9edf0; overflow:hidden;">
      <img src="img/r_02_iso_cut.png" style="object-fit:cover;">
    </div>
  </div>
  <div class="pagefoot" style="left:18mm; right:18mm;">
    <span>github.com/littleyellowbicycle/vibe-cad-gearbox</span>
    <span>2026 · 单页作品集</span>
  </div>
</section>
"""


def page_requirement() -> str:
    rows = [
        ("要看得见「过程」", "代码按数学层 / 实体层 / 装配层 / 出图层分层，每层能单独跑、单独出图；<br>并保留 11 轮返工记录与失败态截图"),
        ("要看得见「结果」", "STEP 实体 + STL + DXF 下料图 + SVG 工程图 + 渲染图，五套产物同源"),
        ("必须参数化", "一份 JSON 描述一个型号；改齿数/模数/变位就长出新设计"),
        ("不能是摆件", "重合度、根切、啮合干涉、Lewis 弯曲、Hertz 接触全部脚本计算，不手填"),
    ]
    trs = "".join(
        f'<tr><td style="width:34%; font-weight:700; color:#37576e;">{a}</td><td>{b}</td></tr>' for a, b in rows)
    return f"""
<section class="page">
  <div class="pad">
    <div style="display:flex; justify-content:space-between; align-items:baseline;">
      <div><div class="kicker">01 · 需求</div><h2 style="margin-top:3mm;">一句话需求，四条约束</h2></div>
      <div class="small mono" style="color:#9aa3ad;">requirement → constraints</div>
    </div>

    <div style="display:flex; gap:9mm; margin-top:9mm;">
      <div style="width:46%;">
        <div style="background:#fdf8f2; border-left:3px solid #b06a2c; padding:7mm 8mm;
                    border-radius:0 2mm 2mm 0;">
          <div class="small" style="letter-spacing:1pt; margin-bottom:2.5mm;">原始需求（原话）</div>
          <div style="font-size:13pt; line-height:1.9; color:#1f2933;">
            「作品集需要体现 Vibe coding 画 CAD 的过程
            <span class="accent">+</span> 最后的 CAD 结果」
          </div>
        </div>
        <h3 style="margin-top:8mm; margin-bottom:2mm;">为什么选齿轮</h3>
        <p class="small">
          齿轮是 CAD 里最难"看起来对"的零件：齿廓错一点，工程师一眼就能看出来；
          而它又完全可以用脚本参数化生成。<b>选它，是因为它对错可判。</b>
        </p>
        <h3 style="margin-top:5mm; margin-bottom:2mm;">这台减速器的定义</h3>
        <p class="small">
          两级直齿圆柱齿轮、三轴、筒式箱体（两端轴承座 + 6 个端盖）、6 套深沟球轴承。
          输入 20 N·m / 1500 rpm，输出约 180 N·m / 167 rpm。
        </p>

        <h3 style="margin-top:7mm; margin-bottom:2mm;">一天的时间线</h3>
        <table style="font-size:8.4pt;">
          <tr><td style="width:20%;" class="mono">15:54</td><td>定选题、拆需求</td></tr>
          <tr><td class="mono">16:05</td><td>渐开线数学层写完，7 条单测通过</td></tr>
          <tr><td class="mono">16:35</td><td>齿轮/轴/箱体实体 + 装配相位对齐</td></tr>
          <tr><td class="mono">17:05</td><td>渲染、DXF/SVG、报告、CI 全绿并推送</td></tr>
        </table>
      </div>

      <div style="width:54%;">
        <table>{trs}</table>
        <div style="display:flex; gap:5mm; margin-top:7mm; height:56mm;">
          <div style="flex:1; background:#f2f4f7;"><img src="img/r_01_iso.png"></div>
          <div style="flex:1; background:#f2f4f7;"><img src="img/r_05_exploded.png"></div>
        </div>
        <div class="small" style="margin-top:2.5mm;">
          左：总装等轴测（箱体 / 6 端盖 / 底脚）。右：爆炸图（箱体让开、端盖沿轴外拉）。
          两张都是脚本渲染，不是外部软件导出。
        </div>
      </div>
    </div>
  </div>
  <div class="pagefoot"><span>参数化齿轮减速器 · Vibe Coding 作品集</span><span>01</span></div>
</section>
"""


def page_method() -> str:
    layers = [
        ("数学层", "gear.py", "渐开线齿廓、变位、根切判据、重合度、啮合干涉、Lewis/Hertz", "纯 numpy，无 CAD 依赖 → 可单测"),
        ("实体层", "solids.py", "齿轮 / 阶梯轴 / 轴承 / 端盖 / 箱体", "OCP B-rep，布尔运算"),
        ("装配层", "model.py", "三轴布局、齿相位对齐、箱体挖孔、爆炸位移", "约束关系写成显式变量"),
        ("出图层", "scene.py · render.py · draw.py", "6 机位渲染、DXF、SVG、报告", "软光栅，不需要 OpenGL"),
    ]
    blocks = "".join(f"""
      <div style="display:flex; gap:5mm; padding:4mm 0; border-bottom:1px solid #eef1f5;">
        <div style="width:26mm; flex-shrink:0;">
          <div style="font-size:10.8pt; font-weight:700; color:#b06a2c;">{n}</div>
          <div class="mono" style="font-size:7.6pt; color:#8d97a3; margin-top:0.8mm;">{f}</div>
        </div>
        <div style="flex:1; font-size:9.4pt; line-height:1.65;">{d}</div>
        <div style="width:38mm; flex-shrink:0; font-size:8pt; color:#8d97a3;
                    text-align:right; line-height:1.5;">{note}</div>
      </div>""" for n, f, d, note in layers)

    return f"""
<section class="page">
  <div class="pad">
    <div style="display:flex; justify-content:space-between; align-items:baseline;">
      <div><div class="kicker">02 · 方法</div><h2 style="margin-top:3mm;">把"画图"拆成四层，每层都能单独验收</h2></div>
      <div class="small mono" style="color:#9aa3ad;">layered so failures are local</div>
    </div>

    <div style="display:flex; gap:9mm; margin-top:8mm;">
      <div style="width:56%;">
        {blocks}
        <div class="card" style="margin-top:7mm; padding:5mm 6mm;">
          <div style="font-size:9.2pt; line-height:1.75;">
            <b>为什么分层：</b>几何错和数学错是两类错误。数学层能在没有 CAD 内核时单测，
            所以出问题时能立刻判断是"公式算错"还是"建模写错"——这一天里两种都遇到了。
          </div>
        </div>
      </div>
      <div style="width:44%;">
        <div style="background:#fbfbfc; border:1px solid #eceff3; padding:2mm;">
          <img src="img/fig_involute.png" style="object-fit:contain; height:86mm;">
        </div>
        <div class="small" style="margin-top:2.5mm;">
          数学层的自我验收：齿廓由基圆切线纯滚动展开生成，<b>不是圆弧近似</b>。
          基圆、分度圆、齿根圆、齿顶圆四组特征量全部与解析值对齐（单测断言）。
        </div>
      </div>
    </div>
  </div>
  <div class="pagefoot"><span>参数化齿轮减速器 · Vibe Coding 作品集</span><span>02</span></div>
</section>
"""


def page_failures() -> str:
    pairs = [
        ("键槽切穿了齿圈", "p_keyway_bad.png", "p_keyway_good.png", "cover", "50% 45%",
         "键槽矩形从孔壁量起，却写成 <span class='mono'>bore_d/2 + t</span>，多切了半个孔径。",
         "改为从孔壁向外只挖 t —— 小齿轮不再被切穿。"),
        ("渲染的是物体内表面", "p_depth_bad.png", "p_depth_good.png", "cover", "50% 50%",
         "深度测试写成「越小越近」，每帧都画出背面；双面光照让它看起来完全正常。",
         "缓冲改 -inf、判定改 z 更大者胜。全部 18 张图重出。"),
        ("两轮齿互相咬穿", "p_phase_bad.png", "p_phase_good.png", "cover", "50% 12%",
         "齿相位差半个齿；布尔求交测得穿透 380 mm³。",
         "让「齿对齿槽」后再测：0.26 mm³（仅变位齿厚所致）。"),
    ]
    rows = ""
    for title, bad, good, fit, pos, why, fix in pairs:
        rows += f"""
      <div style="display:grid; grid-template-columns:1.05fr 1.05fr 1.5fr; gap:4mm; padding:2.6mm 0; border-bottom:1px solid #eef1f5;">
        <div style="height:38mm; background:#f4f5f7; position:relative; overflow:hidden;">
          <img src="img/{bad}" style="object-fit:{fit}; object-position:{pos};">
          <span style="position:absolute; left:1.6mm; top:1.6mm; background:#8c3b2f; color:#fff;
                       font-size:6.6pt; padding:0.5mm 1.8mm; border-radius:1mm;">错误态（已复现）</span>
        </div>
        <div style="height:38mm; background:#f4f5f7; position:relative; overflow:hidden;">
          <img src="img/{good}" style="object-fit:{fit}; object-position:{pos};">
          <span style="position:absolute; left:1.6mm; top:1.6mm; background:#2e7d4f; color:#fff;
                       font-size:6.6pt; padding:0.5mm 1.8mm; border-radius:1mm;">修复后</span>
        </div>
        <div>
          <div style="font-size:10.2pt; font-weight:700; margin-bottom:1.2mm;">{title}</div>
          <div class="small" style="color:#5d6672; font-size:8.1pt;">{why}</div>
          <div class="small" style="color:#2e7d4f; margin-top:1.2mm; font-size:8.1pt;">→ {fix}</div>
        </div>
      </div>"""

    return f"""
<section class="page">
  <div class="pad">
    <div style="display:flex; justify-content:space-between; align-items:baseline;">
      <div><div class="kicker">03 · 过程</div><h2 style="margin-top:3mm;">AI 会生成"能通过校验的错零件"——靠看图抓出来</h2></div>
      <div class="small mono" style="color:#9aa3ad;">fail → diagnose → fix</div>
    </div>
    <p class="small" style="margin-top:3mm; max-width:78%;">
      下面三组不是示意图：用同一套代码把当时的 bug 重新跑一遍得到的。每一组的共同点是
      <b>没有任何报错</b>——<span class="mono">isValid()</span> 通过、体积量级正常、画面明暗也正常。
    </p>
    <div style="margin-top:2mm;">{rows}</div>
    <div class="card" style="margin-top:4mm; padding:3.5mm 6mm; display:flex; gap:6mm; align-items:center;">
      <div style="font-size:9pt; line-height:1.6;">
        <b>判断标准不是"跑通"，是"画对"。</b>
        所以我把渲染放进主流程：渲染图就是 CAD 的单元测试。
        最险的那次（深度方向），最后是靠<b>统计"齿轮色"像素数 = 0</b> 才定位的。
      </div>
    </div>
  </div>
  <div class="pagefoot"><span>参数化齿轮减速器 · Vibe Coding 作品集</span><span>03</span></div>
</section>
"""


def page_gallery() -> str:
    imgs = [
        ("01_iso.png", "总装 · 等轴测", "箱体、6 端盖、底脚，全部由脚本生成"),
        ("02_iso_cut.png", "剖切总装", "箱体剖开，可见两级传动与轴系"),
        ("03_axial.png", "第一级齿轮副", "小齿轮 17 齿 / 大齿轮 51 齿，正确啮合"),
        ("04_section.png", "箱内剖视", "前端墙移除，看进箱体内部"),
        ("05_exploded.png", "爆炸图", "20 个零件的装配关系"),
        ("06_detail.png", "齿形细节", "渐开线齿廓与齿槽间隙"),
    ]
    cells = "".join(f"""
      <div>
        <div style="height:47mm; background:#f5f6f8;"><img src="img/r_{f}" style="object-fit:contain;"></div>
        <div style="font-size:8.6pt; font-weight:700; margin-top:1.6mm;">{t}</div>
        <div class="small" style="font-size:7.6pt;">{c}</div>
      </div>""" for f, t, c in imgs)

    return f"""
<section class="page">
  <div class="pad">
    <div style="display:flex; justify-content:space-between; align-items:baseline;">
      <div><div class="kicker">04 · 结果</div><h2 style="margin-top:3mm;">六张图，全部由脚本生成（单套约 90 秒）</h2></div>
      <div class="small mono" style="color:#9aa3ad;">render.py · 软光栅 · 无 OpenGL</div>
    </div>
    <div class="grid" style="grid-template-columns:repeat(3,1fr); margin-top:7mm;">{cells}</div>
    <div class="small" style="margin-top:5mm;">
      渲染器是自己写的：正交投影 + Z-buffer + 双光源平面着色 + 深度不连续描边（约 200 行 numpy）。
      选软光栅的理由很实际——服务器和 CI 上没有显卡上下文，一有 OpenGL 就废。
    </div>
  </div>
  <div class="pagefoot"><span>参数化齿轮减速器 · Vibe Coding 作品集</span><span>04</span></div>
</section>
"""


def page_data() -> str:
    spec_rows = [
        ("A · 标准型", "2.0", "17/51 × 19/57", "9.00", "68.20 / 76.16", "1.60 / 1.63", "16.55"),
        ("B · 紧凑高传动比", "1.5", "15/63 × 17/51", "12.60", "59.13 / 51.45", "1.48 / 1.53", "10.63"),
        ("C · 同轴输出", "2.0", "17/51 × 17/51", "9.00", "68.20 / 68.20", "1.60 / 1.60", "14.75"),
    ]
    trs = "".join(
        f'<tr><td style="font-weight:700;">{n}</td><td class="num">{m}</td><td class="mono" style="font-size:8pt;">{z}</td>'
        f'<td class="num">{i}</td><td class="num">{a}</td><td class="num">{e}</td><td class="num">{w}</td>'
        f'<td class="ok">✓</td></tr>' for n, m, z, i, a, e, w in spec_rows)

    chk = [
        ("根切", "z_min = 2ha*/sin²α = 17.1 齿；小齿轮 z=17 用 +0.10 变位避开", "通过"),
        ("啮合干涉", "啮合线工作段须整段落在 T1T2 = a·sinαw 内", "通过"),
        ("重合度", "直齿要求 εα ≥ 1.2（本套 1.48–1.63）", "通过"),
        ("齿根弯曲", "Lewis 齿形系数（AGMA 20° 全齿高查表插值）+ 圆周力", "97 / 155 MPa"),
        ("齿面接触", "Hertz 简化式，钢-钢 ZE = 189.8 √MPa", "258 / 364 MPa"),
    ]
    chk_rows = "".join(f'<tr><td style="font-weight:700; width:17%;">{a}</td><td>{b}</td>'
                       f'<td style="width:20%; text-align:right;" class="ok">{c}</td></tr>' for a, b, c in chk)

    return f"""
<section class="page">
  <div class="pad">
    <div style="display:flex; justify-content:space-between; align-items:baseline;">
      <div><div class="kicker">05 · 数据</div><h2 style="margin-top:3mm;">改一个 JSON，换一台减速器</h2></div>
      <div class="small mono" style="color:#9aa3ad;">params in → geometry + report out</div>
    </div>

    <table style="margin-top:7mm;">
      <tr><th>方案</th><th class="num">模数 m</th><th>齿数配置 (z₁/z₂)×2 级</th><th class="num">总传动比</th>
          <th class="num">中心距 a₁ / a₂</th><th class="num">εα</th><th class="num">质量 kg</th><th></th></tr>
      {trs}
    </table>
    <div class="small" style="margin-top:2.5mm;">
      A：通用型。B：同扭矩下体积最小、速比最大（小齿轮 +0.42 变位）。C：输入输出同轴（a₁ = a₂），可直列安装。
    </div>

    <div style="margin-top:5mm; height:52mm;">
      <img src="img/fig_compare.png" style="object-fit:contain;">
    </div>

    <div style="display:flex; gap:9mm; margin-top:8mm;">
      <div style="width:60%;">
        <h3 style="margin-bottom:2mm;">校核判据（写在代码里，不是注释）</h3>
        <table>{chk_rows}</table>
      </div>
      <div style="width:40%;">
        <div class="card" style="padding:5mm 6mm;">
          <div class="small" style="line-height:1.75;">
            <b style="color:#b06a2c;">强度是筛选级</b><br>
            Lewis + Hertz 简化式用于比较方案好坏，<b>不等于</b> GB/T 3480 正式校核：
            没有计动载系数 Kv、偏载 Kβ、寿命系数 ZN。这点故意写在报告最显眼处。
          </div>
        </div>
        <div class="small" style="margin-top:3mm;">
          每套方案输出 <span class="mono">spec.md</span> + <span class="mono">metrics.json</span>：
          齿轮参数表、校核结果、BOM（20 项，含质量与材料）、轴径与轴承选型。
        </div>
      </div>
    </div>
  </div>
  <div class="pagefoot"><span>参数化齿轮减速器 · Vibe Coding 作品集</span><span>05</span></div>
</section>
"""


def page_artifacts() -> str:
    return f"""
<section class="page">
  <div class="pad">
    <div style="display:flex; justify-content:space-between; align-items:baseline;">
      <div><div class="kicker">06 · 交付物</div><h2 style="margin-top:3mm;">不只是图片：实体、图纸、可复现的流水线</h2></div>
      <div class="small mono" style="color:#9aa3ad;">STEP · DXF · SVG · CI</div>
    </div>

    <div style="display:flex; gap:7mm; margin-top:6mm; height:82mm;">
      <div style="width:50%; background:#fbfbfc; border:1px solid #eceff3; padding:2mm; display:flex; align-items:center;">
        <img src="img/drawing_s1_wheel.svg" style="object-fit:contain;">
      </div>
      <div style="width:50%; background:#fbfbfc; border:1px solid #eceff3; padding:2mm; display:flex; align-items:center;">
        <img src="img/drawing_s1_pinion.svg" style="object-fit:contain;">
      </div>
    </div>
    <div class="small" style="margin-top:2mm;">
      两张 SVG 工程图是脚本产物：齿廓 + 分度圆/基圆/齿根圆/齿顶圆 + 参数表，<span class="mono">draw.py</span> 直接写 XML。
      同一份齿廓点集同时喂给 OCP 做实体、喂给 DXF 做下料图——<b>一张几何，三种用途</b>。
    </div>

    <table style="margin-top:5mm; font-size:8.5pt;">
      <tr>
        <td style="width:14%; font-weight:700;">STEP</td>
        <td>整机装配 + 20 个单件，带颜色，可进 SolidWorks / Fusion / NX；<b>81.5 MB</b>，CI 每次重建</td>
      </tr>
      <tr>
        <td style="font-weight:700;">DXF</td>
        <td>每只齿轮 2D 齿廓（手写 R12 写出器，零依赖），可直接进激光切割</td>
      </tr>
      <tr>
        <td style="font-weight:700;">SVG</td>
        <td>带参数表的齿廓工程图（上方两张即生成物）</td>
      </tr>
      <tr>
        <td style="font-weight:700;">STL</td>
        <td>单件网格，用于 3D 打印 / 快速验证</td>
      </tr>
    </table>

    <div class="card" style="margin-top:5mm; padding:4mm 6mm; display:flex; gap:8mm; align-items:center;">
      <div style="font-size:9pt; line-height:1.7; flex:1;">
        <b>可复现性：</b>GitHub Actions 每次 push 都在干净的 Windows runner 上
        重装 CAD 内核 → 跑 7 条数学单测 → 重新生成全部 STEP/图纸 → 打包成 artifact（15.8 MB）。
        <b>「这些图是脚本跑出来的」不是说法，是每天自动验证的结果。</b>
      </div>
      <div class="mono small" style="text-align:right; color:#2e7d4f; line-height:1.6;">
        7/7 tests pass<br>build ✓ artifact 15.8 MB<br>≈ 3 min
      </div>
    </div>
  </div>
  <div class="pagefoot"><span>参数化齿轮减速器 · Vibe Coding 作品集</span><span>06</span></div>
</section>
"""


def page_bounds() -> str:
    limits = [
        ("齿根过渡曲线是近似", "真实齿根是刀具切出的 trochoid；这里用「基圆径向引线 + 齿根圆弧」，对干涉判断偏保守，但不是可直接用于强度分析的精确齿根。"),
        ("强度为筛选级", "Lewis / Hertz 简化，未计动载、偏载、寿命系数。"),
        ("无公差与配合", "轴承孔、轴颈、键槽均为名义尺寸，未做 H7/k6 等标注。"),
        ("无运动仿真与 FEA", "齿相位按静态「齿对齿槽」摆放，不模拟旋转与受力变形。"),
    ]
    lim_rows = "".join(f'<tr><td style="width:26%; font-weight:700;">{a}</td><td>{b}</td></tr>' for a, b in limits)

    ability = [
        ("熟悉 CAD", "STEP 可进任意 CAD；DXF 可直接下料；齿轮按 ISO 53 基本齿条", "★"),
        ("Vibe Coding", "11 轮「提需求 → AI 改 → 看图挑错」，含 AI 三类典型错误的复现", "★"),
        ("参数化 / 生成式设计", "一份 JSON 一个型号；改齿数即换速比与中心距，三方案同源", "★"),
        ("独立完成", "从齿廓公式到 CI 到图纸，一人一天闭环", "★"),
    ]
    ab_rows = "".join(f'<tr><td style="width:24%; font-weight:700; color:#37576e;">{a}</td>'
                      f'<td>{b}</td><td style="width:8%; text-align:right;" class="accent">{c}</td></tr>'
                      for a, b, c in ability)

    return f"""
<section class="page">
  <div class="pad">
    <div style="display:flex; justify-content:space-between; align-items:baseline;">
      <div><div class="kicker">07 · 边界</div><h2 style="margin-top:3mm;">把不行的部分先说清楚</h2></div>
      <div class="small mono" style="color:#9aa3ad;">scope is part of the design</div>
    </div>

    <table style="margin-top:7mm;">{lim_rows}</table>
    <div class="small" style="margin-top:2.5mm;">
      这些不是"没做完"，是明确划出的范围。参数化建模的价值在几何与规则的自动化；
      把范围写清楚，比假装什么都有用。
    </div>

    <h3 style="margin-top:9mm; margin-bottom:2mm;">对应岗位要求</h3>
    <table>{ab_rows}</table>

    <div style="margin-top:auto; display:flex; justify-content:space-between; align-items:flex-end;">
      <div>
        <div style="font-size:15pt; font-weight:700; line-height:1.5;">
          人定目标、看图判断对错、把"不对"翻译成可执行的指令——<br>
          这一天里我做的就是这个动作。
        </div>
        <div class="small mono" style="margin-top:3mm; color:#77808c;">
          github.com/littleyellowbicycle/vibe-cad-gearbox
        </div>
      </div>
      <div style="text-align:right;" class="small muted">
        参数化齿轮减速器<br>Vibe Coding × CAD 作品集<br>2026
      </div>
    </div>
  </div>
  <div class="pagefoot"><span>参数化齿轮减速器 · Vibe Coding 作品集</span><span>07</span></div>
</section>
"""


def build_html() -> Path:
    pages = [page_cover(), page_requirement(), page_method(), page_failures(),
             page_gallery(), page_data(), page_artifacts(), page_bounds()]
    html = ("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
            f"<title>参数化齿轮减速器 · Vibe Coding 作品集</title><style>{CSS}</style></head><body>"
            + "".join(pages) + "</body></html>")
    HTML.write_text(html, encoding="utf-8")
    print(f"[html] {HTML.name}  pages={len(pages)}  {len(html)/1024:.0f} KB")
    return HTML


def build_pdf() -> Path:
    if not Path(EDGE).exists():
        raise SystemExit(f"找不到 Edge：{EDGE}")
    if PDF.exists():
        PDF.unlink()
    cmd = [EDGE, "--headless=new", "--disable-gpu", "--no-first-run",
           "--no-pdf-header-footer", "--print-to-pdf-no-header",
           f"--print-to-pdf={PDF}", HTML.resolve().as_uri()]
    subprocess.run(cmd, check=False, capture_output=True)
    if not PDF.exists():
        raise SystemExit("PDF 未生成")
    print(f"[pdf ] {PDF.name}  {PDF.stat().st_size/1024:.0f} KB")
    return PDF


if __name__ == "__main__":
    prep_images()
    build_html()
    build_pdf()
