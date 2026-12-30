# CLAUDE.md

请先完整阅读 [AGENTS.md](AGENTS.md)，其中定义了本仓库的医疗事实保真原则、隐私边界、结构化输入规范（`templates/intake_schema.json`）、两种 PDF 实现路线（JSON 自动生成 vs 增量修补与跨页重排）、Ghostscript 矢量转曲命令以及交付前视觉 QA 清单。

常用命令：

```bash
pip install -r requirements.txt
# 1. 从 JSON 生成（推荐）
python scripts/generate_from_json.py --input examples/demo_intake.json --preview-dir output/preview
# 2. 复现旧 PDF 增量更新与跨页重排示例
python examples/build_demo_base.py
python examples/update_summary.py
```

不要提交真实病历、个人 `intake.json`、生成的 `*.pdf` 或 `*_audit.json`。
