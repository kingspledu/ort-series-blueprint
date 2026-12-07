# ORT Series Blueprint — AI Master Reference (v2.0)

> **Purpose:** Self-contained specification enabling an AI system to design, author, validate, and render independent original leveled storybooks (Stage 1+ through Stage 8) adhering to verified ORT structural and pedagogical specifications—without requiring direct access to source PDFs.

## 1. Corpus Ground Truth (Verified Phase 0 Inventory)

| Stage | Total PDFs | Storybooks | Workbooks | Storybook Page Distribution | Storybook Pages | Verified PDF Page Size (pt) |
|---|---:|---:|---:|---|---:|---|
| Stage 1+ | 49 | 48 | 1 | 12p (42), 16p (6) | 600 | `475.7 × 543.6` (WB: `595.0 × 842.0`) |
| Stage 2 | 48 | 48 | 0 | 20p (48) | 960 | `472.8 × 546.5` (36), `475.7 × 546.5` (12) |
| Stage 3 | 36 | 36 | 0 | 20p (36) | 720 | `472.8 × 543.6` |
| Stage 4 | 36 | 36 | 0 | 20p (24), 28p (12) | 816 | `472.8 × 543.6` |
| Stage 5 | 35 | 35 | 0 | 28p (35) | 980 | `472.8 × 543.6` |
| Stage 6 | 18 | 18 | 0 | 28p (17), 36p (1) | 512 | `464.4 × 611.5` |
| Stage 7 | 18 | 18 | 0 | 36p (18) | 648 | `464.4 × 611.5` |
| Stage 8 | 12 | 12 | 0 | 36p (12) | 432 | `464.4 × 611.5` |
| **Total** | **252** | **251** | **1** | **251 storybooks + 1 workbook** | **5,668 (+72 WB = 5,740)** | All 5,740 pages are scan images (0 text layers) |

### Known Source Anomalies (`manifest/source_anomalies.json`)
- **Duplicate Code `ORT022` (Stage 1+):** `ORT_S1P_ORT022_SEE_ME_SKIP` and `ORT_S1P_ORT022_WHAT_A_DIN` are preserved as distinct books using unique `book_id`s.
- **Missing Codes:** `ORT048` and `ORT169` are absent from the source archives and recorded as missing (never fabricated).
- **Workbook Separation:** `ORT_WB_001-006(Stage1+).pdf` (72p, A4 `595 × 842 pt`) is separated as `book_type: "workbook"`.
- **Stage 5 Non-ASCII Filenames:** 14 files contain Korean timestamp suffixes (`오후 11.32.xx`); original names are preserved alongside ASCII `normalized_filename`s.
- **Supplementary Archive:** `ORT STAGE1+-20261206T160523Z-1-001.zip` (60 Stage 1+ workbooks + 3 manuals) is cataloged separately in `manifest/supplementary_manifest.json`.

## 2. Core Architectural Rules
1. **Separate `pdf_page_index` from `printed_page_number`.** Front/back matter (`cover`, `reading_guide`, `after_reading`, `end_matter`) use `printed_page_number: null`.
2. **Never mix `ocr_raw` and `verified_text`.** Raw OCR is stored as `raw_ocr` or `needs_review`; only human-inspected blocks may be promoted to `ocr/verified/text_verified.json`.
3. **Fixed Templates & Strict Slot Enforcement.** Never auto-shrink font sizes or add unplanned pages. If text overflows a slot in `data/page_templates.json`, rewrite the text to fit.
4. **Copyright & Originality.** New creations must use 100% original characters, plots, sentences, illustrations, and independent branding (never reuse original ORT characters, text, or logos).

## 3. Data & Tool Entry Points
- **Manifest & Anomalies:** `manifest/source_manifest.json`, `manifest/source_anomalies.json`
- **Series / Stage / Book / Page Data:** `data/series_master.json`, `data/stage_profiles.json`, `data/book_master.json`, `data/page_master.json`
- **Templates & Design Tokens:** `data/page_templates.json`, `data/components/components.json`, `data/design/design_tokens.json`, `data/content_rules.json`
- **Schemas:** `data/schemas/page.schema.json`, `data/schemas/new_book_content.schema.json`
- **OCR Pipeline:** `python scripts/phase1_pilot_ocr.py --mode [pilot|book|stage|all]`
- **PDF Renderer:** `python renderer/pdf_renderer.py <new_book.json>`
- **Validator:** `python validation/validator.py`
- **Web Workspace:** `python web/serve.py` (serves all 12 blueprint workspace views locally)
