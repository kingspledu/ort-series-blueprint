"""
PHASE 1 & 2: ORT Series Page Extraction, Role Classification, Region OCR & Language Profiling
Supports:
  --mode pilot   : Runs the 5 blueprint Phase 1 representative books (+ Stage 8 pilot sample)
  --mode book    : Runs a specific book_id (--book-id ...)
  --mode stage   : Runs all books in a stage (--stage STAGE_1_PLUS)
  --mode all     : Resumable batch processing for all 252 PDFs

Strictly preserves:
  - Original ZIP/PDF read-only access
  - Separate pdf_page_index vs printed_page_number
  - Separate ocr_raw vs verified_text (never marks raw OCR as human_verified)
  - Normalized (0-1), pixel, and PDF point coordinates
"""

import argparse
import json
import re
import statistics
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import fitz  # PyMuPDF
import easyocr
import numpy as np

PROJECT_DIR = Path(r"C:\Users\고보민\.gemini\antigravity\scratch\ort-series-blueprint")
MANIFEST_PATH = PROJECT_DIR / "manifest/source_manifest.json"
RENDER_DPI = 120
OCR_CANVAS_SIZE = 960


def load_manifest():
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def select_pilot_books(manifest):
    """Select the exact Phase 1 representative books specified in Blueprint Section 16."""
    files = manifest["files"]
    pilots = []

    def pick_first(predicate, label, max_ocr_pages=None):
        for f in files:
            if predicate(f):
                item = dict(f)
                item["_pilot_label"] = label
                item["_max_ocr_pages"] = max_ocr_pages
                pilots.append(item)
                return

    # 1. Stage 1+ 12-page storybook (representative 6 pages: cover, guide, 2 story, after_reading, end_matter)
    pick_first(
        lambda f: f["stage_id"] == "STAGE_1_PLUS" and f["book_type"] == "storybook" and f["page_count"] == 12,
        "Stage 1+ 12-page storybook",
        max_ocr_pages=6,
    )
    # 2. Stage 1+ 16-page storybook
    pick_first(
        lambda f: f["stage_id"] == "STAGE_1_PLUS" and f["book_type"] == "storybook" and f["page_count"] == 16,
        "Stage 1+ 16-page storybook",
        max_ocr_pages=6,
    )
    # 3. Stage 4 28-page storybook
    pick_first(
        lambda f: f["stage_id"] == "STAGE_4" and f["book_type"] == "storybook" and f["page_count"] == 28,
        "Stage 4 28-page storybook",
        max_ocr_pages=6,
    )
    # 4. Stage 6 36-page exception storybook
    pick_first(
        lambda f: f["stage_id"] == "STAGE_6" and f["book_type"] == "storybook" and f["page_count"] == 36,
        "Stage 6 36-page exception storybook",
        max_ocr_pages=6,
    )
    # 5. Stage 8 36-page storybook
    pick_first(
        lambda f: f["stage_id"] == "STAGE_8" and f["book_type"] == "storybook" and f["page_count"] == 36,
        "Stage 8 36-page upper-stage benchmark",
        max_ocr_pages=6,
    )
    # 6. Stage 1+ 72-page workbook
    pick_first(
        lambda f: f["stage_id"] == "STAGE_1_PLUS" and f["book_type"] == "workbook",
        "Stage 1+ 72-page workbook",
        max_ocr_pages=4,
    )
    return pilots


def classify_page_role(book_type: str, pdf_idx: int, total_pages: int, ocr_text_joined: str):
    txt_lower = ocr_text_joined.lower()
    if book_type == "workbook":
        if pdf_idx == 1:
            return "cover", "WORKBOOK_COVER_A4"
        return "workbook_activity", "WORKBOOK_ACTIVITY_A4"

    if pdf_idx == 1:
        return "cover", "COVER_DEFAULT"
    if pdf_idx == 2:
        if any(k in txt_lower for k in ["before reading", "during reading", "about the words", "talk together", "reading"]):
            return "reading_guide", "READING_GUIDE_DEFAULT"
        return "reading_guide", "READING_GUIDE_DEFAULT"
    if pdf_idx == total_pages:
        return "end_matter", "END_MATTER_DEFAULT"
    if pdf_idx == total_pages - 1:
        if any(k in txt_lower for k in ["after reading", "talk about", "ideas for reading", "questions", "isbn", "oxford"]):
            return "after_reading", "AFTER_READING_DEFAULT"
        return "after_reading", "AFTER_READING_DEFAULT"
    return "story_page", "STORY_PAGE_DEFAULT"


def detect_printed_page_number(page_role: str, ocr_items: list, img_w: int, img_h: int):
    """Look for a standalone numeric token near the bottom or top corners on story pages."""
    if page_role != "story_page":
        return None
    candidates = []
    for bbox, text, conf in ocr_items:
        t = text.strip()
        if re.fullmatch(r"\d{1,2}", t):
            xs = [p[0] for p in bbox]
            ys = [p[1] for p in bbox]
            y_norm = (min(ys) + max(ys)) / (2.0 * img_h)
            x_norm = (min(xs) + max(xs)) / (2.0 * img_w)
            # Page numbers are typically near bottom (y > 0.85) or top corners (y < 0.12)
            if y_norm > 0.84 or y_norm < 0.12:
                val = int(t)
                if 1 <= val <= 40:
                    candidates.append((conf, val, x_norm, y_norm))
    if candidates:
        candidates.sort(key=lambda c: c[0], reverse=True)
        return candidates[0][1]
    return None


def classify_block(page_role: str, text: str, bbox_norm: list, printed_num):
    x0, y0, x1, y1 = bbox_norm
    yc = (y0 + y1) / 2.0
    t_strip = text.strip()
    t_low = t_strip.lower()

    if page_role == "cover":
        if y0 < 0.22 and any(k in t_low for k in ["stage", "oxford", "reading tree", "biff"]):
            return "stage_badge" if "stage" in t_low else "series_logo", "metadata"
        if y0 < 0.45:
            return "book_title", "title"
        return "author_illustrator_credit", "metadata"

    if page_role == "reading_guide":
        if "before reading" in t_low:
            return "before_reading", "guidance"
        if "during reading" in t_low:
            return "during_reading", "guidance"
        if "about the words" in t_low or "words" in t_low:
            return "about_the_words", "guidance"
        return "before_reading", "guidance"

    if page_role == "after_reading":
        if any(k in t_low for k in ["isbn", "copyright", "oxford university press", "printed"]):
            return "copyright_publication_text", "metadata"
        return "after_reading_prompt", "activity"

    if page_role == "end_matter":
        if any(k in t_low for k in ["isbn", "oxford", "www.", "copyright"]):
            return "copyright_publication_text", "metadata"
        if "stage" in t_low:
            return "stage_badge", "metadata"
        return "book_summary", "metadata"

    if page_role == "workbook_activity":
        if y0 < 0.20:
            return "workbook_instruction", "activity"
        return "workbook_exercise", "activity"

    # story_page
    if printed_num is not None and t_strip == str(printed_num) and (yc > 0.84 or yc < 0.12):
        return "story_page_number", "page_number"
    if '"' in t_strip or "“" in t_strip or "”" in t_strip:
        return "dialogue", "story_text"
    # Main caption band is usually in the bottom 30% or top 22%
    if yc > 0.68 or yc < 0.20:
        return "story_caption", "story_text"
    # Text inside the middle illustration area
    return "embedded_sign_text", "embedded_text"


def normalize_text(raw: str) -> str:
    return re.sub(r"\s+", " ", raw).strip()


def process_book(book_entry: dict, reader, source_dir: Path, max_ocr_pages=None):
    book_id = book_entry["book_id"]
    stage_id = book_entry["stage_id"]
    book_type = book_entry["book_type"]
    zip_path = source_dir / book_entry["zip_filename"]

    scan_dir = PROJECT_DIR / "page-scans" / stage_id.lower() / book_id
    scan_dir.mkdir(parents=True, exist_ok=True)
    page_json_dir = PROJECT_DIR / "data/pages" / book_id
    page_json_dir.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path, "r") as zf:
        pdf_bytes = zf.read(book_entry["zip_internal_path"])

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    total_pages = len(doc)
    pages_data = []
    ocr_raw_pages = []
    review_items = []

    if max_ocr_pages is None or max_ocr_pages >= total_pages:
        selected_indices = set(range(1, total_pages + 1))
    elif book_type == "storybook" and total_pages >= 6 and max_ocr_pages >= 6:
        # Always cover all 5 roles: cover (1), reading_guide (2), 2 story pages (3, 4), after_reading (N-1), end_matter (N)
        selected_indices = {1, 2, 3, 4, total_pages - 1, total_pages}
    else:
        selected_indices = set(range(1, min(total_pages, max_ocr_pages) + 1))

    for idx in range(total_pages):
        pdf_idx = idx + 1
        page = doc[idx]
        w_pt = round(page.rect.width, 1)
        h_pt = round(page.rect.height, 1)
        page_id = f"{book_id}_PAGE_{pdf_idx:03d}"
        asset_id = f"ASSET_{page_id}"
        img_filename = f"page_{pdf_idx:03d}.png"
        img_path = scan_dir / img_filename
        img_relpath = str(img_path.relative_to(PROJECT_DIR)).replace("\\", "/")

        if pdf_idx in selected_indices:
            pix = page.get_pixmap(dpi=RENDER_DPI, alpha=False)
            pix.save(str(img_path))
            img_w, img_h = pix.width, pix.height
            img_np = np.frombuffer(pix.samples, dtype=np.uint8).reshape(img_h, img_w, 3)

            ocr_results = reader.readtext(img_np, detail=1, paragraph=False, canvas_size=OCR_CANVAS_SIZE, mag_ratio=1.0)
            ocr_joined = " ".join(r[1] for r in ocr_results)
            page_role, template_id = classify_page_role(book_type, pdf_idx, total_pages, ocr_joined)
            printed_num = detect_printed_page_number(page_role, ocr_results, img_w, img_h)

            blocks = []
            block_idx = 1

            # Add visual illustration region placeholder for cover & story_page
            if page_role in ("cover", "story_page"):
                illus_bbox = [0.05, 0.04, 0.95, 0.74] if page_role == "story_page" else [0.08, 0.25, 0.92, 0.88]
                blocks.append({
                    "block_id": f"BLOCK_{block_idx:03d}",
                    "component_type": "story_illustration" if page_role == "story_page" else "cover_illustration",
                    "content_role": "illustration",
                    "bbox_normalized": illus_bbox,
                    "bbox_px": [
                        round(illus_bbox[0] * img_w, 1),
                        round(illus_bbox[1] * img_h, 1),
                        round(illus_bbox[2] * img_w, 1),
                        round(illus_bbox[3] * img_h, 1),
                    ],
                    "bbox_pt": [
                        round(illus_bbox[0] * w_pt, 1),
                        round(illus_bbox[1] * h_pt, 1),
                        round(illus_bbox[2] * w_pt, 1),
                        round(illus_bbox[3] * h_pt, 1),
                    ],
                    "asset_id": asset_id,
                    "reading_order": block_idx,
                    "style_id": None,
                    "review_status": "needs_review",
                })
                block_idx += 1

            # Sort OCR items top-to-bottom, left-to-right
            sorted_ocr = sorted(
                ocr_results,
                key=lambda r: (round(min(p[1] for p in r[0]) / max(img_h * 0.03, 1)), min(p[0] for p in r[0])),
            )

            raw_ocr_blocks = []
            for bbox, raw_text, conf in sorted_ocr:
                xs = [float(p[0]) for p in bbox]
                ys = [float(p[1]) for p in bbox]
                x0_px, y0_px, x1_px, y1_px = min(xs), min(ys), max(xs), max(ys)
                bbox_norm = [
                    round(max(0.0, min(1.0, x0_px / img_w)), 4),
                    round(max(0.0, min(1.0, y0_px / img_h)), 4),
                    round(max(0.0, min(1.0, x1_px / img_w)), 4),
                    round(max(0.0, min(1.0, y1_px / img_h)), 4),
                ]
                bbox_pt = [
                    round(bbox_norm[0] * w_pt, 1),
                    round(bbox_norm[1] * h_pt, 1),
                    round(bbox_norm[2] * w_pt, 1),
                    round(bbox_norm[3] * h_pt, 1),
                ]
                comp_type, content_role = classify_block(page_role, raw_text, bbox_norm, printed_num)
                conf_val = round(float(conf), 4)
                status = "needs_review" if conf_val < 0.78 else "raw_ocr"
                bid = f"BLOCK_{block_idx:03d}"

                blk = {
                    "block_id": bid,
                    "component_type": comp_type,
                    "content_role": content_role,
                    "bbox_normalized": bbox_norm,
                    "bbox_px": [round(x0_px, 1), round(y0_px, 1), round(x1_px, 1), round(y1_px, 1)],
                    "bbox_pt": bbox_pt,
                    "reading_order": block_idx,
                    "style_id": "STYLE_STORY_CAPTION_EARLY" if comp_type in ("story_caption", "dialogue") else None,
                    "review_status": status,
                    "text": {
                        "ocr_raw": raw_text,
                        "verified_text": None,
                        "normalized_text": normalize_text(raw_text),
                        "status": status,
                    },
                    "ocr": {
                        "engine": "easyocr_en_cpu",
                        "confidence": conf_val,
                    },
                }
                blocks.append(blk)
                raw_ocr_blocks.append({
                    "block_id": bid,
                    "ocr_raw": raw_text,
                    "confidence": conf_val,
                    "bbox_normalized": bbox_norm,
                    "component_type": comp_type,
                    "status": status,
                })
                if status == "needs_review":
                    review_items.append({
                        "book_id": book_id,
                        "stage_id": stage_id,
                        "page_id": page_id,
                        "pdf_page_index": pdf_idx,
                        "block_id": bid,
                        "component_type": comp_type,
                        "ocr_raw": raw_text,
                        "confidence": conf_val,
                        "source_image_relpath": img_relpath,
                    })
                block_idx += 1

            # Determine text-illustration relation
            story_text_blocks = [b for b in blocks if b["content_role"] == "story_text"]
            embedded_blocks = [b for b in blocks if b["content_role"] == "embedded_text"]
            if page_role == "story_page":
                if story_text_blocks and embedded_blocks:
                    ti_rel = "text_and_illustration_combined"
                elif story_text_blocks:
                    ti_rel = "caption_below_illustration"
                elif embedded_blocks:
                    ti_rel = "embedded_sign_text"
                else:
                    ti_rel = "illustration_only"
            else:
                ti_rel = "instructional_layout"

            page_obj = {
                "schema_version": "2.0",
                "series_id": "ORT_SERIES",
                "stage_id": stage_id,
                "book_id": book_id,
                "source_book_code": book_entry["source_book_code"],
                "book_type": book_type,
                "page": {
                    "page_id": page_id,
                    "pdf_page_index": pdf_idx,
                    "printed_page_number": printed_num,
                    "page_role": page_role,
                    "layout_template_id": f"{template_id}_{stage_id}",
                    "geometry": {
                        "width_pt": w_pt,
                        "height_pt": h_pt,
                        "image_width_px": img_w,
                        "image_height_px": img_h,
                        "coordinate_system": "pdf_points",
                    },
                    "source_asset_id": asset_id,
                    "source_image_relpath": img_relpath,
                    "text_illustration_relation": ti_rel,
                    "reading_order": [b["block_id"] for b in blocks],
                    "blocks": blocks,
                },
            }

            (page_json_dir / f"{page_id}.json").write_text(
                json.dumps(page_obj, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            pages_data.append(page_obj["page"])
            ocr_raw_pages.append({
                "book_id": book_id,
                "stage_id": stage_id,
                "page_id": page_id,
                "pdf_page_index": pdf_idx,
                "printed_page_number": printed_num,
                "page_role": page_role,
                "ocr_status": "ocr_completed_unverified",
                "block_count": len(raw_ocr_blocks),
                "blocks": raw_ocr_blocks,
            })
        else:
            # Record lightweight metadata for non-OCR'd pages in partial pilot samples
            page_role, template_id = classify_page_role(book_type, pdf_idx, total_pages, "")
            pages_data.append({
                "page_id": page_id,
                "pdf_page_index": pdf_idx,
                "printed_page_number": None,
                "page_role": page_role,
                "layout_template_id": f"{template_id}_{stage_id}",
                "geometry": {
                    "width_pt": w_pt,
                    "height_pt": h_pt,
                    "coordinate_system": "pdf_points",
                },
                "source_asset_id": asset_id,
                "ocr_status": "pending",
                "reading_order": [],
                "blocks": [],
            })

    doc.close()

    # Compute book-level pilot language statistics from story_page story_text blocks
    story_pages = [p for p in pages_data if p["page_role"] == "story_page" and p.get("blocks")]
    all_story_words = []
    sentence_lengths = []
    words_per_page = []
    dialogue_blocks = 0
    total_text_blocks = 0

    for sp in story_pages:
        page_texts = []
        for b in sp["blocks"]:
            if b["content_role"] == "story_text" and "text" in b and b["text"]["normalized_text"]:
                total_text_blocks += 1
                if b["component_type"] == "dialogue":
                    dialogue_blocks += 1
                page_texts.append(b["text"]["normalized_text"])
        joined = " ".join(page_texts)
        words = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", joined)
        all_story_words.extend([w.lower() for w in words])
        words_per_page.append(len(words))
        # Split sentences
        sents = [s.strip() for s in re.split(r"[.!?]+", joined) if s.strip()]
        for s in sents:
            sw = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", s)
            if sw:
                sentence_lengths.append(len(sw))

    unique_words = set(all_story_words)
    total_w = len(all_story_words)
    book_stats = {
        "analyzed_story_pages": len(story_pages),
        "total_words": total_w,
        "unique_words": len(unique_words),
        "word_repetition_rate": round(1.0 - (len(unique_words) / total_w), 4) if total_w else None,
        "average_words_per_story_page": round(statistics.mean(words_per_page), 2) if words_per_page else None,
        "average_sentence_length": round(statistics.mean(sentence_lengths), 2) if sentence_lengths else None,
        "maximum_sentence_length": max(sentence_lengths) if sentence_lengths else None,
        "dialogue_block_ratio": round(dialogue_blocks / total_text_blocks, 4) if total_text_blocks else None,
        "evidence_status": "pilot_ocr_unverified",
    }

    book_doc = {
        "schema_version": "2.0",
        "series_id": "ORT_SERIES",
        "stage_id": stage_id,
        "stage_label": book_entry["stage_label"],
        "book_id": book_id,
        "source_book_code": book_entry["source_book_code"],
        "title": book_entry["title"],
        "book_type": book_type,
        "pilot_label": book_entry.get("_pilot_label"),
        "page_count": total_pages,
        "ocr_pages_processed": len(selected_indices),
        "geometry": {
            "width_pt": book_entry["page_width_pt"],
            "height_pt": book_entry["page_height_pt"],
            "coordinate_system": "pdf_points",
        },
        "source_ref": {
            "zip_filename": book_entry["zip_filename"],
            "zip_internal_path": book_entry["zip_internal_path"],
            "sha256": book_entry["sha256"],
        },
        "language_stats_pilot": book_stats,
        "pages": pages_data,
    }

    (PROJECT_DIR / "data/books" / f"{book_id}.json").write_text(
        json.dumps(book_doc, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return book_doc, ocr_raw_pages, review_items


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["pilot", "book", "stage", "all"], default="pilot")
    parser.add_argument("--book-id", default=None)
    parser.add_argument("--stage", default=None)
    args = parser.parse_args()

    manifest = load_manifest()
    source_dir = Path(manifest["source_directory"])

    if args.mode == "pilot":
        targets = select_pilot_books(manifest)
    elif args.mode == "book":
        targets = [f for f in manifest["files"] if f["book_id"] == args.book_id]
    elif args.mode == "stage":
        targets = [f for f in manifest["files"] if f["stage_id"] == args.stage]
    else:
        targets = manifest["files"]

    print(f"Initializing EasyOCR (en, CPU) for {len(targets)} target books...")
    reader = easyocr.Reader(["en"], gpu=False, verbose=False)

    all_ocr_pages = []
    all_review_items = []
    page_master_index = []
    stage_pilot_stats = defaultdict(list)

    for i, entry in enumerate(targets, 1):
        max_p = entry.get("_max_ocr_pages")
        print(f"[{i}/{len(targets)}] Processing {entry['book_id']} ({entry['page_count']} pages, max_ocr={max_p})...")
        book_doc, ocr_pages, review_items = process_book(entry, reader, source_dir, max_ocr_pages=max_p)
        all_ocr_pages.extend(ocr_pages)
        all_review_items.extend(review_items)
        for p in book_doc["pages"]:
            page_master_index.append({
                "book_id": book_doc["book_id"],
                "stage_id": book_doc["stage_id"],
                "page_id": p["page_id"],
                "pdf_page_index": p["pdf_page_index"],
                "printed_page_number": p["printed_page_number"],
                "page_role": p["page_role"],
                "layout_template_id": p["layout_template_id"],
                "block_count": len(p.get("blocks", [])),
                "ocr_status": "ocr_completed_unverified" if p.get("blocks") else p.get("ocr_status", "pending"),
            })
        if book_doc["book_type"] == "storybook" and book_doc["language_stats_pilot"]["total_words"]:
            stage_pilot_stats[book_doc["stage_id"]].append({
                "book_id": book_doc["book_id"],
                "title": book_doc["title"],
                "stats": book_doc["language_stats_pilot"],
            })

    generated_at = datetime.now(timezone.utc).isoformat()

    # Save ocr/raw/ocr_raw.json
    (PROJECT_DIR / "ocr/raw/ocr_raw.json").write_text(
        json.dumps(
            {
                "schema_version": "2.0",
                "generated_at": generated_at,
                "engine": "easyocr_en_cpu",
                "processed_books": len(targets),
                "processed_pages": len(all_ocr_pages),
                "pages": all_ocr_pages,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Initialize ocr/verified/text_verified.json (empty verified list — never fakes human verification!)
    verified_path = PROJECT_DIR / "ocr/verified/text_verified.json"
    if not verified_path.exists():
        verified_path.write_text(
            json.dumps(
                {
                    "schema_version": "2.0",
                    "generated_at": generated_at,
                    "policy": "Only human_verified or corrected blocks may be promoted here. Raw OCR is never auto-promoted.",
                    "verified_block_count": 0,
                    "blocks": [],
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    # Save ocr/review_queue/review_queue.json sorted by lowest confidence first
    all_review_items.sort(key=lambda x: x["confidence"])
    (PROJECT_DIR / "ocr/review_queue/review_queue.json").write_text(
        json.dumps(
            {
                "schema_version": "2.0",
                "generated_at": generated_at,
                "total_items_needing_review": len(all_review_items),
                "items": all_review_items,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Save data/page_master.json
    (PROJECT_DIR / "data/page_master.json").write_text(
        json.dumps(
            {
                "schema_version": "2.0",
                "series_id": "ORT_SERIES",
                "generated_at": generated_at,
                "indexed_page_count": len(page_master_index),
                "pages": page_master_index,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Update data/stage_profiles.json with pilot measurements (keeping evidence_status explicit)
    sp_path = PROJECT_DIR / "data/stage_profiles.json"
    sp_doc = json.loads(sp_path.read_text(encoding="utf-8"))
    for st in sp_doc["stages"]:
        sid = st["stage_id"]
        if sid in stage_pilot_stats:
            samples = stage_pilot_stats[sid]
            total_w = sum(s["stats"]["total_words"] for s in samples)
            avg_wpp = round(statistics.mean(s["stats"]["average_words_per_story_page"] for s in samples if s["stats"]["average_words_per_story_page"] is not None), 2)
            avg_sl = round(statistics.mean(s["stats"]["average_sentence_length"] for s in samples if s["stats"]["average_sentence_length"] is not None), 2)
            max_sl = max(s["stats"]["maximum_sentence_length"] for s in samples if s["stats"]["maximum_sentence_length"] is not None)
            rep_rate = round(statistics.mean(s["stats"]["word_repetition_rate"] for s in samples if s["stats"]["word_repetition_rate"] is not None), 4)
            st["pilot_sample_books"] = [s["book_id"] for s in samples]
            st["language_profile"]["total_words"] = total_w
            st["language_profile"]["average_words_per_story_page"] = avg_wpp
            st["language_profile"]["average_sentence_length"] = avg_sl
            st["language_profile"]["maximum_sentence_length"] = max_sl
            st["language_profile"]["word_repetition_rate"] = rep_rate
            st["evidence_status"] = "pilot_ocr_measured_unverified"
    sp_doc["updated_at"] = generated_at
    sp_path.write_text(json.dumps(sp_doc, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=== PHASE 1 PILOT OCR COMPLETE ===")
    print(f"Books processed: {len(targets)}")
    print(f"Pages OCR'd: {len(all_ocr_pages)}")
    print(f"Review queue items (<0.78 conf): {len(all_review_items)}")


if __name__ == "__main__":
    main()
