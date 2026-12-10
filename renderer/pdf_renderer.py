"""
PHASE 6: Visually Calibrated Fixed-Template PDF Rendering Engine (v2.1)
Matches the real measured ORT Stage 1+-8 visual anatomy:
  - Embedded Windows TrueType fonts (Comic Sans MS Bold/Regular for playful display & single-story 'a' infant sans,
    Georgia Regular/Bold for Stage 6-8 literary book serif & colophon, Trebuchet MS for guides & page numbers)
  - Cover: Full-bleed illustration + top-left brand tab + overlaid display title + full-width bottom Stage color strip
  - Reading Guide: Asymmetric 2-column layout (Left: Before Reading + About the Words; Right: full-height During Reading + callout pill)
  - Story Pages:
      * Stage 1+-5: Full-bleed edge-to-edge top illustration + Infant Sans left-aligned
      * Stage 6-8: Inset margined illustration + Classic Book Serif with 22pt first-line indent
      * Alternating outer-corner page numbers (Odd = bottom-right, Even = bottom-left)
  - After Reading: Top-left question box + bottom-left serif colophon + bottom-right dashed circular badge
  - Back Cover (End Matter): Left display title & blurb + Right Stage/Band/List sidebar + full-width dark navy footer
  - Strict slot overflow enforcement (ZERO auto-shrinking, ZERO unplanned pages)
"""

import argparse
import json
from pathlib import Path

import fitz  # PyMuPDF for PNG preview export
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

PROJECT_DIR = Path(r"C:\Users\고보민\.gemini\antigravity\scratch\ort-series-blueprint")
TEMPLATES_PATH = PROJECT_DIR / "data/page_templates.json"
TOKENS_PATH = PROJECT_DIR / "data/design/design_tokens.json"
LOGO_COLOR_PATH = PROJECT_DIR / "assets/icons/dugongbooks_emblem.png"
LOGO_MONO_PATH = PROJECT_DIR / "assets/icons/dugongbooks_emblem_mono.png"
WIN_FONTS_DIR = Path(r"C:\Windows\Fonts")
LOCAL_FONTS_DIR = PROJECT_DIR / "assets/fonts"

FONT_MAP = {
    "Ribeye": LOCAL_FONTS_DIR / "Ribeye-Regular.ttf",
    "DidactGothic": LOCAL_FONTS_DIR / "DidactGothic-Regular.ttf",
    "EBGaramond": LOCAL_FONTS_DIR / "EBGaramond-Regular.ttf",
    "Slackey": LOCAL_FONTS_DIR / "Slackey-Regular.ttf",
    "FreckleFace": LOCAL_FONTS_DIR / "FreckleFace-Regular.ttf",
    "LondrinaSolid": LOCAL_FONTS_DIR / "LondrinaSolid-Black.ttf",
    "ComicSansMS-Bold": WIN_FONTS_DIR / "comicbd.ttf",
    "ComicSansMS": WIN_FONTS_DIR / "comic.ttf",
    "Georgia": WIN_FONTS_DIR / "georgia.ttf",
    "Georgia-Bold": WIN_FONTS_DIR / "georgiab.ttf",
    "TrebuchetMS": WIN_FONTS_DIR / "trebuc.ttf",
    "TrebuchetMS-Bold": WIN_FONTS_DIR / "trebucbd.ttf",
}
_FONTS_REGISTERED = False


class SlotOverflowError(Exception):
    pass


def register_fonts():
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return
    for font_name, ttf_path in FONT_MAP.items():
        if ttf_path.exists():
            pdfmetrics.registerFont(TTFont(font_name, str(ttf_path)))
    _FONTS_REGISTERED = True


def resolve_font(name: str) -> str:
    if name in pdfmetrics.getRegisteredFontNames():
        return name
    return "Times-Roman" if "Georgia" in name else "Helvetica"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def hex_c(hex_str: str):
    return colors.HexColor(hex_str)


def wrap_text_strict(text: str, font_name: str, font_size: float, max_width_pt: float, first_line_indent: float = 0.0):
    """Wrap text into lines by width, supporting literary first-line paragraph indents."""
    lines = []
    for p_idx, para in enumerate(text.split("\n")):
        para = para.strip()
        if not para:
            lines.append(("", 0.0))
            continue
        words = para.split(" ")
        current = ""
        is_first_line = True
        for w in words:
            indent = first_line_indent if is_first_line else 0.0
            avail = max(max_width_pt - indent, 20.0)
            candidate = f"{current} {w}".strip() if current else w
            if stringWidth(candidate, font_name, font_size) <= avail:
                current = candidate
            else:
                if current:
                    lines.append((current, indent))
                    is_first_line = False
                current = w
        if current:
            lines.append((current, first_line_indent if is_first_line else 0.0))
    return lines


def norm_to_rl_rect(bbox_norm, page_w, page_h):
    x0, y0, x1, y1 = bbox_norm
    x = x0 * page_w
    w = (x1 - x0) * page_w
    h = (y1 - y0) * page_h
    y = page_h - (y1 * page_h)
    return x, y, w, h


def draw_illustration_area(c, rect, prompt_text, asset_path, bleed_mode, scene_tag):
    x, y, w, h = rect
    c.saveState()
    if asset_path and Path(asset_path).exists():
        # Clip cleanly to slot rect and cover-fill for full-bleed / fit for inset
        p_clip = c.beginPath()
        p_clip.rect(x, y, w, h)
        c.clipPath(p_clip, stroke=0, fill=0)
        if bleed_mode in ("full_bleed", "full_bleed_top"):
            from PIL import Image as PILImage
            with PILImage.open(asset_path) as im:
                iw, ih = im.size
            scale = max(w / iw, h / ih)
            dw, dh = iw * scale, ih * scale
            dx = x + (w - dw) / 2.0
            dy = y + (h - dh) / 2.0
            c.drawImage(str(asset_path), dx, dy, width=dw, height=dh)
        else:
            c.drawImage(str(asset_path), x, y, width=w, height=h, preserveAspectRatio=True, anchor="c")
    else:
        # Clean, soft storybook-toned full-bleed or inset illustration placeholder (NO loud colored frame!)
        c.setFillColor(hex_c("#DCEEFB") if bleed_mode == "full_bleed" else hex_c("#EDF5F0"))
        c.rect(x, y, w, h, stroke=0, fill=1)

        # Subtle horizon band to evoke a real storybook scene layout
        c.setFillColor(hex_c("#D2E6CE") if bleed_mode != "inset_margined" else hex_c("#E2ECE9"))
        c.rect(x, y, w, h * 0.28, stroke=0, fill=1)

        # Subtle hairline edge only for inset_margined (Stage 6-8) or bottom horizon cut
        c.setStrokeColor(hex_c("#C8D4CE"))
        c.setLineWidth(0.6)
        if bleed_mode == "inset_margined":
            c.rect(x, y, w, h, stroke=1, fill=0)
        else:
            c.line(x, y, x + w, y)

        # Unobtrusive art-direction caption centered vertically in lower-middle area
        fn = resolve_font("TrebuchetMS")
        c.setFillColor(hex_c("#64748B"))
        c.setFont(fn, 8.5)
        c.drawCentredString(x + w / 2.0, y + h * 0.42, f"[ {scene_tag} · {bleed_mode.upper()} ]")
        if prompt_text:
            lines = wrap_text_strict(prompt_text, fn, 8.5, w * 0.72)
            ty = y + h * 0.36
            for ln, _ in lines[:4]:
                c.drawCentredString(x + w / 2.0, ty, ln)
                ty -= 12
    c.restoreState()


def render_wrapped_lines(c, lines, font_name, font_size, line_height, x, y, w, h, pad, align, text_color, v_center=False):
    c.setFont(font_name, font_size)
    c.setFillColor(text_color)
    if v_center:
        block_h = len(lines) * line_height
        cur_y = y + (h + block_h) / 2.0 - font_size * 0.85
    else:
        cur_y = y + h - pad - font_size
    for ln, indent in lines:
        if align == "center":
            c.drawCentredString(x + w / 2.0, cur_y, ln)
        elif align == "right":
            c.drawRightString(x + w - pad, cur_y, ln)
        else:
            c.drawString(x + pad + indent, cur_y, ln)
        cur_y -= line_height


def check_and_wrap(slot_spec, value, style, inner_w, slot_h, page_idx, first_line_indent=0.0):
    if value is None:
        return [], []
    text = "\n".join(str(v) for v in value) if isinstance(value, list) else str(value)
    errors = []
    fn = resolve_font(style["substitute_font"])
    fs = float(style["size_pt"])
    lh = float(style["line_height_pt"])

    wc = len(text.split())
    if "max_words" in slot_spec and wc > slot_spec["max_words"]:
        errors.append(f"Page {page_idx} slot {slot_spec['slot_id']}: word count {wc} > max_words {slot_spec['max_words']}")
    if "max_chars" in slot_spec and len(text) > slot_spec["max_chars"]:
        errors.append(f"Page {page_idx} slot {slot_spec['slot_id']}: char count {len(text)} > max_chars {slot_spec['max_chars']}")

    lines = wrap_text_strict(text, fn, fs, inner_w, first_line_indent=first_line_indent)
    if "max_lines" in slot_spec and len(lines) > slot_spec["max_lines"]:
        errors.append(f"Page {page_idx} slot {slot_spec['slot_id']}: wrapped lines {len(lines)} > max_lines {slot_spec['max_lines']}")
    if len(lines) * lh > slot_h + 6:
        errors.append(f"Page {page_idx} slot {slot_spec['slot_id']}: text height {len(lines)*lh:.1f}pt > slot height {slot_h:.1f}pt")
    return lines, errors


def draw_soft_guide_box(c, rect, border_hex="#D8D4CC"):
    x, y, w, h = rect
    c.saveState()
    c.setFillColor(colors.white)
    c.setStrokeColor(hex_c(border_hex))
    c.setLineWidth(2.0)
    c.roundRect(x, y, w, h, 10, stroke=1, fill=1)
    c.restoreState()


def render_book(book_json_path: Path, out_pdf_path: Path = None, export_previews: bool = True):
    register_fonts()
    book = load_json(book_json_path)
    templates = load_json(TEMPLATES_PATH)["templates"]
    tokens = load_json(TOKENS_PATH)
    styles = tokens["typography"]
    palette = tokens["color_palette"]
    accent_hex = palette["stage_accent_colors"].get(book["target_stage_id"], "#8C6BB1")
    accent_color = hex_c(accent_hex)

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
        role = p["page_role"]
        tpl_id = p["layout_template_id"]
        if tpl_id not in templates:
            all_errors.append(f"Page {pdf_idx}: unknown template '{tpl_id}'")
            continue
        tpl = templates[tpl_id]
        slots_data = p.get("slots", {})

        # White base paper
        c.setFillColor(colors.white)
        c.rect(0, 0, page_w, page_h, stroke=0, fill=1)

        if role == "cover":
            # 1. Full-bleed cover illustration
            illus_spec = tpl["slots"]["cover_illustration"]
            draw_illustration_area(
                c,
                norm_to_rl_rect(illus_spec["bbox_normalized"], page_w, page_h),
                p.get("illustration_prompt"),
                p.get("illustration_asset_path"),
                "full_bleed",
                "COVER ILLUSTRATION",
            )
            # 2. Top-left vertical brand tab (white upper + Stage-colored bottom band)
            tab_spec = tpl["slots"]["series_brand"]
            tx, ty, tw, th = norm_to_rl_rect(tab_spec["bbox_normalized"], page_w, page_h)
            c.saveState()
            c.setFillColor(colors.white)
            c.roundRect(tx - 8, ty, tw + 8, th + 8, 12, stroke=0, fill=1)
            c.setFillColor(accent_color)
            c.roundRect(tx - 8, ty, tw + 8, th * 0.28, 10, stroke=0, fill=1)
            # Dugongbooks Readers oval emblem (transparent PNG)
            if LOGO_COLOR_PATH.exists():
                ew, eh = tw * 0.52, th * 0.42
                c.drawImage(str(LOGO_COLOR_PATH), tx + (tw - ew) / 2.0, ty + th * 0.54, width=ew, height=eh, preserveAspectRatio=True, anchor="c", mask="auto")
            else:
                c.setFillColor(hex_c("#004C97"))
                c.circle(tx + tw * 0.5, ty + th * 0.78, tw * 0.22, stroke=0, fill=1)
            # Brand text
            fn_b = resolve_font("TrebuchetMS-Bold")
            c.setFillColor(hex_c("#004C97"))
            c.setFont(fn_b, 8.0)
            brand_words = str(slots_data.get("series_brand", "Dugongbooks Readers")).split()
            by = ty + th * 0.43
            for bw in brand_words[:2]:
                c.drawCentredString(tx + tw * 0.5, by, bw)
                by -= 9.5
            # Stage label in bottom band (IKEA Yellow text on IKEA Blue band)
            c.setFillColor(hex_c(palette.get("ikea_yellow", "#FFDB00")))
            c.setFont(fn_b, 8.8)
            c.drawCentredString(tx + tw * 0.5, ty + th * 0.10, str(slots_data.get("stage_badge", "")))
            c.restoreState()

            # 3. Playful chunky display title overlaid on top sky
            title_spec = tpl["slots"]["book_title"]
            t_style = styles[title_spec["style_id"]]
            rx, ry, rw, rh = norm_to_rl_rect(title_spec["bbox_normalized"], page_w, page_h)
            lines, errs = check_and_wrap(title_spec, slots_data.get("book_title"), t_style, rw - 8, rh, pdf_idx)
            all_errors.extend(errs)
            if not errs:
                render_wrapped_lines(
                    c, lines, resolve_font(t_style["substitute_font"]), t_style["size_pt"],
                    t_style["line_height_pt"], rx, ry, rw, rh, 4, "center", hex_c(t_style["color"]), v_center=True
                )

            # 4. Full-width bottom IKEA Blue credit strip with IKEA Yellow top hairline
            cred_spec = tpl["slots"]["author_credit"]
            c_style = styles[cred_spec["style_id"]]
            cx, cy, cw, ch = norm_to_rl_rect(cred_spec["bbox_normalized"], page_w, page_h)
            c.saveState()
            c.setFillColor(accent_color)
            c.rect(cx, cy, cw, ch, stroke=0, fill=1)
            c.setFillColor(hex_c(palette.get("ikea_yellow", "#FFDB00")))
            c.rect(cx, cy + ch - 3, cw, 3, stroke=0, fill=1)
            lines, errs = check_and_wrap(cred_spec, slots_data.get("author_credit"), c_style, cw - 20, ch, pdf_idx)
            all_errors.extend(errs)
            if not errs:
                render_wrapped_lines(
                    c, lines, resolve_font(c_style["substitute_font"]), c_style["size_pt"],
                    c_style["line_height_pt"], cx, cy, cw, ch - 2, 4, "center", colors.white, v_center=True
                )
            c.restoreState()

        elif role == "reading_guide":
            # Top-left author/illustrator credit + monochrome Dugongbooks emblem
            hdr_spec = tpl["slots"]["guide_title"]
            hx, hy, hw, hh = norm_to_rl_rect(hdr_spec["bbox_normalized"], page_w, page_h)
            c.saveState()
            if LOGO_MONO_PATH.exists():
                c.drawImage(str(LOGO_MONO_PATH), hx + 2, hy + hh * 0.12, width=38, height=50, preserveAspectRatio=True, anchor="c", mask="auto")
            else:
                c.setFillColor(hex_c("#D1D5DB"))
                c.circle(hx + 22, hy + hh * 0.55, 20, stroke=0, fill=1)
            c.setFillColor(hex_c("#4B5563"))
            c.setFont(resolve_font("Georgia"), 9.5)
            hdr_lines = str(slots_data.get("guide_title", "")).split("\n")
            hy_cur = hy + hh * 0.72
            for hl in hdr_lines[:3]:
                c.drawString(hx + 50, hy_cur, hl)
                hy_cur -= 13
            c.restoreState()

            # 2-column boxes: before_reading, about_the_words, during_reading
            for skey in ("before_reading", "about_the_words", "during_reading"):
                spec = tpl["slots"][skey]
                st = styles[spec["style_id"]]
                rx, ry, rw, rh = norm_to_rl_rect(spec["bbox_normalized"], page_w, page_h)
                draw_soft_guide_box(c, (rx, ry, rw, rh), palette["guide_border"])
                val = slots_data.get(skey, "")
                # Reserve bottom pill space in during_reading
                eff_h = rh - 44 if skey == "during_reading" else rh - 16
                lines, errs = check_and_wrap(spec, val, st, rw - 20, eff_h, pdf_idx)
                all_errors.extend(errs)
                if not errs:
                    render_wrapped_lines(
                        c, lines, resolve_font(st["substitute_font"]), st["size_pt"],
                        st["line_height_pt"], rx, ry, rw, rh, 12, "left", hex_c(st["color"])
                    )
                if skey == "during_reading":
                    # IKEA Yellow callout pill with Deep Blue text at bottom of right column
                    c.saveState()
                    c.setFillColor(hex_c(palette.get("guide_callout_pill_bg", "#FFDB00")))
                    c.roundRect(rx + 10, ry + 10, rw - 20, 30, 8, stroke=0, fill=1)
                    c.setFillColor(hex_c(palette.get("guide_callout_pill_ink", "#003E75")))
                    c.setFont(resolve_font("TrebuchetMS-Bold"), 8)
                    c.drawCentredString(rx + rw / 2.0, ry + 26, "See the inside back cover")
                    c.drawCentredString(rx + rw / 2.0, ry + 16, "for more ideas.")
                    c.restoreState()

        elif role == "story_page":
            # 1. Illustration (full-bleed for Stage 1+-5, inset-margined for Stage 6-8)
            illus_spec = tpl["slots"]["story_illustration"]
            draw_illustration_area(
                c,
                norm_to_rl_rect(illus_spec["bbox_normalized"], page_w, page_h),
                p.get("illustration_prompt"),
                p.get("illustration_asset_path"),
                illus_spec.get("bleed_mode", "full_bleed_top"),
                f"STORY PAGE {p['printed_page_number']}",
            )
            # 2. Story caption (Infant Sans for Early/Mid, Book Serif + 22pt first-line indent for Upper)
            cap_spec = tpl["slots"]["story_caption"]
            st = styles[cap_spec["style_id"]]
            rx, ry, rw, rh = norm_to_rl_rect(cap_spec["bbox_normalized"], page_w, page_h)
            indent = float(cap_spec.get("first_line_indent_pt", st.get("first_line_indent_pt", 0.0)))
            lines, errs = check_and_wrap(cap_spec, slots_data.get("story_caption"), st, rw, rh, pdf_idx, first_line_indent=indent)
            all_errors.extend(errs)
            if not errs:
                render_wrapped_lines(
                    c, lines, resolve_font(st["substitute_font"]), st["size_pt"],
                    st["line_height_pt"], rx, ry, rw, rh, 2, "left", hex_c(st["color"])
                )
            # 3. Alternating outer-corner printed page number (Odd = bottom-right, Even = bottom-left)
            pnum = p["printed_page_number"]
            if pnum is not None:
                pn_spec = tpl["slots"]["story_page_number"]
                pn_st = styles[pn_spec["style_id"]]
                is_even = (int(pnum) % 2 == 0)
                bbox_pn = pn_spec["bbox_normalized_even"] if is_even else pn_spec["bbox_normalized"]
                px, py, pw, ph = norm_to_rl_rect(bbox_pn, page_w, page_h)
                c.saveState()
                c.setFont(resolve_font(pn_st["substitute_font"]), pn_st["size_pt"])
                c.setFillColor(hex_c(pn_st["color"]))
                if is_even:
                    c.drawString(px, py + ph * 0.25, str(pnum))
                else:
                    c.drawRightString(px + pw, py + ph * 0.25, str(pnum))
                c.restoreState()

        elif role == "after_reading":
            # 1. Top-left soft-bordered AFTER READING box
            q_spec = tpl["slots"]["comprehension_questions"]
            q_st = styles[q_spec["style_id"]]
            qx, qy, qw, qh = norm_to_rl_rect(q_spec["bbox_normalized"], page_w, page_h)
            draw_soft_guide_box(c, (qx, qy, qw, qh), palette["guide_border"])
            lines, errs = check_and_wrap(q_spec, slots_data.get("comprehension_questions"), q_st, qw - 22, qh - 14, pdf_idx)
            all_errors.extend(errs)
            if not errs:
                render_wrapped_lines(
                    c, lines, resolve_font(q_st["substitute_font"]), q_st["size_pt"],
                    q_st["line_height_pt"], qx, qy, qw, qh, 12, "left", hex_c(q_st["color"])
                )
            # 2. Bottom-left small serif colophon/copyright
            cp_spec = tpl["slots"]["copyright_notice"]
            cp_st = styles[cp_spec["style_id"]]
            cx, cy, cw, ch = norm_to_rl_rect(cp_spec["bbox_normalized"], page_w, page_h)
            lines, errs = check_and_wrap(cp_spec, slots_data.get("copyright_notice"), cp_st, cw, ch, pdf_idx)
            all_errors.extend(errs)
            if not errs:
                render_wrapped_lines(
                    c, lines, resolve_font(cp_st["substitute_font"]), cp_st["size_pt"],
                    cp_st["line_height_pt"], cx, cy, cw, ch, 2, "left", hex_c(cp_st["color"])
                )
            # 3. Bottom-right IKEA Yellow-soft dashed-border badge with IKEA Blue dashed stroke
            fb_spec = tpl["slots"]["followup_activity"]
            fb_st = styles[fb_spec["style_id"]]
            fx, fy, fw, fh = norm_to_rl_rect(fb_spec["bbox_normalized"], page_w, page_h)
            c.saveState()
            c.setFillColor(hex_c(palette.get("after_reading_badge_bg", "#FFFBE0")))
            c.setStrokeColor(hex_c(palette.get("after_reading_badge_border", "#0058A3")))
            c.setLineWidth(2.0)
            c.setDash(6, 4)
            c.roundRect(fx, fy, fw, fh, 24, stroke=1, fill=1)
            c.restoreState()
            lines, errs = check_and_wrap(fb_spec, slots_data.get("followup_activity"), fb_st, fw - 26, fh - 16, pdf_idx)
            all_errors.extend(errs)
            if not errs:
                render_wrapped_lines(
                    c, lines, resolve_font(fb_st["substitute_font"]), fb_st["size_pt"],
                    fb_st["line_height_pt"], fx, fy, fw, fh, 14, "left", hex_c(fb_st["color"])
                )

        elif role == "end_matter":
            # 1. Top-left series header with Dugongbooks Readers oval emblem
            s_spec = tpl["slots"]["series_brand"]
            sx, sy, sw, sh = norm_to_rl_rect(s_spec["bbox_normalized"], page_w, page_h)
            c.saveState()
            if LOGO_COLOR_PATH.exists():
                c.drawImage(str(LOGO_COLOR_PATH), sx + 2, sy + 2, width=36, height=48, preserveAspectRatio=True, anchor="c", mask="auto")
            else:
                c.setFillColor(hex_c("#004C97"))
                c.circle(sx + 18, sy + sh * 0.5, 16, stroke=0, fill=1)
            c.setFillColor(hex_c("#004C97"))
            c.setFont(resolve_font("Georgia-Bold"), 13.5)
            c.drawString(sx + 44, sy + sh * 0.42, str(slots_data.get("series_brand", "Dugongbooks Readers")))
            c.restoreState()

            # 2. Right sidebar: Stage color block (top-right rounded bottom-left)
            st_spec = tpl["slots"]["stage_badge"]
            stx, sty, stw, sth = norm_to_rl_rect(st_spec["bbox_normalized"], page_w, page_h)
            c.saveState()
            c.setFillColor(accent_color)
            c.roundRect(stx, sty, stw + 12, sth + 12, 16, stroke=0, fill=1)
            c.setFillColor(colors.white)
            c.setFont(resolve_font("TrebuchetMS-Bold"), 11)
            c.drawString(stx + 14, sty + 34, str(slots_data.get("series_brand", "Sunbeam Readers")))
            c.setFont(resolve_font("TrebuchetMS-Bold"), 13)
            c.drawString(stx + 14, sty + 16, str(slots_data.get("stage_badge", "")))
            c.restoreState()

            # 3. Right sidebar: IKEA Yellow Book Band pill with Deep Blue text
            bb_spec = tpl["slots"]["book_band"]
            bx, by, bw, bh = norm_to_rl_rect(bb_spec["bbox_normalized"], page_w, page_h)
            c.saveState()
            c.setFillColor(hex_c(palette.get("book_band_pill_bg", "#FFDB00")))
            c.roundRect(bx, by, bw + 12, bh, 14, stroke=0, fill=1)
            c.setFillColor(hex_c(palette.get("book_band_pill_ink", "#003E75")))
            c.setFont(resolve_font("TrebuchetMS-Bold"), 9.5)
            c.drawString(bx + 14, by + bh * 0.34, str(slots_data.get("book_band", "Guided Reading Band")))
            c.restoreState()

            # 4. Left display title (large red chunky display)
            bt_spec = tpl["slots"]["book_title"]
            bt_st = styles[bt_spec["style_id"]]
            tx, ty, tw, th = norm_to_rl_rect(bt_spec["bbox_normalized"], page_w, page_h)
            # Slightly tighter 28pt on back cover left column for Ribeye display font
            bt_st_back = dict(bt_st, size_pt=28, line_height_pt=33)
            lines, errs = check_and_wrap(bt_spec, slots_data.get("book_title"), bt_st_back, tw, th, pdf_idx)
            all_errors.extend(errs)
            if not errs:
                render_wrapped_lines(
                    c, lines, resolve_font(bt_st_back["substitute_font"]), bt_st_back["size_pt"],
                    bt_st_back["line_height_pt"], tx, ty, tw, th, 2, "left", hex_c(bt_st_back["color"])
                )

            # 5. Left story blurb (large clean gray sans)
            bl_spec = tpl["slots"]["book_summary"]
            bl_st = styles[bl_spec["style_id"]]
            lx, ly, lw, lh_box = norm_to_rl_rect(bl_spec["bbox_normalized"], page_w, page_h)
            lines, errs = check_and_wrap(bl_spec, slots_data.get("book_summary"), bl_st, lw, lh_box, pdf_idx)
            all_errors.extend(errs)
            if not errs:
                render_wrapped_lines(
                    c, lines, resolve_font(bl_st["substitute_font"]), bl_st["size_pt"],
                    bl_st["line_height_pt"], lx, ly, lw, lh_box, 2, "left", hex_c(bl_st["color"])
                )

            # 6. Right sidebar: Pack/Vocabulary list block (Stage-colored rounded top-left)
            vl_spec = tpl["slots"]["vocabulary_list"]
            vl_st = styles[vl_spec["style_id"]]
            vx, vy, vw, vh = norm_to_rl_rect(vl_spec["bbox_normalized"], page_w, page_h)
            c.saveState()
            c.setFillColor(accent_color)
            c.roundRect(vx, vy - 10, vw + 12, vh + 10, 16, stroke=0, fill=1)
            lines, errs = check_and_wrap(vl_spec, slots_data.get("vocabulary_list"), vl_st, vw - 22, vh - 16, pdf_idx)
            all_errors.extend(errs)
            if not errs:
                render_wrapped_lines(
                    c, lines, resolve_font(vl_st["substitute_font"]), vl_st["size_pt"],
                    vl_st["line_height_pt"], vx, vy, vw, vh, 12, "left", colors.white
                )
            c.restoreState()

            # 7. Full-width Deep IKEA Blue bottom footer bar with IKEA Yellow top accent stripe
            pf_spec = tpl["slots"]["publisher_mark"]
            pf_st = styles[pf_spec["style_id"]]
            px, py, pw, ph = norm_to_rl_rect(pf_spec["bbox_normalized"], page_w, page_h)
            c.saveState()
            c.setFillColor(hex_c(palette.get("back_cover_navy_footer", "#003E75")))
            c.rect(px, py, pw, ph, stroke=0, fill=1)
            c.setFillColor(hex_c(palette.get("ikea_yellow", "#FFDB00")))
            c.rect(px, py + ph - 3.5, pw, 3.5, stroke=0, fill=1)
            lines, errs = check_and_wrap(pf_spec, slots_data.get("publisher_mark"), pf_st, pw - 40, ph - 16, pdf_idx)
            all_errors.extend(errs)
            if not errs:
                render_wrapped_lines(
                    c, lines, resolve_font(pf_st["substitute_font"]), 9.5,
                    13.5, px + 20, py, pw - 40, ph - 2, 14, "left", colors.white, v_center=True
                )
            c.restoreState()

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
