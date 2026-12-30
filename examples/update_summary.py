# -*- coding: utf-8 -*-
"""Demonstrate surgical in-place PDF patching and cross-page reflow.

This is the desensitized teaching counterpart of a real two-page medical summary
updater. It demonstrates five reusable PDF engineering techniques:
1. White-rectangle masking + baseline-aligned ``TextWriter`` replacement.
2. Glyph coverage (``has_glyph``) and cell width (``text_length``) assertions.
3. Appending a new visit row with exact hairline gridlines.
4. Shifting lower sections and overflowing rows onto Page 2 via ``show_pdf_page(clip=...)``.
5. Producing ``content_audit.json`` and optionally outlining fonts to vectors via Ghostscript.
"""

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

try:
    import pymupdf
except ImportError:  # pragma: no cover
    import fitz as pymupdf


def find_ghostscript(explicit=None):
    if explicit:
        candidate = Path(explicit).expanduser()
        if candidate.is_file():
            return str(candidate)
        raise FileNotFoundError(f"指定的 Ghostscript 不存在：{candidate}")
    for name in ("gs", "gswin64c", "gswin32c"):
        found = shutil.which(name)
        if found:
            return found
    for env_name in ("ProgramFiles", "ProgramFiles(x86)"):
        folder = os.environ.get(env_name)
        if folder:
            for pattern in ("gs*/bin/gswin64c.exe", "gs*/bin/gswin32c.exe"):
                for candidate in sorted((Path(folder) / "gs").glob(pattern), reverse=True):
                    if candidate.is_file():
                        return str(candidate)
    for candidate in ("/opt/homebrew/bin/gs", "/usr/local/bin/gs"):
        if Path(candidate).is_file():
            return candidate
    return None


def main():
    parser = argparse.ArgumentParser(description="在虚构基准 PDF 上演示增量更新、跨页重排与矢量转曲。")
    parser.add_argument("--base", type=Path, help="基准两页 PDF 路径（默认 output/demo_base.pdf）")
    parser.add_argument("--output", type=Path, help="输出 PDF 路径（默认 output/demo_updated.pdf）")
    parser.add_argument("--ghostscript", help="Ghostscript 可执行文件路径（可选）")
    parser.add_argument("--require-outline", action="store_true", help="强制要求 Ghostscript 矢量转曲")
    args = parser.parse_args()

    work = Path(__file__).resolve().parent.parent / "output"
    work.mkdir(parents=True, exist_ok=True)
    source_path = args.base.resolve() if args.base else (work / "demo_base.pdf").resolve()
    if not source_path.is_file():
        raise FileNotFoundError(f"缺少基准 PDF：{source_path}，请先运行 python examples/build_demo_base.py")

    source = pymupdf.open(source_path)
    if len(source) != 2:
        raise ValueError(f"示例脚本要求基准 PDF 为 2 页，当前为 {len(source)} 页。")

    w, h = source[0].rect.width, source[0].rect.height
    font = pymupdf.Font("cjk")
    size = 8.9664

    def put(page, x, y, text, fontsize=size):
        assert all(font.has_glyph(ord(c)) for c in text if not c.isspace()), text
        writer = pymupdf.TextWriter(page.rect)
        writer.append((x, y), text, font=font, fontsize=fontsize)
        writer.write_text(page, color=(0, 0, 0), overlay=True)

    # 1. Update header date & backfill missing year in Column 1 of existing visits table.
    page = source[0]
    page.draw_rect(pymupdf.Rect(44.9, 55.4, 232, 68.6), color=None, fill=(1, 1, 1))
    put(page, 45.35, 65.10, "更新于2025年4月18日")

    dates = [
        (1, 12, 438.7),
        (2, 3, 474.7),
        (2, 24, 510.7),
        (3, 15, 546.7),
        (4, 2, 582.7),
    ]
    date_labels = []
    for month, day, baseline in dates:
        label = f"2025 年 {month} 月 {day} 日"
        assert font.text_length(label, fontsize=size) < 109
        page.draw_rect(pymupdf.Rect(47.8, baseline - 8.2, 161.8, baseline + 2.2), color=None, fill=(1, 1, 1))
        put(page, 48.84, baseline, label)
        date_labels.append(label)

    # 2. Compose updated 2-page document with exact clipping & reflow.
    out = pymupdf.open()
    out.new_page(width=w, height=h)
    out.new_page(width=w, height=h)
    p1, p2 = out[0], out[1]

    def copy_region(dst_page, src_idx, y_start, y_end, dst_y):
        dst_page.show_pdf_page(
            pymupdf.Rect(0, dst_y, w, dst_y + (y_end - y_start)),
            source, src_idx, clip=pymupdf.Rect(0, y_start, w, y_end),
        )

    # Keep header, symptoms summary, and all 5 prior visits intact (y=0..608).
    copy_region(p1, 0, 0, 608.0, 0)

    # Append new visit row (y=608..644) with crisp 0.4pt gridlines.
    top, bottom = 608.0, 644.0
    for x in (45.35, 163.08, 459.58, 549.92):
        p1.draw_line((x, top), (x, bottom), color=(0, 0, 0), width=0.4)
    for y in (top, bottom):
        p1.draw_line((45.35, y), (549.92, y), color=(0, 0, 0), width=0.4)
    put(p1, 48.84, 620.0, "2025 年 4 月 12 日")
    put(p1, 48.84, 633.0, "示例第一医院")
    put(p1, 166.76, 620.0, "示例抑酸药 A 20 mg／晨起空腹；")
    put(p1, 166.76, 633.0, "示例促动力药 B 5 mg／餐前，每日三次。")
    put(p1, 463.27, 620.0, "刚调整方案，")
    put(p1, 463.27, 633.0, "暂观察疗效。")

    # Shift exams header + first 3 exam rows down to y=652..786 (from source y=610..744).
    copy_region(p1, 0, 610.0, 744.0, 652.0)
    # Keep Page 1 footer at original position.
    copy_region(p1, 0, 808.0, h, 808.0)

    # Page 2: keep continuation header (0..58), place overflowed 4th exam row (source y=744..774),
    # then append remaining Page 2 content cleanly below.
    copy_region(p2, 1, 0, 58.0, 0)
    put(p2, 45.35, 72.0, "三、关键检查与检验结果（续）", fontsize=9.2)
    copy_region(p2, 0, 743.7, 774.5, 80.0)
    copy_region(p2, 1, 136.0, h, 136.0)

    out.set_metadata({
        "title": "间断上腹胀满就诊病史摘要（更新于2025年4月18日）",
        "subject": "演示增量更新：补全年份、新增 2025-04-12 复诊记录并跨页重排",
    })
    embedded_path = work / "demo_updated_embedded.pdf"
    out.save(embedded_path, garbage=4, deflate=True)
    out.close()
    source.close()

    # 3. Optional Ghostscript vector outlining (required in production print workflows when installed).
    final_path = args.output.resolve() if args.output else (work / "demo_updated.pdf").resolve()
    if final_path in (source_path, embedded_path.resolve()):
        raise ValueError("输出路径不能与基准 PDF 或中间 PDF 相同。")

    outline_applied = False
    gs_path = find_ghostscript(args.ghostscript)
    if gs_path:
        subprocess.run([
            gs_path, "-q", "-sDEVICE=pdfwrite", "-dNoOutputFonts",
            "-dCompatibilityLevel=1.7", "-dNOPAUSE", "-dBATCH", "-dSAFER",
            "-dAutoRotatePages=/None", f"-sOutputFile={final_path}",
            str(embedded_path),
        ], check=True)
        with pymupdf.open(final_path) as result:
            if len(result) != 2 or any(p.get_fonts(full=True) for p in result):
                raise RuntimeError("PDF 验证失败：应为两页，且文字应已转为矢量轮廓。")
        outline_applied = True
    elif args.require_outline:
        raise FileNotFoundError("未找到 Ghostscript，无法完成矢量转曲。")
    else:
        shutil.copy2(embedded_path, final_path)

    audit = {
        "update_date": "2025年4月18日",
        "previous_visit_dates": date_labels,
        "new_visit": {
            "date": "2025年4月12日",
            "hospital": "示例第一医院",
            "prescription": ["示例抑酸药 A 20 mg／晨起空腹", "示例促动力药 B 5 mg／餐前，每日三次"],
            "feedback": "刚调整方案，暂观察疗效",
        },
        "pages": 2,
        "outline_applied": outline_applied,
        "final_pdf": str(final_path),
    }
    (work / "demo_update_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
