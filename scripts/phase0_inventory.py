"""
PHASE 0: ORT Series Source Inventory & Integrity Verification
Scans the 8 core Stage 1+-8 ZIP archives (252 PDFs) and any supplementary archives
in the source directory without modifying originals.
Outputs:
  - manifest/source_manifest.json
  - manifest/source_manifest.csv
  - manifest/source_anomalies.json
  - manifest/supplementary_manifest.json
  - data/series_master.json
  - data/book_master.json
  - data/stage_profiles.json
"""

import csv
import hashlib
import json
import os
import re
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import fitz  # PyMuPDF

SOURCE_DIR = Path(r"C:\Users\고보민\Downloads\antigravity\ort")
PROJECT_DIR = Path(r"C:\Users\고보민\.gemini\antigravity\scratch\ort-series-blueprint")

CORE_STAGE_ZIPS = [
    ("STAGE_1_PLUS", "Stage 1+", "ORT_Stage1+-20261206T132234Z-1-001.zip"),
    ("STAGE_2", "Stage 2", "ORT Stage 2-20261206T132232Z-1-001.zip"),
    ("STAGE_3", "Stage 3", "ORT Stage 3-20261206T132238Z-1-001.zip"),
    ("STAGE_4", "Stage 4", "ORT_Stage4-20261206T132241Z-1-001.zip"),
    ("STAGE_5", "Stage 5", "ORT_Stage5-20261206T132245Z-1-001.zip"),
    ("STAGE_6", "Stage 6", "ORT_Stage6-20261206T132249Z-1-001.zip"),
    ("STAGE_7", "Stage 7", "ORT_Stage7-20261206T132253Z-1-001.zip"),
    ("STAGE_8", "Stage 8", "ORT_Stage8-20261206T132257Z-1-001.zip"),
]

STAGE_SHORT_CODE = {
    "STAGE_1_PLUS": "S1P",
    "STAGE_2": "S2",
    "STAGE_3": "S3",
    "STAGE_4": "S4",
    "STAGE_5": "S5",
    "STAGE_6": "S6",
    "STAGE_7": "S7",
    "STAGE_8": "S8",
}

SUPPLEMENTARY_ZIPS = [
    "ORT STAGE1+-20261206T160523Z-1-001.zip",
]


def ensure_dirs():
    dirs = [
        "source/archives",
        "source/pdf",
        "manifest",
        "page-scans",
        "ocr/raw",
        "ocr/verified",
        "ocr/review_queue",
        "data/stages",
        "data/books",
        "data/pages",
        "data/profiles",
        "data/components",
        "data/design",
        "data/schemas",
        "assets/source_page_images",
        "assets/source_crops",
        "assets/generated_illustrations",
        "assets/fonts",
        "assets/icons",
        "ai-reference",
        "templates/cover",
        "templates/reading_guide",
        "templates/story_page",
        "templates/after_reading",
        "templates/end_matter",
        "templates/workbook",
        "renderer",
        "validation/reports",
        "validation/visual_comparisons",
        "validation/schema_results",
        "exports/preview",
        "exports/pdf",
        "exports/reference_packages",
        "scripts",
        "web",
    ]
    for d in dirs:
        (PROJECT_DIR / d).mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def slugify(text: str) -> str:
    text = text.upper()
    text = re.sub(r"[^A-Z0-9]+", "_", text)
    text = re.sub(r"_+", "_", text).strip("_")
    return text or "UNTITLED"


def parse_pdf_filename(filename: str, stage_id: str):
    """Parse ORT code, title, book_type, and detect filename anomalies."""
    stem = Path(filename).stem
    notes = []

    # Check workbook (use token boundary so 'Strawberry' is not matched!)
    if re.search(r"(?:^|[_\s\-])WB(?:[_\s\-]|$)|WORKBOOK", stem, re.IGNORECASE):
        book_type = "workbook"
        m_code = re.search(r"(ORT_WB_[0-9\-]+)", stem, re.IGNORECASE)
        source_code = m_code.group(1).upper() if m_code else "ORT_WB"
        title = stem
        book_id = f"ORT_{STAGE_SHORT_CODE[stage_id]}_{slugify(source_code)}_WORKBOOK"
        normalized_filename = f"{book_id}.pdf"
        return {
            "book_type": book_type,
            "source_book_code": source_code,
            "source_book_number": None,
            "title": title,
            "book_id": book_id,
            "normalized_filename": normalized_filename,
            "has_non_ascii_filename": not filename.isascii(),
            "notes": notes,
        }

    book_type = "storybook"
    has_non_ascii = not filename.isascii()

    # Clean Korean timestamp suffixes if present (e.g., _2020년... or (오전/오후...))
    cleaned = stem
    if has_non_ascii:
        notes.append("non_ascii_or_timestamp_in_filename")
        # Strip trailing Korean timestamp patterns
        cleaned = re.sub(r"[\s_\-]*(오전|오후|\d{4}년).*$", "", cleaned).strip()
        cleaned = re.sub(r"[^\x00-\x7F]+", " ", cleaned).strip()

    # Extract ORT number e.g. ORT001, ORT 001, ORT136
    m = re.match(r"^(?:ORT[\s_\-]*)?(\d{1,3})[\s_\-\.\)]*(.*)$", cleaned, re.IGNORECASE)
    if m:
        num = int(m.group(1))
        source_code = f"ORT{num:03d}"
        raw_title = m.group(2).strip(" _-.")
    else:
        m2 = re.search(r"ORT[\s_\-]*(\d{1,3})", cleaned, re.IGNORECASE)
        if m2:
            num = int(m2.group(1))
            source_code = f"ORT{num:03d}"
            raw_title = re.sub(r"ORT[\s_\-]*\d{1,3}", "", cleaned, flags=re.IGNORECASE).strip(" _-.")
        else:
            num = None
            source_code = None
            raw_title = cleaned
            notes.append("missing_ort_code_in_filename")

    # Normalize title spacing (e.g., underscores -> spaces)
    title = re.sub(r"[_\s]+", " ", raw_title).strip()
    # Remove trailing duplicate markers like (1) or copy if any, while noting
    title_slug = slugify(title)
    code_part = source_code if source_code else "NO_CODE"
    book_id = f"ORT_{STAGE_SHORT_CODE[stage_id]}_{code_part}_{title_slug}"
    normalized_filename = f"{book_id}.pdf"

    return {
        "book_type": book_type,
        "source_book_code": source_code,
        "source_book_number": num,
        "title": title or stem,
        "book_id": book_id,
        "normalized_filename": normalized_filename,
        "has_non_ascii_filename": has_non_ascii,
        "notes": notes,
    }


def inspect_pdf_bytes(pdf_bytes: bytes):
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page_count = len(doc)
    size_counter = Counter()
    total_text_chars = 0
    total_images = 0
    pages_with_text = 0
    pages_with_images = 0

    for page in doc:
        w = round(page.rect.width, 1)
        h = round(page.rect.height, 1)
        size_counter[(w, h)] += 1
        txt = page.get_text("text").strip()
        if txt:
            total_text_chars += len(txt)
            pages_with_text += 1
        imgs = page.get_images(full=False)
        if imgs:
            total_images += len(imgs)
            pages_with_images += 1

    doc.close()
    dominant_size = size_counter.most_common(1)[0][0] if size_counter else (0.0, 0.0)
    size_variants = [
        {"width_pt": w, "height_pt": h, "page_count": cnt}
        for (w, h), cnt in size_counter.most_common()
    ]
    return {
        "page_count": page_count,
        "page_width_pt": dominant_size[0],
        "page_height_pt": dominant_size[1],
        "page_size_variants": size_variants,
        "has_text_layer": total_text_chars > 0,
        "total_text_chars": total_text_chars,
        "pages_with_text": pages_with_text,
        "total_image_objects": total_images,
        "pages_with_images": pages_with_images,
    }


def run_phase0():
    ensure_dirs()
    generated_at = datetime.now(timezone.utc).isoformat()

    zip_summaries = []
    manifest_entries = []
    book_id_seen = Counter()

    for stage_id, stage_label, zip_name in CORE_STAGE_ZIPS:
        zip_path = SOURCE_DIR / zip_name
        if not zip_path.exists():
            raise FileNotFoundError(f"Missing expected ZIP archive: {zip_path}")

        zip_hash = sha256_file(zip_path)
        zip_size = zip_path.stat().st_size

        with zipfile.ZipFile(zip_path, "r") as zf:
            pdf_members = sorted(
                [info for info in zf.infolist() if not info.is_dir() and info.filename.lower().endswith(".pdf")],
                key=lambda x: x.filename,
            )
            non_pdf_members = [
                info.filename for info in zf.infolist() if not info.is_dir() and not info.filename.lower().endswith(".pdf")
            ]

            zip_summaries.append({
                "stage_id": stage_id,
                "stage_label": stage_label,
                "zip_filename": zip_name,
                "source_path": str(zip_path),
                "file_size_bytes": zip_size,
                "sha256": zip_hash,
                "pdf_count": len(pdf_members),
                "non_pdf_files": non_pdf_members,
            })

            for info in pdf_members:
                pdf_bytes = zf.read(info.filename)
                orig_name = Path(info.filename).name
                parsed = parse_pdf_filename(orig_name, stage_id)

                # Guarantee unique book_id even if duplicate title+code occurs
                base_bid = parsed["book_id"]
                book_id_seen[base_bid] += 1
                if book_id_seen[base_bid] > 1:
                    parsed["book_id"] = f"{base_bid}_{book_id_seen[base_bid]}"
                    parsed["normalized_filename"] = f"{parsed['book_id']}.pdf"
                    parsed["notes"].append("duplicate_book_id_disambiguated")

                pdf_meta = inspect_pdf_bytes(pdf_bytes)
                pdf_hash = sha256_bytes(pdf_bytes)

                entry = {
                    "book_id": parsed["book_id"],
                    "series_id": "ORT_SERIES",
                    "stage_id": stage_id,
                    "stage_label": stage_label,
                    "source_book_code": parsed["source_book_code"],
                    "source_book_number": parsed["source_book_number"],
                    "title": parsed["title"],
                    "book_type": parsed["book_type"],
                    "zip_filename": zip_name,
                    "zip_internal_path": info.filename,
                    "original_filename": orig_name,
                    "normalized_filename": parsed["normalized_filename"],
                    "file_size_bytes": len(pdf_bytes),
                    "sha256": pdf_hash,
                    "page_count": pdf_meta["page_count"],
                    "page_width_pt": pdf_meta["page_width_pt"],
                    "page_height_pt": pdf_meta["page_height_pt"],
                    "page_size_variants": pdf_meta["page_size_variants"],
                    "has_text_layer": pdf_meta["has_text_layer"],
                    "total_text_chars": pdf_meta["total_text_chars"],
                    "pages_with_text": pdf_meta["pages_with_text"],
                    "total_image_objects": pdf_meta["total_image_objects"],
                    "pages_with_images": pdf_meta["pages_with_images"],
                    "has_non_ascii_filename": parsed["has_non_ascii_filename"],
                    "processing_status": "inventoried",
                    "ocr_status": "pending",
                    "notes": parsed["notes"],
                }
                manifest_entries.append(entry)

    # Sort manifest entries by stage order, book_type (storybook first), source_book_number, original_filename
    stage_order = {sid: idx for idx, (sid, _, _) in enumerate(CORE_STAGE_ZIPS)}
    manifest_entries.sort(
        key=lambda e: (
            stage_order[e["stage_id"]],
            0 if e["book_type"] == "storybook" else 1,
            e["source_book_number"] if e["source_book_number"] is not None else 9999,
            e["original_filename"],
        )
    )

    # Detect anomalies
    anomalies = {
        "schema_version": "2.0",
        "generated_at": generated_at,
        "duplicate_source_book_codes": [],
        "missing_source_book_numbers": [],
        "workbooks_separated": [],
        "non_ascii_filenames": [],
        "stage_page_size_variations": [],
        "stage_page_count_variations": [],
        "supplementary_archives_detected": [],
    }

    code_map = defaultdict(list)
    present_numbers = set()
    for e in manifest_entries:
        if e["book_type"] == "storybook" and e["source_book_code"]:
            code_map[e["source_book_code"]].append(e)
            if e["source_book_number"] is not None:
                present_numbers.add(e["source_book_number"])
        if e["book_type"] == "workbook":
            anomalies["workbooks_separated"].append({
                "book_id": e["book_id"],
                "stage_id": e["stage_id"],
                "original_filename": e["original_filename"],
                "page_count": e["page_count"],
                "page_size_pt": [e["page_width_pt"], e["page_height_pt"]],
                "handling": "Separated as book_type='workbook'; excluded from storybook page-count profiles.",
            })
        if e["has_non_ascii_filename"]:
            anomalies["non_ascii_filenames"].append({
                "book_id": e["book_id"],
                "stage_id": e["stage_id"],
                "original_filename": e["original_filename"],
                "normalized_filename": e["normalized_filename"],
                "handling": "Original filename preserved; ASCII normalized_filename added.",
            })

    for code, items in sorted(code_map.items()):
        if len(items) > 1:
            anomalies["duplicate_source_book_codes"].append({
                "source_book_code": code,
                "count": len(items),
                "books": [
                    {
                        "book_id": i["book_id"],
                        "stage_id": i["stage_id"],
                        "title": i["title"],
                        "original_filename": i["original_filename"],
                        "page_count": i["page_count"],
                    }
                    for i in items
                ],
                "handling": "Preserved as distinct books with unique internal book_id values; original source_book_code untouched.",
            })

    if present_numbers:
        min_n, max_n = min(present_numbers), max(present_numbers)
        for n in range(min_n, max_n + 1):
            if n not in present_numbers:
                anomalies["missing_source_book_numbers"].append({
                    "source_book_code": f"ORT{n:03d}",
                    "number": n,
                    "status": "not_present_in_source_archives",
                    "handling": "Recorded as missing; not inferred or fabricated.",
                })

    # Inspect supplementary zips
    supp_entries = []
    for szip_name in SUPPLEMENTARY_ZIPS:
        szip_path = SOURCE_DIR / szip_name
        if szip_path.exists():
            with zipfile.ZipFile(szip_path, "r") as zf:
                members = [info for info in zf.infolist() if not info.is_dir()]
                pdf_cnt = sum(1 for m in members if m.filename.lower().endswith(".pdf"))
                other_files = [m.filename for m in members if not m.filename.lower().endswith(".pdf")]
                anomalies["supplementary_archives_detected"].append({
                    "zip_filename": szip_name,
                    "source_path": str(szip_path),
                    "total_files": len(members),
                    "pdf_count": pdf_cnt,
                    "other_files": other_files,
                    "handling": "Cataloged in supplementary_manifest.json; kept separate from the 252-PDF core Stage 1+-8 inventory.",
                })
                for m in members:
                    supp_entries.append({
                        "zip_filename": szip_name,
                        "zip_internal_path": m.filename,
                        "filename": Path(m.filename).name,
                        "extension": Path(m.filename).suffix.lower(),
                        "file_size_bytes": m.file_size,
                    })

    # Stage summaries & profiles
    stage_profiles = []
    by_stage = defaultdict(list)
    for e in manifest_entries:
        by_stage[e["stage_id"]].append(e)

    for stage_id, stage_label, zip_name in CORE_STAGE_ZIPS:
        items = by_stage[stage_id]
        storybooks = [i for i in items if i["book_type"] == "storybook"]
        workbooks = [i for i in items if i["book_type"] == "workbook"]

        pc_dist = Counter(str(i["page_count"]) for i in storybooks)
        size_dist = Counter(f"{i['page_width_pt']}x{i['page_height_pt']}" for i in storybooks)

        if len(size_dist) > 1:
            anomalies["stage_page_size_variations"].append({
                "stage_id": stage_id,
                "storybook_size_distribution_pt": dict(size_dist),
            })
        if len(pc_dist) > 1:
            anomalies["stage_page_count_variations"].append({
                "stage_id": stage_id,
                "storybook_page_count_distribution": dict(pc_dist),
            })

        stage_profiles.append({
            "stage_id": stage_id,
            "stage_label": stage_label,
            "source_zip": zip_name,
            "total_pdf_count": len(items),
            "source_book_count": len(storybooks),
            "workbook_count": len(workbooks),
            "total_storybook_pages": sum(i["page_count"] for i in storybooks),
            "total_workbook_pages": sum(i["page_count"] for i in workbooks),
            "page_count_distribution": dict(sorted(pc_dist.items(), key=lambda kv: int(kv[0]))),
            "page_size_distribution_pt": dict(size_dist),
            "language_profile": {
                "total_words": None,
                "unique_words": None,
                "word_repetition_rate": None,
                "average_sentence_length": None,
                "maximum_sentence_length": None,
                "average_words_per_story_page": None,
                "dialogue_ratio": None,
                "high_frequency_word_ratio": None,
                "decodable_pattern_profile": [],
            },
            "learning_features": [],
            "evidence_status": "pending_text_analysis",
        })

    # Overall totals
    storybooks_all = [e for e in manifest_entries if e["book_type"] == "storybook"]
    workbooks_all = [e for e in manifest_entries if e["book_type"] == "workbook"]
    totals = {
        "core_zip_count": len(zip_summaries),
        "total_pdf_count": len(manifest_entries),
        "storybook_pdf_count": len(storybooks_all),
        "workbook_pdf_count": len(workbooks_all),
        "total_pages": sum(e["page_count"] for e in manifest_entries),
        "storybook_pages": sum(e["page_count"] for e in storybooks_all),
        "workbook_pages": sum(e["page_count"] for e in workbooks_all),
        "pdfs_with_text_layer": sum(1 for e in manifest_entries if e["has_text_layer"]),
        "total_image_objects": sum(e["total_image_objects"] for e in manifest_entries),
    }

    # Write manifest/source_manifest.json
    source_manifest = {
        "schema_version": "2.0",
        "series_id": "ORT_SERIES",
        "generated_at": generated_at,
        "source_directory": str(SOURCE_DIR),
        "totals": totals,
        "archives": zip_summaries,
        "files": manifest_entries,
    }
    (PROJECT_DIR / "manifest/source_manifest.json").write_text(
        json.dumps(source_manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Write manifest/source_manifest.csv
    csv_fields = [
        "book_id", "stage_id", "stage_label", "source_book_code", "title",
        "book_type", "zip_filename", "original_filename", "normalized_filename",
        "page_count", "page_width_pt", "page_height_pt", "has_text_layer",
        "total_image_objects", "file_size_bytes", "sha256", "processing_status", "notes"
    ]
    with open(PROJECT_DIR / "manifest/source_manifest.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        for e in manifest_entries:
            row = {k: e[k] for k in csv_fields}
            row["notes"] = ";".join(e["notes"])
            writer.writerow(row)

    # Write manifest/source_anomalies.json
    (PROJECT_DIR / "manifest/source_anomalies.json").write_text(
        json.dumps(anomalies, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Write manifest/supplementary_manifest.json
    (PROJECT_DIR / "manifest/supplementary_manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "2.0",
                "generated_at": generated_at,
                "source_directory": str(SOURCE_DIR),
                "total_files": len(supp_entries),
                "files": supp_entries,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Write data/series_master.json
    series_master = {
        "schema_version": "2.0",
        "series_id": "ORT_SERIES",
        "series_name": "Oxford Reading Tree (Stage 1+ to Stage 8 Reference Corpus)",
        "generated_at": generated_at,
        "modes": {
            "archive_mode": "Read-only preservation and inspection of provided source PDFs and scans",
            "new_creation_mode": "Independent original storybook creation adhering to verified structural and pedagogical specs",
        },
        "inventory_summary": totals,
        "stages": [
            {
                "stage_id": sp["stage_id"],
                "stage_label": sp["stage_label"],
                "source_book_count": sp["source_book_count"],
                "workbook_count": sp["workbook_count"],
                "total_storybook_pages": sp["total_storybook_pages"],
                "page_count_distribution": sp["page_count_distribution"],
                "page_size_distribution_pt": sp["page_size_distribution_pt"],
            }
            for sp in stage_profiles
        ],
    }
    (PROJECT_DIR / "data/series_master.json").write_text(
        json.dumps(series_master, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Write data/stage_profiles.json
    (PROJECT_DIR / "data/stage_profiles.json").write_text(
        json.dumps(
            {
                "schema_version": "2.0",
                "series_id": "ORT_SERIES",
                "generated_at": generated_at,
                "stages": stage_profiles,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Write data/book_master.json
    book_master = {
        "schema_version": "2.0",
        "series_id": "ORT_SERIES",
        "generated_at": generated_at,
        "book_count": len(manifest_entries),
        "books": [
            {
                "book_id": e["book_id"],
                "stage_id": e["stage_id"],
                "stage_label": e["stage_label"],
                "source_book_code": e["source_book_code"],
                "title": e["title"],
                "book_type": e["book_type"],
                "page_count": e["page_count"],
                "geometry": {
                    "width_pt": e["page_width_pt"],
                    "height_pt": e["page_height_pt"],
                    "coordinate_system": "pdf_points",
                },
                "source_ref": {
                    "zip_filename": e["zip_filename"],
                    "zip_internal_path": e["zip_internal_path"],
                    "sha256": e["sha256"],
                },
                "ocr_status": e["ocr_status"],
            }
            for e in manifest_entries
        ],
    }
    (PROJECT_DIR / "data/book_master.json").write_text(
        json.dumps(book_master, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print("=== PHASE 0 COMPLETE ===")
    print(json.dumps(totals, indent=2))
    print(f"Duplicates: {len(anomalies['duplicate_source_book_codes'])}")
    print(f"Missing ORT codes: {[m['source_book_code'] for m in anomalies['missing_source_book_numbers']]}")
    print(f"Workbooks separated: {len(anomalies['workbooks_separated'])}")
    print(f"Non-ASCII filenames: {len(anomalies['non_ascii_filenames'])}")
    print(f"Supplementary archives: {len(anomalies['supplementary_archives_detected'])}")


if __name__ == "__main__":
    run_phase0()
