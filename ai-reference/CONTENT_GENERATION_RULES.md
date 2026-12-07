# Content Generation Rules (ORT Series Blueprint v2.0)

## 1. Fixed Structural Elements (Do Not Alter)
- Selected Stage PDF dimensions (`475.7×543.6` for Stage 1+, `472.8×543.6` for Stage 3–5, `464.4×611.5` for Stage 6–8)
- Book page count and role sequence (`cover` → `reading_guide` → `story_page` × N → `after_reading` → `end_matter`)
- Separate `pdf_page_index` (1..total) and `printed_page_number` (`null` on front/back matter, `1..N` on story pages)
- Fixed template slot bounding boxes and strict line/word/char limits in `data/page_templates.json`

## 2. Variable Creative Elements (100% Original)
- Original title, series brand, imprint, and author/illustrator credits
- Original character roster with consistent visual descriptions and signature props
- Original story plot, dialogue, vocabulary, and illustrations
- Original Before Reading, During Reading, About the Words, and After Reading prompts

## 3. Overflow & Originality Guardrails
- **Zero Auto-Shrinking:** If text exceeds a slot limit, `renderer/pdf_renderer.py` raises `SlotOverflowError`. Rewrite the sentence shorter; never shrink fonts or add unplanned pages.
- **Zero Original IP Reuse:** `validation/validator.py` automatically blocks any new book JSON referencing original ORT character names or brand marks.
