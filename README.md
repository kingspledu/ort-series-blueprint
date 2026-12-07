# ORT Series Blueprint — Leveled Reader Format & Layout Reference (Stage 1+–8)

**Live Public Reference Website:** https://kingspledu.github.io/ort-series-blueprint/

A structured, machine-readable layout, geometry, and pedagogical blueprint for reproducing the **Stage 1+ through Stage 8** leveled reader format for **100% original independent storybooks**.

## What Is Included
- **Exact Stage Page Geometries (PDF pt):** Verified MediaBox dimensions across Stage 1+ (`475.7×543.6 pt`), Stage 2 (`472.8×546.5` / `475.7×546.5 pt`), Stage 3–5 (`472.8×543.6 pt`), Stage 6–8 (`464.4×611.5 pt`), and Workbook (`595×842 pt`).
- **Fixed Page Templates & Content Slots:** Normalized `[x0, y0, x1, y1]` bounding boxes, word/character/line limits, and strict no-overflow rules (`data/page_templates.json`).
- **Component Library & Design Tokens:** 21 reusable page components (`data/components/components.json`) and typography/margin/color tokens (`data/design/design_tokens.json`).
- **JSON Schemas & Validator:** Strict schemas (`data/schemas/*.json`) and automated validation (`validation/validator.py`).
- **Fixed-Template PDF Renderer:** ReportLab renderer (`renderer/pdf_renderer.py`) that enforces exact Stage dimensions and blocks text overflow without auto-shrinking fonts.
- **Original Pilot Books:** Two 100% original independent pilot books (`Sunbeam Readers` — Stage 1+ 12p & Stage 4 20p) with rendered PDFs and page previews.

## Copyright Notice
This public repository contains **only structural specifications, layout templates, code, and 100% original pilot creations**. No copyrighted third-party scans, story text, characters, or logos are included.
