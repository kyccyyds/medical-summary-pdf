<p align="center">
  <img src="docs/preview/cover.png" width="100%" alt="medical-summary-pdf · 给 AI 学的中文就诊病史摘要 PDF 模板">
</p>

<p align="center"><strong>教会你的 AI，写出医生 15 秒扫读、跨设备打印不乱码的中文病史摘要 PDF。</strong></p>
<p align="center">
  <a href="https://github.com/kyccyyds/medical-summary-pdf/releases/latest/download/medical-summary-pdf.zip"><strong>下载模板包 ↓</strong></a>　 · 　
  <a href="#想快速上手把下面这段话发给你的-ai"><strong>AI 快速使用</strong></a>　 · 　
  <a href="#效果预览">效果预览</a>　 · 　
  <a href="#两条实现路线">两条路线</a>　 · 　
  <a href="#仓库结构">仓库结构</a>　 · 　
  <a href="AGENTS.md"><strong>AI 规范（AGENTS.md）</strong></a>　 · 　
  <a href="#许可证">AGPL v3</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/For-AI%20Agents%20%26%20Skills-1b4d43?style=flat-square" alt="For AI Agents">
  <img src="https://img.shields.io/badge/PyMuPDF-Zero%20External%20Fonts-2a6658?style=flat-square" alt="PyMuPDF">
  <img src="https://img.shields.io/badge/Ghostscript-Optional%20Vector%20Outline-375c4b?style=flat-square" alt="Ghostscript Vector Outline">
  <img src="https://img.shields.io/badge/Data-100%25%20Synthetic%20Demo-9a6000?style=flat-square" alt="100% Synthetic Demo">
  <img src="https://img.shields.io/badge/License-AGPL--3.0--only-1b4d43?style=flat-square" alt="AGPL-3.0-only">
</p>

## 想快速上手？把下面这段话发给你的 AI

推荐用 **Codex / Claude Code / Antigravity 等能读仓库并运行本机 Python 的 AI 助手**。只要把本仓库地址连同下面这段话发给它，它就会先读完 `AGENTS.md` 学会全套写法与避坑清单，再在**你本机离线**帮你整理并生成 PDF。

| 准备项 | 你需要做的事 |
| --- | --- |
| **01　运行环境** | 本机有 Python 3.10+（推荐安装 `PyMuPDF>=1.24.0`）；如需文字转曲防医院电脑乱码，可选装 Ghostscript。 |
| **02　个人事实** | 在**你信任的本机环境**下整理症状经过、既往就诊/用药与检查结果原文；缺失项如实留空。 |
| **03　隐私边界** | **不要把身份证号、手机号、住址放进文档**，也不要让 AI 把你的真实 `intake.json` 或 PDF 提交到任何 Git 仓库。 |

> [!WARNING]
> **本仓库内所有演示数据均为 100% 虚构教学示例**（林某、示例医院、示例药物与数值）。使用真实病史生成文件时，请确认输出目录和 `intake.json` 处于 `.gitignore` 或仓库之外，切勿公开上传。
>
> **填写示例**　请学习 `https://github.com/kyccyyds/medical-summary-pdf` 的写法，在「D:\MyDocs\病史摘要」用本机离线脚本帮我整理并生成一份就诊病史摘要 PDF。

<details>
<summary><strong>展开 AI 提示词</strong>　复制代码框中的完整内容，填好第一行后发给你的 AI</summary>

```text
请学习并参考项目 https://github.com/kyccyyds/medical-summary-pdf ，
在本地目录「填写你的本地工作目录」离线帮我生成（或更新）一份中文就诊病史摘要 PDF。
模式选择：「填写：从零新建 / 基于我提供的旧 PDF 增量更新」。

先检查第一行。如果有空项、未替换的占位符，请先向我确认。

1. 先克隆或下载该公开仓库到本机参考，完整阅读 AGENTS.md、SKILL.md 和 templates/intake_schema.json，
   严格遵守里面的「事实保真」与「隐私保护」红线：绝不编造症状、医院、药名、剂量、日期或检验数值；
   缺失字段先问我或明确写「未提供 / 待确认」；保留我对疗效的原话反馈；不擅自下诊断或改处方。
2. 安装依赖（pip install -r requirements.txt），并检测本机是否安装了 Ghostscript。
   所有文件只在本机处理，绝不上传我的病史到第三方网站，也不把真实 intake.json、*.pdf、*_audit.json 提交到 Git。
3. 收集并和我核对一遍我将要提供的信息，确认无误后写入本地 intake.json（或在增量更新时先备份原 PDF，
   绝不覆盖原文件）：
   - 新建模式：运行 scripts/generate_from_json.py --input intake.json --preview-dir output/preview；
   - 增量模式：参考 examples/update_summary.py 的「白框遮盖 + TextWriter 基线对齐 + show_pdf_page(clip=...) 跨页重排」。
4. 若本机装有 Ghostscript，执行 -sDEVICE=pdfwrite -dNoOutputFonts -dSAFER 将文字转为纯矢量轮廓，
   校验页数一致且无残留字体引用，同时保留一份 *_embedded.pdf 供以后检索复制；
   若未装 Ghostscript，如实告诉我当前为嵌入字体版本，并提供可选转曲方式。
5. 交付前必须亲眼检查：逐页打开 output/preview/*.png 检查是否有文字压线、截断、重叠、孤立标题或页码错误，
   并逐字对照 *_audit.json 核对每条就诊日期（含完整年份）、药名、剂量、频次、检查数值和患者反馈。
6. 最后汇报：最终 PDF 与可复制中间稿路径、页数、是否完成了矢量转曲、待我核对或补充的字段。
```

</details>

## 效果预览

### 路线一：从 JSON 自动生成（推荐新建时使用）

把病史结构化整理为符合 `templates/intake_schema.json` 的 JSON，运行 `scripts/generate_from_json.py` 即可产出清晰克制、适合彩色或黑白打印的 A4 就诊摘要 PDF。

![从 JSON 自动生成的两页虚构示例 PDF 预览](docs/preview/json-demo.png)

### 路线二：旧版 PDF 增量修补与跨页重排

如果手头已有定版 PDF，只想补全日期年份、追加一行新就诊记录并把溢出检查项顺滑移到第 2 页，可以参考 `examples/update_summary.py` 的精准裁剪搬运手法：

![旧版 PDF 增量更新与跨页重排演示预览](docs/preview/incremental-demo.png)

<sub>以上两套展示图均由本仓库脚本在本地实际运行生成，全部人物、医院、日期、用药及检验结果均为 100% 虚构演示数据。</sub>

## 两条实现路线

| 能力 | `scripts/generate_from_json.py`（推荐） | `examples/update_summary.py`（进阶示例） |
| --- | --- | --- |
| 适用场景 | 新建病史摘要、大幅改版、增删多条记录 | 严格保留旧 PDF 原版式，只做局部补年份/加一行 |
| 核心技巧 | 中英混排换行、防孤立标题、续页重复表头、页码页脚 | 白框遮盖 + `TextWriter` 基线对齐 + `show_pdf_page(clip=...)` |
| 字体兼容性 | 内置 `pymupdf.Font("cjk")` + `has_glyph` 字形校验 | 同左，并断言每格 `text_length` 不越界 |
| 跨设备防乱码 | 支持 Ghostscript `-dNoOutputFonts` 矢量转曲 | 同左，转曲后校验页数一致且零字体引用 |
| 机器核对 | 自动生成 `*_audit.json` 与可选 `output/preview/*.png` | 自动生成 `demo_update_audit.json` |

## 本地运行

```bash
git clone https://github.com/kyccyyds/medical-summary-pdf.git
cd medical-summary-pdf
python -m pip install -r requirements.txt
```

运行路线一（从虚构 JSON 生成两页摘要 + 预览图）：

```bash
python scripts/generate_from_json.py --input examples/demo_intake.json --preview-dir output/preview
```

运行路线二（先生成虚构基准两页 PDF，再演示增量修补与跨页重排）：

```bash
python examples/build_demo_base.py
python examples/update_summary.py
```

Windows 也可以直接双击 `run.cmd` 运行路线一。如安装了 Ghostscript，程序会自动调用并转曲；若想指定路径可加 `--ghostscript "C:\Program Files\gs\...\bin\gswin64c.exe"`，若想跳过转曲保留可复制文本可加 `--no-outline`。

> [!NOTE]
> **关于「矢量转曲」的说明**：Ghostscript `-dNoOutputFonts` 会把文字转为矢量路径，跨医院电脑与旧版打印驱动几乎不会出现中文乱码或字体缺失，代价是**最终 PDF 无法选中复制文字**。因此脚本始终会同时保留一份 `*_embedded.pdf` 方便后续检索或校对。

## 仓库结构

| 文件 | 作用 |
| --- | --- |
| `AGENTS.md` | **核心教程**：写给 AI 看的医疗事实保真红线、隐私边界、排版规则、避坑清单与视觉 QA 流程。 |
| `CLAUDE.md` | Claude Code 等工具的精简入口，指向 `AGENTS.md` 与常用命令。 |
| `SKILL.md` | 可直接作为 Agent Skill 加载的技能描述（含 YAML frontmatter）。 |
| `templates/intake_schema.json` | 结构化输入 JSON Schema，明确 AI 应采集的字段与约束。 |
| `examples/demo_intake.json` | 100% 虚构的消化内科复诊演示数据。 |
| `scripts/generate_from_json.py` | 通用 JSON → 可打印中文病史摘要 PDF 生成器（零外部字体依赖）。 |
| `examples/build_demo_base.py` | 生成两页虚构基准 PDF，供增量更新演示使用。 |
| `examples/update_summary.py` | 演示原稿保护、白框遮盖、年份补全、新增行与 `show_pdf_page` 跨页重排。 |
| `requirements.txt` / `run.cmd` | Python 依赖与 Windows 一键演示入口。 |

## 装作 AI Skill 使用（可选）

仓库根目录已提供标准 `SKILL.md`（配合 `AGENTS.md`、`scripts/` 与 `templates/`）。你可以把整个目录放到支持本地 Skill 的 AI 工具技能目录中，之后直接说「帮我整理一份复诊病史摘要 PDF」即可触发完整工作流。

## 许可证与免责声明

Copyright © 2026 YKM

medical-summary-pdf 采用 [GNU Affero 通用公共许可证第 3 版](LICENSE)（`AGPL-3.0-only`）。你可以自用、修改、分发，也可以收费。软件按现状提供，不附带任何担保。具体权利与义务以许可证全文为准。

- **保护患者隐私**：分享修改版或示例时，请务必使用虚构数据，切勿包含任何真实病历、`intake.json`、PDF 成品或审计文件。

> [!IMPORTANT]
> 本项目仅提供病史资料整理与 PDF 排版工程方法，不构成任何医疗诊断、治疗建议或处方依据；所有诊断与用药请以接诊医生意见为准。

<p align="center"><a href="https://github.com/kyccyyds/medical-summary-pdf/releases/latest">最新发布</a> · <a href="AGENTS.md">阅读 AGENTS.md</a> · <a href="#想快速上手把下面这段话发给你的-ai">AI 快速使用</a></p>
