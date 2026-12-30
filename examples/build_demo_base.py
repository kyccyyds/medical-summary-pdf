# -*- coding: utf-8 -*-
"""Build a completely fictional 2-page baseline PDF for incremental-update demos.

Run this first, then run ``examples/update_summary.py`` to see how an existing
PDF can be patched in place (year backfill + append one visit row + reflow
across Page 1 -> Page 2 via ``show_pdf_page(clip=...)`` + optional vector outlining).
"""

from pathlib import Path
import sys

try:
    import pymupdf
except ImportError:  # pragma: no cover
    import fitz as pymupdf

PAGE_W, PAGE_H = 595.28, 841.89
LEFT, RIGHT = 45.35, 549.92
COL_SPLIT_1, COL_SPLIT_2 = 163.08, 459.58
FONT = pymupdf.Font("cjk")
SIZE = 8.9664


def put(page, x, y, text, fontsize=SIZE, color=(0, 0, 0)):
    assert all(FONT.has_glyph(ord(c)) for c in text if not c.isspace()), text
    writer = pymupdf.TextWriter(page.rect)
    writer.append((x, y), text, font=FONT, fontsize=fontsize)
    writer.write_text(page, color=color, overlay=True)


def draw_row(page, top, bottom, c1_lines, c2_lines, c3_lines, fill=None):
    if fill is not None:
        page.draw_rect(pymupdf.Rect(LEFT, top, RIGHT, bottom), color=None, fill=fill)
    for x in (LEFT, COL_SPLIT_1, COL_SPLIT_2, RIGHT):
        page.draw_line((x, top), (x, bottom), color=(0, 0, 0), width=0.4)
    for y in (top, bottom):
        page.draw_line((LEFT, y), (RIGHT, y), color=(0, 0, 0), width=0.4)
    for idx, line in enumerate(c1_lines):
        put(page, 48.84, top + 10.7 + idx * 10.96, line)
    for idx, line in enumerate(c2_lines):
        put(page, 166.76, top + 10.7 + idx * 10.96, line)
    for idx, line in enumerate(c3_lines):
        put(page, 463.27, top + 10.7 + idx * 10.96, line)


def build_base(output_path: Path):
    doc = pymupdf.open()
    doc.new_page(width=PAGE_W, height=PAGE_H)
    doc.new_page(width=PAGE_W, height=PAGE_H)
    p1, p2 = doc[0], doc[1]

    # Header (Page 1)
    put(p1, 45.35, 48.0, "间断上腹胀满就诊病史摘要（虚构基准稿）", fontsize=15.0)
    put(p1, 45.35, 65.10, "更新于2025年4月10日", fontsize=SIZE)
    put(p1, 45.35, 86.0, "声明：本文件为 100% 虚构演示 PDF，用于演示增量更新与跨页重排。", fontsize=8.0, color=(0.45, 0.45, 0.45))

    # Symptoms summary block (fixed placeholder region)
    p1.draw_rect(pymupdf.Rect(LEFT, 102, RIGHT, 376), color=(0.75, 0.78, 0.76), fill=(0.97, 0.98, 0.98), width=0.5)
    put(p1, 56, 124, "一、主诉与病程概况（示例）", fontsize=10.5)
    summary_lines = [
        "患者：林某（虚构示例），女，32 岁    |    过敏史：无已知药物过敏（示例）",
        "主诉：间断餐后上腹胀满 4 个月，偶伴轻微反酸，夜间平躺过早时明显。",
        "加重因素：进食过快、辛辣油腻、睡前进食。缓解因素：少食多餐、温热饮食。",
        "关键阴性：无黑便、无呕血、无持续性剧烈腹痛、无吞咽困难或明显消瘦。",
        "（本区域在增量更新脚本中通过 copy_region 完整原样保留。）",
    ]
    for i, line in enumerate(summary_lines):
        put(p1, 56, 152 + i * 24, line, fontsize=9.0, color=(0.15, 0.18, 0.17))

    # Existing visit table (intentionally omits year on dates to show backfill)
    put(p1, 45.35, 400.0, "二、既往就诊与用药记录（示例）", fontsize=10.5)
    draw_row(
        p1, 408.0, 428.0,
        ["日期 / 医院"], ["处方 / 处理方案"], ["患者反馈"],
        fill=(0.93, 0.95, 0.94),
    )
    old_visits = [
        ("1 月 12 日", "示例社区医院", ["示例消化酶片 1 片／次，每日三次"], ["略减轻 2 天"]),
        ("2 月 3 日", "示例第一医院", ["示例黏膜保护剂 0.5 g／次，每日三次"], ["顶胀感仍明显"]),
        ("2 月 24 日", "示例第一医院", ["示例促动力药 B 5 mg／次，每日三次"], ["饭后改善明显"]),
        ("3 月 15 日", "示例第一医院", ["示例抑酸药 A 20 mg／晨起空腹"], ["夜间反酸减少"]),
        ("4 月 2 日", "示例第二医院", ["维持示例抑酸药 A 20 mg／晨起空腹"], ["整体尚可接受"]),
    ]
    y = 428.0
    for date_text, hosp, rx, fb in old_visits:
        draw_row(p1, y, y + 36.0, [date_text, hosp], rx, fb)
        y += 36.0

    # Exam rows sitting right below visit table on Page 1 (last 2 rows overflow to Page 2 during update)
    put(p1, 45.35, 624.0, "三、关键检查与检验结果（示例）", fontsize=10.5)
    draw_row(
        p1, 634.0, 654.0,
        ["日期"], ["项目与结果"], ["备注"],
        fill=(0.93, 0.95, 0.94),
    )
    exam_rows_p1 = [
        (["2025 年 2 月 26 日"], ["C13 呼气试验（示例）：阴性（DOB 1.2）"], ["空腹检测"]),
        (["2025 年 2 月 26 日"], ["血常规（示例）：均在参考范围内"], ["无贫血提示"]),
        (["2025 年 3 月 16 日"], ["上腹部超声（示例）：未见明显异常回声"], ["结论原文"]),
        (["2025 年 4 月 3 日"], ["肝功能与淀粉酶（示例）：均在参考范围内"], ["基线核对"]),
    ]
    ey = 654.0
    for c1, c2, c3 in exam_rows_p1:
        draw_row(p1, ey, ey + 30.0, c1, c2, c3)
        ey += 30.0
    # Footer page 1
    put(p1, 45.35, 822.0, "虚构演示基准稿 · 第 1 页", fontsize=7.5, color=(0.45, 0.45, 0.45))

    # Page 2 continuation header + notes
    put(p2, 45.35, 42.0, "间断上腹胀满就诊病史摘要（虚构基准稿）· 续页", fontsize=9.5, color=(0.3, 0.3, 0.3))
    p2.draw_line((LEFT, 50), (RIGHT, 50), color=(0.75, 0.78, 0.76), width=0.5)
    put(p2, 45.35, 160.0, "四、本次就诊想向医生确认的问题（示例）", fontsize=10.5)
    questions = [
        "1. 症状缓解后，现有药物是否需要巩固或逐步减量？",
        "2. 现有检查是否提示需要进一步安排胃镜检查？",
        "3. 日常饮食与症状记录还有哪些建议重点关注的指标？",
    ]
    for i, q in enumerate(questions):
        put(p2, 52.0, 188.0 + i * 24.0, q, fontsize=9.2)
    put(p2, 45.35, 822.0, "虚构演示基准稿 · 第 2 页", fontsize=7.5, color=(0.45, 0.45, 0.45))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.set_metadata({"title": "间断上腹胀满就诊病史摘要（虚构基准稿）", "creator": "medical-summary-pdf demo"})
    doc.save(output_path, garbage=4, deflate=True)
    doc.close()
    print(f"已生成虚构基准 PDF：{output_path}")


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "output" / "demo_base.pdf"
    build_base(out)
