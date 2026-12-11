"""生成「作品提交表」PDF：按模板 9 栏逐项填写 + 附件清单 + 证据页（共 4 页）。

    python submission/build_submission.py
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUB = ROOT / "submission"
ATT = SUB / "attachments"
HTML = SUB / "submission.html"
PDF = SUB / "作品提交表.pdf"
PF = ROOT / "portfolio" / "img"

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
REPO = "https://github.com/littleyellowbicycle/vibe-cad-gearbox"

ATTACHMENTS = [
    ("01_总装剖切.png", "p_depth_good.png", "总装剖切：两级传动与轴系可见"),
    ("02_齿轮副啮合.png", "r_06_detail.png", "渐开线齿廓与齿槽间隙（正确啮合）"),
    ("03_爆炸图.png", "r_05_exploded.png", "20 个零件的装配关系"),
    ("04_过程对照_键槽.png", "p_keyway_bad.png", "错误态：键槽切穿了小齿轮齿圈"),
    ("05_过程对照_深度.png", "p_depth_bad.png", "错误态：渲染出内表面，看不见内部"),
    ("06_参数对比.png", "fig_compare.png", "三套方案的质量 / 容积对比"),
]


def prep_attachments() -> None:
    ATT.mkdir(parents=True, exist_ok=True)
    for dst, src, _ in ATTACHMENTS:
        s = PF / src
        if s.exists():
            shutil.copy2(s, ATT / dst)
    # 第 4 页要对照「修复后」，但不进附件清单的第 3 页表格
    extra = {"07_修复后_键槽.png": "p_keyway_good.png"}
    for dst, src in extra.items():
        s = PF / src
        if s.exists():
            shutil.copy2(s, ATT / dst)
    shutil.copy2(ROOT / "portfolio" / "portfolio.pdf", ATT / "作品集_8页.pdf")
    print(f"[att ] {len(ATTACHMENTS)} 张截图 + 1 张对照 + 作品集 PDF → {ATT.name}/")


CSS = """
@page { size: 297mm 210mm; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: "Microsoft YaHei","Segoe UI",sans-serif; color: #1f2933; }
.page { width: 297mm; height: 210mm; background: #fff; overflow: hidden;
        page-break-after: always; break-after: page; position: relative; }
.page:last-child { page-break-after: auto; }
.pad { padding: 12mm 15mm 13mm; height: 100%; display: flex; flex-direction: column; }
.mono { font-family: Consolas, "Courier New", monospace; }
.small { font-size: 8.2pt; line-height: 1.6; color: #5d6672; }
.kicker { font-size: 8.4pt; letter-spacing: 2.4pt; color: #b06a2c; font-weight: 700; }
h1 { font-size: 20pt; font-weight: 700; letter-spacing: -0.4pt; }
h2 { font-size: 12.5pt; font-weight: 700; }
.foot { position: absolute; left: 15mm; right: 15mm; bottom: 6mm; display: flex;
        justify-content: space-between; font-size: 7.4pt; color: #9aa3ad;
        border-top: 1px solid #e8ebef; padding-top: 2mm; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 3.4mm 5mm; }
.grid3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 3.4mm 5mm; }
.field { border: 1px solid #e6e9ee; border-radius: 1.6mm; padding: 2.6mm 3.2mm; }
.field.full { grid-column: 1 / -1; }
.flabel { font-size: 8pt; font-weight: 700; color: #37576e; letter-spacing: 0.4pt;
          padding-bottom: 1.2mm; margin-bottom: 1.4mm; border-bottom: 1px dashed #e3e6ea; }
.fbody { font-size: 8.5pt; line-height: 1.62; }
.fbody b { color: #1f2933; }
.tag { display: inline-block; font-family: Consolas, monospace; font-size: 7pt;
       background: #eef1f5; color: #4a5560; padding: 0.5mm 1.5mm; border-radius: 0.8mm;
       margin: 0 1mm 0.8mm 0; }
.prompt { background: #f7f8fa; border-left: 2.6px solid #b06a2c; padding: 2.4mm 3.2mm;
          font-size: 8pt; line-height: 1.66; margin-bottom: 2.2mm; }
.prompt .who { font-size: 7pt; letter-spacing: 1pt; color: #b06a2c; font-weight: 700; }
ul { padding-left: 4mm; }
li { font-size: 8.4pt; line-height: 1.62; margin-bottom: 1mm; }
table { width: 100%; border-collapse: collapse; }
td { vertical-align: top; }
.ok { color: #2e7d4f; font-weight: 700; }
"""


def head(page: int, total: int, kicker: str, title: str, right: str = "") -> str:
    return f"""
    <div style="display:flex; justify-content:space-between; align-items:flex-end; margin-bottom:4mm;">
      <div>
        <div class="kicker">{kicker}</div>
        <h1 style="margin-top:2mm;">{title}</h1>
      </div>
      <div class="mono small" style="text-align:right; color:#8d97a3;">{right}</div>
    </div>"""


def foot(page: int, total: int = 4) -> str:
    return (f'<div class="foot"><span>参数化两级齿轮减速器 · 作品提交表</span>'
            f'<span>{page} / {total}</span></div>')


def page1() -> str:
    return f"""
<section class="page">
  <div class="pad">
    {head(1, 4, "作品提交表 · VIBE CODING × CAD", "参数化两级齿轮减速器",
          "1281 行代码 · 20 零件 · 3 套方案<br>7 条单测 · CI 全绿 · 8 页作品集")}
    <div class="small" style="margin:-1mm 0 4mm;">
      提交人：<b>［待填：姓名 / 联系方式］</b>　·　提交日期：2026-12-11　·　作品性质：个人独立作品
    </div>

    <div class="grid2">
      <div class="field full">
        <div class="flabel">① 作品名称与简介</div>
        <div class="fbody">
          <b>《参数化两级齿轮减速器》</b>——不画一张草图，用自然语言驱动 AI 写 CadQuery 脚本，
          从渐开线齿廓公式自动生成整台两级直齿圆柱齿轮减速器（20 个零件），并输出
          <b>STEP 实体、DXF 下料图、SVG 工程图、6 张渲染图与工程校核报告</b>。<br>
          <b>解决的问题</b>：把"画 CAD"从手工点线面，变成可参数化、可复现、可批量出图的过程——
          一份 JSON 就是一个型号。<br>
          <b>亮点</b>：① 真 B-rep 实体（STEP 可直接进 SolidWorks / Fusion），不是贴图；
          ② 根切判据、啮合干涉、重合度 εα、Lewis 弯曲、Hertz 接触全部由脚本计算；
          ③ CI 每次 push 从零重建全部几何；④ 三组真实 bug 的「错误态 vs 修复后」同机位对照。
        </div>
      </div>

      <div class="field">
        <div class="flabel">② 作品 / 仓库链接</div>
        <div class="fbody">
          仓库：<span class="mono" style="font-size:7.6pt;">{REPO}</span><br>
          作品集：<span class="mono" style="font-size:7.6pt;">{REPO}/blob/main/portfolio/portfolio.pdf</span>
          <div style="margin-top:1.4mm;">
            <span class="tag">STEP 81.5 MB</span><span class="tag">DXF / SVG</span>
            <span class="tag">MIT</span><span class="tag">GitHub Actions ✓</span>
          </div>
        </div>
      </div>

      <div class="field">
        <div class="flabel">③ 作品附件材料</div>
        <div class="fbody">
          附件 <b>7 项</b>（见第 3 页清单）：总装剖切、齿轮副啮合、爆炸图、
          两组过程对照、参数对比图、8 页作品集 PDF。<br>
          无演示视频；过程以「逐轮渲染图 + 单测输出 + CI 记录」替代录屏。
        </div>
      </div>

      <div class="field">
        <div class="flabel">④ 使用的模型</div>
        <div class="fbody">
          Agent 平台：<b>DeepSeek Harness</b><br>
          底层模型：<b class="mono">deepseek-v4.1-flash</b><br>
          <span class="small">模型只负责写代码与脚本；几何由 OCP 内核计算，不依赖模型"想象"形状。
          这是能通过工程校核的前提。</span>
        </div>
      </div>

      <div class="field">
        <div class="flabel">⑤ 使用的工具 / Agent / 软件</div>
        <div class="fbody">
          <b>Agent</b>：DeepSeek Harness（工具调用：命令行 / 写文件 / git / gh）<br>
          <b>CAD 内核</b>：CadQuery 2.5.2 + OpenCASCADE（ocp 7.7.2）<br>
          <b>语言库</b>：Python 3.12、numpy、Pillow<br>
          <b>渲染</b>：自写软光栅（Z-buffer，不依赖 OpenGL）<br>
          <b>版本 / CI</b>：git、GitHub CLI、GitHub Actions<br>
          <b>排版</b>：自写 HTML → Edge 无头打印 PDF
        </div>
      </div>

      <div class="field full">
        <div class="flabel">一句话总结</div>
        <div class="fbody">
          这台减速器的每一个齿轮、每一根轴、每一个轴承孔，都是脚本算出来、AI 写出来、我逐张图验收过的——
          <b>人负责判断，AI 负责实现，CAD 内核负责精确。</b>
        </div>
      </div>
    </div>

    <div style="display:grid; grid-template-columns:repeat(5,1fr); gap:3mm; margin-top:3.4mm;">
      <div style="background:#f7f8fa;border:1px solid #e6e9ee;border-radius:1.4mm;padding:2.4mm;text-align:center;">
        <div class="mono" style="font-size:14pt;font-weight:700;">1281</div>
        <div class="small" style="font-size:7.2pt;">行手写代码</div>
      </div>
      <div style="background:#f7f8fa;border:1px solid #e6e9ee;border-radius:1.4mm;padding:2.4mm;text-align:center;">
        <div class="mono" style="font-size:14pt;font-weight:700;">20</div>
        <div class="small" style="font-size:7.2pt;">个零件的整机</div>
      </div>
      <div style="background:#f7f8fa;border:1px solid #e6e9ee;border-radius:1.4mm;padding:2.4mm;text-align:center;">
        <div class="mono" style="font-size:14pt;font-weight:700;">3</div>
        <div class="small" style="font-size:7.2pt;">套参数方案</div>
      </div>
      <div style="background:#f7f8fa;border:1px solid #e6e9ee;border-radius:1.4mm;padding:2.4mm;text-align:center;">
        <div class="mono" style="font-size:14pt;font-weight:700;">7/7</div>
        <div class="small" style="font-size:7.2pt;">数学层单测通过</div>
      </div>
      <div style="background:#f7f8fa;border:1px solid #e6e9ee;border-radius:1.4mm;padding:2.4mm;text-align:center;">
        <div class="mono" style="font-size:14pt;font-weight:700;">81.5<span style="font-size:7.6pt;">MB</span></div>
        <div class="small" style="font-size:7.2pt;">STEP 实体（CI 重建）</div>
      </div>
    </div>
  </div>
  {foot(1)}
</section>
"""


def page2() -> str:
    return f"""
<section class="page">
  <div class="pad">
    {head(2, 4, "作品提交表 · 续", "产出流程与交互方式",
          "11 轮对话 · 其中 6 轮看图返工<br>5 个 bug 被抓出来")}

    <div class="field full" style="margin-bottom:3.4mm;">
      <div class="flabel">⑥ Vibe Coding 产出流程 / Skill 说明</div>
      <div class="fbody">
        <b>输入</b>：自然语言需求（"做一个参数化减速器，能改参数、要出图、要工程校核"）+ 逐轮视觉反馈。<br>
        <b>处理</b>：
        ① 拆需求、定选题（否决法兰/支架等更简单的题，选"对错一眼可辨"的齿轮）；
        ② <b>先写纯数学层</b>（渐开线、变位、根切、重合度、啮合干涉），用 7 条断言自测；
        ③ 实体层（齿轮/阶梯轴/轴承/端盖/箱体，OCP 布尔运算）；
        ④ 装配层（三轴布局、齿相位对齐、箱体挖孔、爆炸位移）；
        ⑤ 出图层（6 机位软光栅渲染、手写 DXF R12、SVG 工程图、Markdown 报告）；
        ⑥ 跑 → 出图 → 读图挑错 → 改 → 重出，共 <b>11 轮对话迭代，其中 6 轮是看图返工</b>。<br>
        <b>输出</b>：STEP / STL / DXF / SVG / 6 PNG / <span class="mono">spec.md</span> +
        <span class="mono">metrics.json</span> / 8 页作品集 PDF。<br>
        <b>自建工具脚本</b>：<span class="mono">bootstrap_venv.py</span>（绕过 pip 依赖解析、手工重定位 OCP 的
        <span class="mono">.data/platlib</span>）、<span class="mono">check_mesh_phase.py</span>
        （布尔求交量穿透，验证齿相位：380 mm³ → 0.26 mm³）。
      </div>
    </div>

    <div class="grid3">
      <div class="field">
        <div class="flabel">⑦ 交互方式</div>
        <div class="fbody">
          纯中文自然语言对话，<b>以「贴图 + 指位置」为主要反馈形式</b>；执行全部经由 Agent 工具调用
          （命令行 / 写文件 / git）。<b>人不手写代码、不打开任何 CAD 界面</b>；
          但每一轮"这样不对"由人给出。
        </div>
      </div>
      <div class="field">
        <div class="flabel">⑧ 核心 Prompt 与交互记录</div>
        <div class="fbody">
          核心指令 4 条原文见第 4 页。<br>
          <b>完整记录</b>：<br>
          <span class="mono" style="font-size:7.4pt;">{REPO}/blob/main/docs/vibe-coding-log.md</span><br>
          <span class="mono" style="font-size:7.4pt;">{REPO}/blob/main/prompts/prompts-actual.md</span>
        </div>
      </div>
      <div class="field">
        <div class="flabel">⑨ 人工修改程度与说明</div>
        <div class="fbody">
          <b>代码 100% 由 AI 生成</b>（人未手写一行）；<b>人工介入约 15–20%</b>，
          全部在判断与范围：定需求与选题、每轮看图验收并给出可执行指令、划定"强度只做筛选级"。
          共修 <b>5 个 bug</b>（第 4 页）。
        </div>
      </div>
    </div>

    <div class="field full" style="margin-top:3.4mm;">
      <div class="flabel">流程示意（人 / AI / 内核 三方分工）</div>
      <div style="display:flex; align-items:center; gap:2.6mm; font-size:8.2pt; margin-top:0.6mm;">
        <div style="background:#fdf8f2; border:1px solid #f0dbc4; border-radius:1.4mm; padding:2mm 3mm;">
          <b class="mono" style="color:#b06a2c;">人</b>　提需求 / 看图判断"不对"
        </div>
        <div style="color:#b0b7bf;">→</div>
        <div style="background:#f4f6f9; border:1px solid #e2e7ee; border-radius:1.4mm; padding:2mm 3mm;">
          <b class="mono" style="color:#37576e;">AI</b>　写代码 / 调工具 / 跑脚本
        </div>
        <div style="color:#b0b7bf;">→</div>
        <div style="background:#f4f6f9; border:1px solid #e2e7ee; border-radius:1.4mm; padding:2mm 3mm;">
          <b class="mono" style="color:#37576e;">OCP</b>　布尔运算 / 精确几何
        </div>
        <div style="color:#b0b7bf;">→</div>
        <div style="background:#f4f6f9; border:1px solid #e2e7ee; border-radius:1.4mm; padding:2mm 3mm;">
          <b class="mono" style="color:#37576e;">渲染</b>　出图给回人判断
        </div>
        <div style="color:#b0b7bf;">↺</div>
      </div>
    </div>

    <div class="field full" style="margin-top:3.4mm;">
      <div class="flabel">现场可复现（3 条命令；不含渲染约 1 分钟，含 6 张渲染约 2.5 分钟）</div>
      <div class="mono" style="font-size:7.8pt; line-height:1.95; background:#f7f8fa;
                  border-radius:1.4mm; padding:2.4mm 3mm; color:#3d4650;">
        python scripts/bootstrap_venv.py&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# 装 CAD 内核（自建 wheel 安装器，绕过 pip 依赖解析）<br>
        .venv/Scripts/python tests/test_gear.py&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# 7 条数学层单测<br>
        .venv/Scripts/python build.py&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# 生成 STEP / STL / DXF / SVG / 报告 + 6 张渲染
      </div>
    </div>
  </div>
  {foot(2)}
</section>
"""


def page3() -> str:
    rows = "".join(
        f"""<tr>
          <td style="width:34%; padding:1.2mm 2mm;">
            <img src="attachments/{dst}" style="width:100%;height:18mm;object-fit:cover;
                 border:1px solid #e6e9ee;border-radius:1mm;">
          </td>
          <td style="width:26%; padding:1.2mm 2mm; font-family:Consolas,monospace; font-size:7pt;
                     vertical-align:middle;">{dst}</td>
          <td class="small" style="padding:1.2mm 2mm; vertical-align:middle;">{note}</td>
        </tr>""" for dst, _, note in ATTACHMENTS)

    return f"""
<section class="page">
  <div class="pad">
    {head(3, 4, "附件材料", "7 项附件（截图 + 作品集 PDF）",
          "均可直接打开 · 与仓库文件一一对应")}

    <div style="display:flex; gap:7mm; flex:1;">
      <div style="width:62%;">
        <table>
          {rows}
          <tr>
            <td style="padding:1.6mm 2mm;">
              <div style="height:18mm;display:flex;align-items:center;justify-content:center;
                          background:#f7f8fa;border:1px solid #e6e9ee;border-radius:1mm;
                          font-size:8pt;color:#5d6672;">PDF · 8 页</div>
            </td>
            <td style="width:26%; padding:1.2mm 2mm; font-family:Consolas,monospace; font-size:7pt;
                       vertical-align:middle;">作品集_8页.pdf</td>
            <td class="small" style="padding:1.2mm 2mm; vertical-align:middle;">
              过程与结果同册：需求 → 四层方法 → 三组失败态对照 → 六图 → 数据 → 交付物 → 边界</td>
          </tr>
        </table>
      </div>

      <div style="width:38%; display:flex; flex-direction:column; gap:3.4mm;">
        <div class="field">
          <div class="flabel">可被交叉验证的 5 个入口</div>
          <div class="fbody">
            <ul>
              <li><b>STEP 实体</b>：<span class="mono">samples/S1_pinion_z17.step</span>，下载即开</li>
              <li><b>DXF 下料图</b>：<span class="mono">samples/S1_wheel_z51.dxf</span></li>
              <li><b>工程校核</b>：<span class="mono">out/A_standard_i9/spec.md</span></li>
              <li><b>单测</b>：<span class="mono">tests/test_gear.py</span>（7/7 通过）</li>
              <li><b>CI 记录</b>：Actions 页面，每次 push 从零重建 81.5 MB STEP</li>
            </ul>
          </div>
        </div>
        <div class="field">
          <div class="flabel">说明</div>
          <div class="fbody small">
            STEP / STL 共 81.5 MB，未入 git；由 CI 重建并以 artifact 形式提供（15.8 MB）。
            仓库内留单件 STEP / DXF，便于直接验证"这不是图片，是实体和图纸"。
          </div>
        </div>
        <div class="field" style="flex:1;">
          <div class="flabel">如需补充材料</div>
          <div class="fbody small">
            可提供：① 完整对话记录导出（Markdown / JSON）；② 屏幕录制的建模与出图过程；
            ③ 换一组参数（如 i=12.6 的 B 方案）现场重跑，验证"一份 JSON 一个型号"。<br><br>
            以上均可在 30 分钟内补齐。
          </div>
        </div>
      </div>
    </div>
  </div>
  {foot(3)}
</section>
"""


def page4() -> str:
    prompts = [
        ("P1 · 定方向", "帮我做一个能当作品集的项目：参数化 CAD，机械方向，用脚本生成实体，"
                       "要能体现出「我用 AI 写代码来画图」这件事。最后要有图、有 STEP、有校核。"),
        ("P2 · 先数学后实体", "先别碰 CAD 内核。渐开线齿廓、变位、根切、重合度、啮合干涉，用纯 numpy 写，"
                          "我要能单测。数学对了再长实体。"),
        ("P3 · 看图反馈（第 4 轮）", "轴向视图里小齿轮上有个白色的齿形缺口，看着像被咬掉一块。"
                                "检查键槽的切割深度。"),
        ("P4 · 定量反馈（第 8 轮）", "还是看不到齿轮。数一下图里齿轮颜色的像素有多少。"
                                "（结果 0 —— 顺着查到深度测试方向反了）"),
    ]
    blocks = "".join(f"""<div class="prompt"><div class="who">{k}</div>
      <div style="margin-top:0.8mm;">{v}</div></div>""" for k, v in prompts)

    bugs = [
        ("键槽切穿齿圈", "切槽矩形从孔壁量起，却写成 <span class='mono'>bore_d/2 + t</span>，多切半个孔径", "孔壁向外只挖 t"),
        ("轴承比端壁厚", "端墙取 6 mm，但 6204 宽 14 mm，轴承凸出箱体", "t_end 由轴承宽反推 = B+3"),
        ("齿廓自交", "齿根圆弧走反，最大边长 8.6 mm（正常 &lt; 3 mm）", "重排点序 + 接缝去重"),
        ("深度缓冲方向反", "写成「越小越近」，每帧画内表面；双面光照让它看起来正常", "缓冲 -inf、z 大者胜"),
        ("相机 / 剖切方向", "沿 Y 看到的是齿轮侧边；剖切又切错侧。顺带证伪了齿相位错——布尔求交 380→0.26 mm³", "机位与剖切侧都跟相机绑定"),
    ]
    bug_rows = "".join(
        f'<tr><td style="width:22%; font-weight:700; padding:1.5mm 2mm;">{a}</td>'
        f'<td class="small" style="width:50%; padding:1.5mm 2mm;">{b}</td>'
        f'<td class="small ok" style="padding:1.5mm 2mm;">→ {c}</td></tr>' for a, b, c in bugs)

    return f"""
<section class="page">
  <div class="pad">
    {head(4, 4, "核心 Prompt 与人工介入", "原话（未润色）+ 我实际改了什么",
          "4 条核心指令 · 5 个 bug<br>人工占比 0% 字符 / 约 20% 判断")}

    <div style="display:flex; gap:7mm;">
      <div style="width:42%;">
        <div style="font-size:9pt; font-weight:700; margin-bottom:2.4mm; color:#37576e;">核心指令（原文）</div>
        {blocks}
      </div>
      <div style="width:58%;">
        <div style="font-size:9pt; font-weight:700; margin-bottom:1.6mm; color:#37576e;">人工改过的 5 个 bug</div>
        <table>{bug_rows}</table>
        <div class="field" style="margin-top:3mm;">
          <div class="flabel">人工占比怎么估的</div>
          <div class="fbody">
            按<b>字符</b>算：人写的代码 = 0 → <b>0%</b>。
            按<b>工时</b>算：AI 约 80%，人约 20%——但人的 20% 是<b>决定性的</b>：
            这 5 个 bug 都不报错、<span class="mono">isValid()</span> 全过、明暗也正常，
            没有"这张图不对"的判断，它们会全部留在成品里。
          </div>
        </div>
      </div>
    </div>

    <div style="margin-top:3.4mm;">
      <div style="font-size:9pt; font-weight:700; color:#37576e; margin-bottom:2mm;">
        物证：同一套代码复跑「错误态 → 修复后」（同机位、不换角度）
      </div>
      <div style="display:grid; grid-template-columns:repeat(4,1fr); gap:3.4mm;">
        <div>
          <div style="height:42mm; background:#f5f6f8; position:relative; overflow:hidden;">
            <img src="attachments/04_过程对照_键槽.png" style="width:100%;height:100%;object-fit:cover;">
            <span style="position:absolute;left:1.4mm;top:1.4mm;background:#8c3b2f;color:#fff;
                         font-size:6.4pt;padding:0.4mm 1.4mm;border-radius:0.8mm;">错误态</span>
          </div>
          <div class="small" style="font-size:7.4pt;margin-top:1.2mm;">键槽切穿齿圈</div>
        </div>
        <div>
          <div style="height:42mm; background:#f5f6f8; position:relative; overflow:hidden;">
            <img src="attachments/07_修复后_键槽.png" style="width:100%;height:100%;object-fit:cover;">
            <span style="position:absolute;left:1.4mm;top:1.4mm;background:#2e7d4f;color:#fff;
                         font-size:6.4pt;padding:0.4mm 1.4mm;border-radius:0.8mm;">修复后</span>
          </div>
          <div class="small" style="font-size:7.4pt;margin-top:1.2mm;">只剩正常键槽缺口</div>
        </div>
        <div>
          <div style="height:42mm; background:#f5f6f8; position:relative; overflow:hidden;">
            <img src="attachments/05_过程对照_深度.png" style="width:100%;height:100%;object-fit:cover;">
            <span style="position:absolute;left:1.4mm;top:1.4mm;background:#8c3b2f;color:#fff;
                         font-size:6.4pt;padding:0.4mm 1.4mm;border-radius:0.8mm;">错误态</span>
          </div>
          <div class="small" style="font-size:7.4pt;margin-top:1.2mm;">渲染成内表面，看不见内部</div>
        </div>
        <div>
          <div style="height:42mm; background:#f5f6f8; position:relative; overflow:hidden;">
            <img src="attachments/01_总装剖切.png" style="width:100%;height:100%;object-fit:cover;">
            <span style="position:absolute;left:1.4mm;top:1.4mm;background:#2e7d4f;color:#fff;
                         font-size:6.4pt;padding:0.4mm 1.4mm;border-radius:0.8mm;">修复后</span>
          </div>
          <div class="small" style="font-size:7.4pt;margin-top:1.2mm;">两级传动正常可见</div>
        </div>
      </div>
    </div>
  </div>
  {foot(4)}
</section>
"""


def build() -> None:
    prep_attachments()
    html = ("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
            "<title>作品提交表 · 参数化两级齿轮减速器</title>"
            f"<style>{CSS}</style></head><body>"
            + page1() + page2() + page3() + page4() + "</body></html>")
    HTML.write_text(html, encoding="utf-8")
    print(f"[html] {HTML.name} {len(html)/1024:.0f} KB")
    if PDF.exists():
        PDF.unlink()
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-first-run",
                    "--no-pdf-header-footer", "--print-to-pdf-no-header",
                    f"--print-to-pdf={PDF}", HTML.as_uri()], capture_output=True)
    print(f"[pdf ] {PDF.name} {PDF.stat().st_size/1024:.0f} KB" if PDF.exists() else "[pdf ] 生成失败")


if __name__ == "__main__":
    build()
