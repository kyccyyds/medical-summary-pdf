---
name: medical-summary-pdf
description: Generate or incrementally update printable, cross-viewer safe Chinese medical history summary PDFs using PyMuPDF and optional Ghostscript vector outlining, strictly following factual accuracy and local-only privacy rules.
---

# Medical Summary PDF Skill

当用户要求「整理病史摘要 / 复诊速览 / 生成给医生看的 PDF / 更新已有病史 PDF」时使用本技能。

## 工作流

1. **收集与核对事实（严禁编造）**
   - 参考 `templates/intake_schema.json` 整理患者提供的信息：主诉、更新日期、过敏史、核心速览要点、病程细节、既往就诊与用药（原文保留药名/规格/频次/疗程与患者反馈）、检查检验结果、本次想问医生的问题。
   - 任何缺失字段先向用户确认，或写「未提供 / 待确认」，绝不推测诊断或改写剂量。
2. **选择生成方式**
   - **新建或大幅修改**：在本地写入 `intake.json`（不提交 Git），运行：
     ```bash
     python scripts/generate_from_json.py --input intake.json --preview-dir output/preview
     ```
   - **严格保留旧版 PDF 版式做增量微调**：备份原 PDF，参考 `examples/update_summary.py` 使用白框遮盖 + `TextWriter` 基线对齐 + `show_pdf_page(clip=...)` 跨页重排，输出新文件与 `*_audit.json`。
3. **字体校验与可选矢量转曲**
   - 依赖内置 `pymupdf.Font("cjk")`，写前检查 `font.has_glyph` 与 `font.text_length`。
   - 若环境安装了 Ghostscript，脚本自动执行 `-sDEVICE=pdfwrite -dNoOutputFonts -dSAFER` 将文字转曲，并验证页数一致且零残留字体引用；保留一份 `*_embedded.pdf` 供后续复制编辑。
4. **视觉与内容 QA**
   - 打开 `output/preview/*.png` 逐页检查压线、截断、跨页表头、孤立标题和页脚页码。
   - 对照 `*_audit.json` 与用户原文逐字核对日期、药名、剂量、检验数值和患者反馈。
   - 提醒用户：本文件仅供就诊沟通参考，且若已转曲则无法选中复制文字。

详细规范与避坑清单见 `AGENTS.md`。
