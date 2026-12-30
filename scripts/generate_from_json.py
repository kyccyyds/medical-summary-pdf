# -*- coding: utf-8 -*-
"""Generate a clean, printable Chinese medical history summary PDF from JSON.

Uses PyMuPDF (``pymupdf``) with its built-in CJK font so it works identically on
Windows, macOS, and Linux without external font setup. When Ghostscript is
installed, it can additionally convert all glyphs to pure vector outlines
(``-dNoOutputFonts``) so hospital printers and PDF viewers never garble Chinese text.
"""

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

try:
    import pymupdf
except ImportError:  # pragma: no cover - legacy PyMuPDF < 1.24 fallback
    import fitz as pymupdf


# A4 dimensions in PDF points (1 pt = 1/72 inch)
PAGE_W, PAGE_H = 595.28, 841.89
MARGIN_L, MARGIN_R = 42.0, 42.0
MARGIN_T, MARGIN_B = 40.0, 44.0
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R
BODY_BOTTOM = PAGE_H - MARGIN_B

# Calm clinical palette (prints cleanly in both color and grayscale)
C_PRIMARY = (0.106, 0.302, 0.263)      # #1B4D43 deep sage-teal
C_PRIMARY_SOFT = (0.918, 0.949, 0.933) # #EAF2EE soft tint
C_INK = (0.094, 0.133, 0.125)          # #182220 body ink
C_MUTED = (0.353, 0.420, 0.396)        # #5A6B65 secondary text
C_LINE = (0.816, 0.859, 0.835)         # #D0DBD5 hairline rule
C_HEADER_BG = (0.949, 0.965, 0.957)    # #F2F6F4 table header
C_STRIPE_BG = (0.980, 0.988, 0.984)    # #FAFDFB subtle row stripe
C_WARN_BG = (1.000, 0.965, 0.882)      # #FFF6E1 demo badge background
C_WARN_INK = (0.604, 0.376, 0.000)     # #9A6000 demo badge text
C_WHITE = (1.0, 1.0, 1.0)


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


def assert_glyphs(font, text):
    missing = sorted({ch for ch in text if not ch.isspace() and not font.has_glyph(ord(ch))})
    if missing:
        raise ValueError(f"内置 CJK 字体缺少字形：{''.join(missing)}（请改用常见全角/ASCII 字符）")


def sanitize_punctuation(text):
    """Replace a few rare typographic symbols that built-in CJK fonts may omit."""
    replacements = {
        "\u2013": "-",   # en dash -> hyphen
        "\u2014": "—",
        "\u00a0": " ",
        "\u2022": "·",
    }
    out = str(text or "")
    for src, dst in replacements.items():
        out = out.replace(src, dst)
    return out


def wrap_text(text, font, fontsize, max_width):
    """Greedy line wrapper safe for mixed Chinese, English words, and newlines."""
    text = sanitize_punctuation(text)
    if not text:
        return [""]
    lines = []
    for paragraph in text.split("\n"):
        if not paragraph:
            lines.append("")
            continue
        current = ""
        idx = 0
        while idx < len(paragraph):
            ch = paragraph[idx]
            # Keep short ASCII word/number tokens together where possible.
            if ch.isascii() and (ch.isalnum() or ch in ".-_/"):
                end = idx + 1
                while end < len(paragraph) and paragraph[end].isascii() and (
                    paragraph[end].isalnum() or paragraph[end] in ".-_/"
                ):
                    end += 1
                token = paragraph[idx:end]
                idx = end
            else:
                token = ch
                idx += 1

            candidate = current + token
            if not current or font.text_length(candidate, fontsize=fontsize) <= max_width:
                current = candidate
            else:
                lines.append(current.rstrip())
                if font.text_length(token, fontsize=fontsize) <= max_width:
                    current = token.lstrip()
                else:
                    # Break extra-long token char by char.
                    chunk = ""
                    for tc in token:
                        if not chunk or font.text_length(chunk + tc, fontsize=fontsize) <= max_width:
                            chunk += tc
                        else:
                            lines.append(chunk)
                            chunk = tc
                    current = chunk
        lines.append(current.rstrip())
    return lines


def draw_text(page, x, y, text, font, fontsize, color=C_INK, bold=False):
    text = sanitize_punctuation(text)
    if not text:
        return
    assert_glyphs(font, text)
    writer = pymupdf.TextWriter(page.rect)
    writer.append((x, y), text, font=font, fontsize=fontsize)
    writer.write_text(page, color=color, overlay=True)
    if bold:
        # Subtle synthetic bold keeps zero external font dependency.
        writer2 = pymupdf.TextWriter(page.rect)
        writer2.append((x + 0.24, y), text, font=font, fontsize=fontsize)
        writer2.write_text(page, color=color, overlay=True)


def draw_round_rect(page, rect, radius=4.0, fill=None, color=None, width=0.5):
    page.draw_rect(rect, color=color, fill=fill, width=width, radius=min(radius / max(rect.height, 1), 0.5))


class SummaryBuilder:
    def __init__(self, data):
        self.data = data
        self.meta = data.get("meta", {})
        self.font = pymupdf.Font("cjk")
        self.doc = pymupdf.open()
        self.page = None
        self.y = MARGIN_T
        self.page_index = 0
        self.new_page(first=True)

    def new_page(self, first=False):
        self.page = self.doc.new_page(width=PAGE_W, height=PAGE_H)
        self.page_index += 1
        if first:
            self._draw_first_header()
        else:
            self._draw_continuation_header()

    def ensure_space(self, needed):
        if self.y + needed > BODY_BOTTOM:
            self.new_page(first=False)
            return True
        return False

    def _draw_first_header(self):
        # Top accent stripe
        self.page.draw_rect(pymupdf.Rect(0, 0, PAGE_W, 5.5), color=None, fill=C_PRIMARY)

        title = sanitize_punctuation(self.meta.get("title", "就诊病史摘要"))
        y_top = 34.0
        draw_text(self.page, MARGIN_L, y_top + 16, title, self.font, 17.5, color=C_PRIMARY, bold=True)

        if self.meta.get("demo_watermark"):
            badge_text = "虚构示例 · 教学模板"
            bw = self.font.text_length(badge_text, fontsize=7.8) + 14
            bx = PAGE_W - MARGIN_R - bw
            brect = pymupdf.Rect(bx, y_top + 2, bx + bw, y_top + 19)
            draw_round_rect(self.page, brect, radius=4.0, fill=C_WARN_BG, color=(0.89, 0.76, 0.45), width=0.5)
            draw_text(self.page, bx + 7, y_top + 13.5, badge_text, self.font, 7.8, color=C_WARN_INK, bold=True)

        subtitle = sanitize_punctuation(self.meta.get("subtitle", ""))
        next_y = y_top + 31.0
        if subtitle:
            draw_text(self.page, MARGIN_L, next_y, subtitle, self.font, 8.8, color=C_MUTED)
            next_y += 14.0

        # Meta info bar
        meta_items = []
        if self.meta.get("updated_at"):
            meta_items.append(f"更新日期：{self.meta['updated_at']}")
        if self.meta.get("patient_label"):
            meta_items.append(f"患者：{self.meta['patient_label']}")
        if self.meta.get("allergies"):
            meta_items.append(f"过敏史：{self.meta['allergies']}")

        meta_text = "   |   ".join(meta_items)
        meta_lines = wrap_text(meta_text, self.font, 8.2, CONTENT_W - 20)
        bar_h = len(meta_lines) * 12.5 + 10.0
        bar_rect = pymupdf.Rect(MARGIN_L, next_y - 3, PAGE_W - MARGIN_R, next_y - 3 + bar_h)
        draw_round_rect(self.page, bar_rect, radius=3.5, fill=C_PRIMARY_SOFT, color=C_LINE, width=0.5)
        ly = next_y + 9.5
        for line in meta_lines:
            draw_text(self.page, MARGIN_L + 10, ly, line, self.font, 8.2, color=C_INK)
            ly += 12.5

        self.y = bar_rect.y1 + 14.0

        if self.meta.get("purpose"):
            purpose_lines = wrap_text("就诊目的：" + self.meta["purpose"], self.font, 8.6, CONTENT_W - 4)
            for line in purpose_lines:
                draw_text(self.page, MARGIN_L + 2, self.y + 8, line, self.font, 8.6, color=C_MUTED)
                self.y += 12.5
            self.y += 6.0

    def _draw_continuation_header(self):
        self.page.draw_rect(pymupdf.Rect(0, 0, PAGE_W, 4.0), color=None, fill=C_PRIMARY)
        title = sanitize_punctuation(self.meta.get("title", "就诊病史摘要"))
        updated = sanitize_punctuation(self.meta.get("updated_at", ""))
        draw_text(self.page, MARGIN_L, 28, title, self.font, 9.2, color=C_PRIMARY, bold=True)
        if updated:
            right_label = f"续页 · 更新于 {updated}"
            rw = self.font.text_length(right_label, fontsize=8.0)
            draw_text(self.page, PAGE_W - MARGIN_R - rw, 28, right_label, self.font, 8.0, color=C_MUTED)
        self.page.draw_line((MARGIN_L, 35), (PAGE_W - MARGIN_R, 35), color=C_LINE, width=0.6)
        self.y = 50.0

    def section_title(self, number, title, min_body_height=46.0):
        # Prevent orphaned section headings at the bottom of a page.
        self.ensure_space(28.0 + min_body_height)
        tag = f"{number:02d}"
        self.page.draw_rect(pymupdf.Rect(MARGIN_L, self.y + 1, MARGIN_L + 18, self.y + 16), color=None, fill=C_PRIMARY)
        tw = self.font.text_length(tag, fontsize=7.8)
        draw_text(self.page, MARGIN_L + (18 - tw) / 2, self.y + 11.8, tag, self.font, 7.8, color=C_WHITE, bold=True)
        draw_text(self.page, MARGIN_L + 24, self.y + 12.5, title, self.font, 11.0, color=C_PRIMARY, bold=True)
        self.page.draw_line((MARGIN_L, self.y + 19.5), (PAGE_W - MARGIN_R, self.y + 19.5), color=C_LINE, width=0.6)
        self.y += 26.0

    def draw_callout(self, label, text):
        lines = wrap_text(text, self.font, 9.4, CONTENT_W - 24)
        box_h = 15.0 + len(lines) * 14.0 + 10.0
        self.ensure_space(box_h + 6)
        rect = pymupdf.Rect(MARGIN_L, self.y, PAGE_W - MARGIN_R, self.y + box_h)
        self.page.draw_rect(rect, color=C_LINE, fill=C_PRIMARY_SOFT, width=0.5)
        self.page.draw_rect(pymupdf.Rect(MARGIN_L, self.y, MARGIN_L + 3.5, self.y + box_h), color=None, fill=C_PRIMARY)
        draw_text(self.page, MARGIN_L + 12, self.y + 13.5, label, self.font, 8.2, color=C_PRIMARY, bold=True)
        ly = self.y + 28.0
        for line in lines:
            draw_text(self.page, MARGIN_L + 12, ly, line, self.font, 9.4, color=C_INK)
            ly += 14.0
        self.y = rect.y1 + 12.0

    def draw_kv_table(self, items, key_width=92.0, fontsize=8.8):
        if not items:
            return
        line_h = 12.6
        pad_x, pad_y = 7.0, 5.5
        val_w = CONTENT_W - key_width - pad_x * 2
        key_w_inner = key_width - pad_x * 2
        for idx, item in enumerate(items):
            k_lines = wrap_text(item.get("label", ""), self.font, fontsize, key_w_inner)
            v_lines = wrap_text(item.get("value", ""), self.font, fontsize, val_w)
            row_h = max(len(k_lines), len(v_lines)) * line_h + pad_y * 2
            self.ensure_space(row_h)
            bg = C_STRIPE_BG if idx % 2 == 1 else C_WHITE
            self.page.draw_rect(pymupdf.Rect(MARGIN_L, self.y, PAGE_W - MARGIN_R, self.y + row_h),
                                color=C_LINE, fill=bg, width=0.45)
            self.page.draw_line((MARGIN_L + key_width, self.y), (MARGIN_L + key_width, self.y + row_h),
                                color=C_LINE, width=0.45)
            ky = self.y + pad_y + 8.6
            for line in k_lines:
                draw_text(self.page, MARGIN_L + pad_x, ky, line, self.font, fontsize, color=C_PRIMARY, bold=True)
                ky += line_h
            vy = self.y + pad_y + 8.6
            for line in v_lines:
                draw_text(self.page, MARGIN_L + key_width + pad_x, vy, line, self.font, fontsize, color=C_INK)
                vy += line_h
            self.y += row_h
        self.y += 12.0

    def draw_table(self, headers, col_widths, rows, fontsize=8.5):
        if not rows:
            return
        line_h = 12.2
        pad_x, pad_y = 6.0, 5.5
        header_h = 22.0

        def render_header():
            self.page.draw_rect(pymupdf.Rect(MARGIN_L, self.y, PAGE_W - MARGIN_R, self.y + header_h),
                                color=C_LINE, fill=C_HEADER_BG, width=0.5)
            x = MARGIN_L
            for idx, (label, cw) in enumerate(zip(headers, col_widths)):
                if idx > 0:
                    self.page.draw_line((x, self.y), (x, self.y + header_h), color=C_LINE, width=0.45)
                draw_text(self.page, x + pad_x, self.y + 14.3, label, self.font, 8.2, color=C_PRIMARY, bold=True)
                x += cw
            self.y += header_h

        self.ensure_space(header_h + 26.0)
        render_header()

        for r_idx, row in enumerate(rows):
            wrapped_cols = [
                wrap_text(cell, self.font, fontsize, cw - pad_x * 2)
                for cell, cw in zip(row, col_widths)
            ]
            row_h = max(len(c) for c in wrapped_cols) * line_h + pad_y * 2
            if self.ensure_space(row_h):
                render_header()
            bg = C_STRIPE_BG if r_idx % 2 == 1 else C_WHITE
            self.page.draw_rect(pymupdf.Rect(MARGIN_L, self.y, PAGE_W - MARGIN_R, self.y + row_h),
                                color=C_LINE, fill=bg, width=0.45)
            x = MARGIN_L
            for c_idx, (lines, cw) in enumerate(zip(wrapped_cols, col_widths)):
                if c_idx > 0:
                    self.page.draw_line((x, self.y), (x, self.y + row_h), color=C_LINE, width=0.45)
                ly = self.y + pad_y + 8.4
                for line in lines:
                    draw_text(self.page, x + pad_x, ly, line, self.font, fontsize, color=C_INK)
                    ly += line_h
                x += cw
            self.y += row_h
        self.y += 12.0

    def draw_bullets(self, items, fontsize=8.8):
        if not items:
            return
        line_h = 13.0
        for item in items:
            lines = wrap_text(item, self.font, fontsize, CONTENT_W - 18)
            block_h = len(lines) * line_h + 4.0
            self.ensure_space(block_h)
            draw_text(self.page, MARGIN_L + 4, self.y + 9.2, "·", self.font, 11.0, color=C_PRIMARY, bold=True)
            ly = self.y + 9.2
            for line in lines:
                draw_text(self.page, MARGIN_L + 14, ly, line, self.font, fontsize, color=C_INK)
                ly += line_h
            self.y += block_h
        self.y += 6.0

    def finalize_footers(self):
        total = len(self.doc)
        note = sanitize_punctuation(self.meta.get("footer_note", "本摘要由患者整理，仅供就诊沟通参考；具体诊断与用药以接诊医生意见为准。"))
        for idx, page in enumerate(self.doc, start=1):
            fy = PAGE_H - 28.0
            page.draw_line((MARGIN_L, fy - 10), (PAGE_W - MARGIN_R, fy - 10), color=C_LINE, width=0.45)
            max_note_w = CONTENT_W - 68
            note_lines = wrap_text(note, self.font, 7.2, max_note_w)
            draw_text(page, MARGIN_L, fy, note_lines[0], self.font, 7.2, color=C_MUTED)
            p_label = f"第 {idx} / {total} 页"
            pw = self.font.text_length(p_label, fontsize=7.5)
            draw_text(page, PAGE_W - MARGIN_R - pw, fy, p_label, self.font, 7.5, color=C_MUTED)

    def build(self):
        sec = 1
        self.draw_callout("一句话主诉", self.data.get("chief_complaint", ""))

        if self.data.get("summary_points"):
            self.section_title(sec, "核心速览（接诊 15 秒要点）")
            self.draw_kv_table(self.data["summary_points"], key_width=88.0, fontsize=8.8)
            sec += 1

        if self.data.get("symptoms_detail"):
            self.section_title(sec, "病程与症状特征")
            self.draw_kv_table(self.data["symptoms_detail"], key_width=88.0, fontsize=8.7)
            sec += 1

        visits = self.data.get("visits", [])
        if visits:
            self.section_title(sec, "既往就诊与用药记录", min_body_height=58.0)
            rows = [
                [
                    (v.get("date", "") + ("\n" + v["hospital"] if v.get("hospital") else "")).strip(),
                    v.get("prescription", ""),
                    v.get("feedback", ""),
                ]
                for v in visits
            ]
            self.draw_table(
                ["日期 / 就诊机构", "处方 / 处理方案（原文）", "患者反馈与疗效"],
                [122.0, 240.0, CONTENT_W - 362.0],
                rows,
                fontsize=8.3,
            )
            sec += 1

        exams = self.data.get("exams", [])
        if exams:
            est_h = min(190.0, 24.0 + len(exams) * 34.0)
            self.section_title(sec, "关键检查与检验结果", min_body_height=est_h)
            rows = [
                [
                    (e.get("date", "") + ("\n" + e["hospital"] if e.get("hospital") else "")).strip(),
                    e.get("item", ""),
                    (e.get("result", "") + ("\n" + e["note"] if e.get("note") else "")).strip(),
                ]
                for e in exams
            ]
            self.draw_table(
                ["日期 / 机构", "项目", "结果（含单位 / 说明）"],
                [112.0, 128.0, CONTENT_W - 240.0],
                rows,
                fontsize=8.3,
            )
            sec += 1

        if self.data.get("doctor_questions"):
            self.section_title(sec, "本次就诊想向医生确认的问题", min_body_height=42.0)
            self.draw_bullets(self.data["doctor_questions"], fontsize=8.8)

        self.finalize_footers()
        self.doc.set_metadata({
            "title": sanitize_punctuation(self.meta.get("title", "就诊病史摘要")),
            "subject": f"更新于 {self.meta.get('updated_at', '')}",
            "creator": "medical-summary-pdf (PyMuPDF)",
        })
        return self.doc


def outline_with_ghostscript(src_pdf, dst_pdf, gs_path):
    subprocess.run([
        gs_path, "-q", "-sDEVICE=pdfwrite", "-dNoOutputFonts",
        "-dCompatibilityLevel=1.7", "-dNOPAUSE", "-dBATCH", "-dSAFER",
        "-dAutoRotatePages=/None", f"-sOutputFile={dst_pdf}", str(src_pdf),
    ], check=True)
    with pymupdf.open(dst_pdf) as check_doc:
        fonts_left = sum(len(p.get_fonts(full=True)) for p in check_doc)
        if fonts_left > 0:
            raise RuntimeError(f"矢量转曲校验失败：仍有 {fonts_left} 处残留字体引用。")
        return len(check_doc)


def main():
    parser = argparse.ArgumentParser(description="根据结构化 JSON 生成可打印的中文病史摘要 PDF。")
    parser.add_argument("--input", type=Path, required=True, help="输入 JSON 文件路径")
    parser.add_argument("--output", type=Path, help="最终 PDF 输出路径（默认 output/medical_summary.pdf）")
    parser.add_argument("--ghostscript", help="Ghostscript 可执行文件路径（可选）")
    parser.add_argument("--require-outline", action="store_true", help="强制要求 Ghostscript 矢量转曲")
    parser.add_argument("--no-outline", action="store_true", help="跳过 Ghostscript 矢量转曲，保留可复制文字")
    parser.add_argument("--preview-dir", type=Path, help="可选：把每页渲染为 PNG 便于视觉核对")
    args = parser.parse_args()

    data = json.loads(args.input.read_text(encoding="utf-8"))
    for field in ("meta", "chief_complaint", "summary_points", "visits"):
        if field not in data:
            raise ValueError(f"输入 JSON 缺少必需字段：{field}")

    out_dir = (args.output.parent if args.output else Path(__file__).resolve().parent.parent / "output")
    out_dir.mkdir(parents=True, exist_ok=True)
    final_path = args.output.resolve() if args.output else (out_dir / "medical_summary.pdf").resolve()
    embedded_path = out_dir / (final_path.stem + "_embedded.pdf")
    audit_path = out_dir / (final_path.stem + "_audit.json")

    builder = SummaryBuilder(data)
    doc = builder.build()
    doc.save(embedded_path, garbage=4, deflate=True)
    page_count = len(doc)
    doc.close()

    outline_applied = False
    if args.no_outline:
        shutil.copy2(embedded_path, final_path)
    else:
        gs_path = find_ghostscript(args.ghostscript)
        if gs_path:
            page_count = outline_with_ghostscript(embedded_path, final_path, gs_path)
            outline_applied = True
        elif args.require_outline:
            raise FileNotFoundError("未找到 Ghostscript。请安装 Ghostscript，或去掉 --require-outline 参数。")
        else:
            shutil.copy2(embedded_path, final_path)

    rendered_pages = []
    if args.preview_dir:
        args.preview_dir.mkdir(parents=True, exist_ok=True)
        with pymupdf.open(final_path) as pv_doc:
            for idx, page in enumerate(pv_doc, start=1):
                pix = page.get_pixmap(dpi=160, alpha=False)
                out_png = args.preview_dir / f"{final_path.stem}_page{idx}.png"
                pix.save(str(out_png))
                rendered_pages.append(str(out_png))

    audit = {
        "title": data.get("meta", {}).get("title"),
        "updated_at": data.get("meta", {}).get("updated_at"),
        "pages": page_count,
        "visit_count": len(data.get("visits", [])),
        "visit_dates": [v.get("date") for v in data.get("visits", [])],
        "exam_count": len(data.get("exams", [])),
        "question_count": len(data.get("doctor_questions", [])),
        "outline_applied": outline_applied,
        "embedded_pdf": str(embedded_path),
        "final_pdf": str(final_path),
        "rendered_pages": rendered_pages,
    }
    audit_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
