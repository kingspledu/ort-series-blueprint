# Validation Rules (ORT Series Blueprint v2.0)

Run automated validation at any time via:
```powershell
python validation/validator.py
```

## Checks Executed
1. **Source Integrity:** Verifies 8 core ZIPs, 252 PDFs (251 storybooks + 1 workbook), 5,740 pages, SHA-256 hashes, unique `book_id`s, and explicit recording of `ORT022` duplicate and `ORT048`/`ORT169` missing codes.
2. **Page JSON Schema (`data/schemas/page.schema.json`):** Validates every generated page JSON for required metadata, normalized `[0, 1]` bounding boxes, separated `pdf_page_index` vs `printed_page_number`, and valid `page_role`/`component_type` enums.
3. **OCR Verification Policy:** Ensures no block is marked `human_verified` without an explicit non-null `verified_text`.
4. **New Original Books (`data/schemas/new_book_content.schema.json`):** Validates schema compliance, page-count integrity, and zero reuse of forbidden original ORT character/brand terms.
5. **Strict Rendering Slot Check (`renderer/pdf_renderer.py`):** Blocks PDF generation on any text overflow.
