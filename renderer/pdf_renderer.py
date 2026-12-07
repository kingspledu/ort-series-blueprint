"""
PHASE 6: Fixed-Template PDF Rendering Engine (ReportLab + PyMuPDF Preview)
Strictly enforces ORT Series Blueprint v2.0 Section 12:
  - Preserves exact Stage PDF point dimensions (width_pt x height_pt)
  - Places components strictly inside template slot bounding boxes
  - Enforces max_words, max_chars, max_lines, and box-height checks
  - NEVER auto-shrinks font sizes or adds extra pages on overflow
  - Exports final PDF and per-page PNG previews
"""

import argparse
import json
from pathlib import Path

import fitz  # PyMuPDF for PNG preview export
from reportlab.lib import colors
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

PROJECT_DIR = Path(r"C:\Users\고보민\.gemini\antigravity\scratch\ort-series-blueprint")
TEMPLATES_PATH = PROJECT_DIR / "data/page_templates.json"
TOKENS_PATH = PROJECT_DIR / "data/design/design_tokens.json"


class SlotOverflowError(Exception):
    pass


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def hex_to_color(hex_str: str):
    return colors.HexColor(hex_str)


def wrap_text_strict(text: str, font_name: str, font_size: float, max_width_pt: float):
    """Wrap text into lines by width, preserving explicit newlines."""
    lines = []
    for para in text.split("\n"):
        para = para.strip()
        if not para:
            lines.append("")
            continue
        words = para.split(" ")
        current = ""
        for w in words:
            candidate = f"{current} {w}".strip() if current else w
            if stringWidth(candidate, font_name, font_size) <= max_width_pt:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = w
        if current:
            lines.append(current)
    return lines


def norm_to_rl_rect(bbox_norm, page_w, page_h):
    """Convert top-left normalized [x0, y0, x1, y1] to ReportLab bottom-left (x, y, w, h)."""
    x0, y0, x1, y1 = bbox_norm
    x = x0 * page_w
    w = (x1 - x0) * page_w
    h = (y1 - y0) * page_h
    y = page_h - (y1 * page_h)
    return x, y, w, h


def draw_illustration_box(c, rect, prompt_text, asset_path, accent_color, page_label):
    x, y, w, h = rect
    c.saveState()
    if asset_path and Path(asset_path).exists():
        c.drawImage(str(asset_path), x, y, width=w, height=h, preserveAspectRatio=True, anchor="c")
        c.setStrokeColor(colors.HexColor("#CBD5E1"))
        c.setLineWidth(0.75)
        c.rect(x, y, w, h, stroke=1, fill=0)
    else:
        # Clean framed original illustration placeholder card (aspect-safe, zero clipping)
        c.setFillColor(colors.HexColor("#F8FAFC"))
        c.setStrokeColor(accent_color)
        c.setLineWidth(1.5)
        c.roundRect(x, y, w, h, 8, stroke=1, fill=1)

        # Subtle top accent bar
        c.setFillColor(accent_color)
        c.roundRect(x + 12, y + h - 26, 120, 16, 4, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 8.5)
        c.drawString(x + 18, y + h - 21, page_label)

        # Scene art-direction prompt text inside frame
        c.setFillColor(colors.HexColor("#334155"))
        c.setFont("Helvetica-Oblique", 9.5)
        desc = prompt_text or "Original illustration slot (ready for generated artwork)"
        lines = wrap_text_strict(desc, "Helvetica-Oblique", 9.5, w - 32)
        ty = y + h - 46
        for ln in lines[:10]:
            c.drawString(x + 16, ty, ln)
            ty -= 13
    c.restoreState()


def render_text_slot(c, slot_spec, value, styles, page_w, page_h, page_idx, accent_color=None, is_badge=False, box_bg=None):
    if value is None:
        return []
    if isinstance(value, list):
        text = "\n".join(str(v) for v in value)
    else:
        text = str(value)

    errors = []
    style = styles[slot_spec["style_id"]]
    font_name = style["substitute_font"]
    font_size = float(style["size_pt"])
    line_height = float(style["line_height_pt"])
    align = slot_spec.get("align", style.get("align", "left"))

    x, y, w, h = norm_to_rl_rect(slot_spec["bbox_normalized"], page_w, page_h)
    pad = 6 if (is_badge or box_bg) else 2
    inner_w = max(w - pad * 2, 10)

    # Check word / char limits
    word_count = len(text.split())
    if "max_words" in slot_spec and word_count > slot_spec["max_words"]:
        errors.append(f"Page {page_idx} slot {slot_spec['slot_id']}: word count {word_count} > max_words {slot_spec['max_words']}")
    if "max_chars" in slot_spec and len(text) > slot_spec["max_chars"]:
        errors.append(f"Page {page_idx} slot {slot_spec['slot_id']}: char count {len(text)} > max_chars {slot_spec['max_chars']}")

    lines = wrap_text_strict(text, font_name, font_size, inner_w)
    if "max_lines" in slot_spec and len(lines) > slot_spec["max_lines"]:
        errors.append(f"Page {page_idx} slot {slot_spec['slot_id']}: wrapped lines {len(lines)} > max_lines {slot_spec['max_lines']}")
    total_h = len(lines) * line_height
    if total_h > h + 4:
        errors.append(f"Page {page_idx} slot {slot_spec['slot_id']}: text height {total_h:.1f}pt > slot height {h:.1f}pt")

    if errors and not slot_spec.get("allow_overflow", False):
        return errors

    c.saveState()
    if is_badge and accent_color:
        c.setFillColor(accent_color)
        c.roundRect(x, y, w, h, 6, stroke=0, fill=1)
        c.setFillColor(colors.white)
    elif box_bg:
        c.setFillColor(hex_to_color(box_bg))
        c.setStrokeColor(colors.HexColor("#CBD5E1"))
        c.setLineWidth(0.75)
        c.roundRect(x, y, w, h, 6, stroke=1, fill=1)
        c.setFillColor(colors.HexColor("#1A1A1A"))
    else:
        c.setFillColor(colors.HexColor("#1A1A1A"))

    c.setFont(font_name, font_size)
    if is_badge:
        cur_y = y + (h - font_size) / 2.0 + 1
    else:
        cur_y = y + h - pad - font_size

    for ln in lines:
        if align == "center":
            c.drawCentredString(x + w / 2.0, cur_y, ln)
        elif align == "right":
            c.drawRightString(x + w - pad, cur_y, ln)
        else:
            c.drawString(x + pad, cur_y, ln)
        cur_y -= line_height
    c.restoreState()
    return errors


def render_book(book_json_path: Path, out_pdf_path: Path = None, export_previews: bool = True):
    book = load_json(book_json_path)
    templates = load_json(TEMPLATES_PATH)["templates"]
    tokens = load_json(TOKENS_PATH)
    styles = tokens["typography"]
    accent_hex = tokens["color_palette"]["stage_accent_colors"].get(book["target_stage_id"], "#3182CE")
    accent_color = hex_to_color(accent_hex)

    page_w = float(book["geometry"]["width_pt"])
    page_h = float(book["geometry"]["height_pt"])
    book_id = book["book_id"]

    if out_pdf_path is None:
        out_pdf_path = PROJECT_DIR / "exports/pdf" / f"{book_id}.pdf"
    out_pdf_path.parent.mkdir(parents=True, exist_ok=True)

    c = canvas.Canvas(str(out_pdf_path), pagesize=(page_w, page_h))
    c.setTitle(book["title"])
    c.setAuthor(book.get("author", "Independent Original Author"))

    all_errors = []

    for p in book["pages"]:
        pdf_idx = p["pdf_page_index"]
        tpl_id = p["layout_template_id"]
        if tpl_id not in templates:
            all_errors.append(f"Page {pdf_idx}: unknown template '{tpl_id}'")
            continue
        tpl = templates[tpl_id]
        slots_data = p.get("slots", {})

        # White page background
        c.setFillColor(colors.white)
        c.rect(0, 0, page_w, page_h, stroke=0, fill=1)

        # Render each slot defined in the fixed template
        for slot_key, slot_spec in tpl["slots"].items():
            comp_type = slot_spec["component_type"]
            if comp_type in ("cover_illustration", "story_illustration"):
                rect = norm_to_rl_rect(slot_spec["bbox_normalized"], page_w, page_h)
                label = "COVER SCENE" if comp_type == "cover_illustration" else f"SCENE · STORY P.{p['printed_page_number']}"
                draw_illustration_box(
                    c,
                    rect,
                    p.get("illustration_prompt"),
                    p.get("illustration_asset_path"),
                    accent_color,
                    label,
                )
            elif comp_type == "story_page_number":
                val = str(p["printed_page_number"]) if p["printed_page_number"] is not None else None
                errs = render_text_slot(c, slot_spec, val, styles, page_w, page_h, pdf_idx)
                all_errors.extend(errs)
            else:
                val = slots_data.get(slot_key)
                is_badge = comp_type == "stage_badge"
                box_bg = "#F4F7FB" if comp_type in ("before_reading", "during_reading", "about_the_words", "after_reading_prompt", "vocabulary_list") and slot_key not in ("after_reading_title",) else None
                errs = render_text_slot(
                    c, slot_spec, val, styles, page_w, page_h, pdf_idx,
                    accent_color=accent_color, is_badge=is_badge, box_bg=box_bg
                )
                all_errors.extend(errs)

        c.showPage()

    if all_errors:
        raise SlotOverflowError("Rendering blocked by strict slot constraints:\n" + "\n".join(all_errors))

    c.save()

    preview_paths = []
    if export_previews:
        prev_dir = PROJECT_DIR / "exports/preview" / book_id
        prev_dir.mkdir(parents=True, exist_ok=True)
        doc = fitz.open(str(out_pdf_path))
        for i, pg in enumerate(doc, 1):
            pix = pg.get_pixmap(dpi=120)
            p_out = prev_dir / f"page_{i:03d}.png"
            pix.save(str(p_out))
            preview_paths.append(str(p_out))
        doc.close()

    return {
        "book_id": book_id,
        "pdf_path": str(out_pdf_path),
        "page_count": len(book["pages"]),
        "geometry_pt": [page_w, page_h],
        "preview_count": len(preview_paths),
        "status": "passed",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("book_json", help="Path to new_book_content JSON file")
    parser.add_argument("--out", default=None, help="Output PDF path")
    args = parser.parse_args()
    res = render_book(Path(args.book_json), Path(args.out) if args.out else None)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
