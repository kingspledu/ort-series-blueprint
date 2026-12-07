"""
PHASE 5 & SECTION 13: Automated Validation Engine
Validates:
  1. Source manifest & anomalies integrity (252 PDFs, 5,740 pages, SHA-256, ORT022/048/169)
  2. Page JSON files against data/schemas/page.schema.json
  3. OCR raw vs verified separation (no unverified text marked human_verified)
  4. New original book JSONs against new_book_content.schema.json + copyright/originality checks
Outputs:
  validation/reports/validation_report.json
"""

import json
from datetime import datetime, timezone
from pathlib import Path
import jsonschema

PROJECT_DIR = Path(r"C:\Users\고보민\.gemini\antigravity\scratch\ort-series-blueprint")


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_all():
    report = {
        "schema_version": "2.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "checks": {},
        "errors": [],
        "warnings": [],
        "overall_status": "PASS",
    }

    # 1. Source Manifest & Anomalies
    manifest = load_json(PROJECT_DIR / "manifest/source_manifest.json")
    anomalies = load_json(PROJECT_DIR / "manifest/source_anomalies.json")
    totals = manifest["totals"]
    src_checks = {
        "core_zip_count_is_8": totals["core_zip_count"] == 8,
        "total_pdf_count_is_252": totals["total_pdf_count"] == 252,
        "storybook_pdf_count_is_251": totals["storybook_pdf_count"] == 251,
        "workbook_pdf_count_is_1": totals["workbook_pdf_count"] == 1,
        "total_pages_is_5740": totals["total_pages"] == 5740,
        "all_files_have_sha256": all(bool(f.get("sha256")) for f in manifest["files"]),
        "ort022_duplicate_recorded": any(d["source_book_code"] == "ORT022" for d in anomalies["duplicate_source_book_codes"]),
        "ort048_missing_recorded": any(m["source_book_code"] == "ORT048" for m in anomalies["missing_source_book_numbers"]),
        "ort169_missing_recorded": any(m["source_book_code"] == "ORT169" for m in anomalies["missing_source_book_numbers"]),
        "unique_book_ids": len({f["book_id"] for f in manifest["files"]}) == len(manifest["files"]),
    }
    report["checks"]["source_integrity"] = src_checks
    for k, v in src_checks.items():
        if not v:
            report["errors"].append(f"source_integrity failed: {k}")

    # 2. Page JSON Schema Validation
    page_schema = load_json(PROJECT_DIR / "data/schemas/page.schema.json")
    page_files = sorted((PROJECT_DIR / "data/pages").rglob("*.json"))
    page_valid = 0
    page_invalid = 0
    fake_verified_count = 0

    for pf in page_files:
        doc = load_json(pf)
        try:
            jsonschema.validate(instance=doc, schema=page_schema)
            page_valid += 1
        except jsonschema.ValidationError as e:
            page_invalid += 1
            report["errors"].append(f"Page schema error in {pf.name}: {e.message}")

        for blk in doc.get("page", {}).get("blocks", []):
            txt = blk.get("text")
            if txt and txt.get("status") == "human_verified" and not txt.get("verified_text"):
                fake_verified_count += 1
                report["errors"].append(f"OCR policy violation in {pf.name} {blk['block_id']}: marked human_verified without verified_text")

    report["checks"]["page_json_validation"] = {
        "total_page_jsons_checked": len(page_files),
        "valid_count": page_valid,
        "invalid_count": page_invalid,
        "ocr_verification_policy_violations": fake_verified_count,
    }

    # 3. New Original Books Validation (Schema + Copyright Originality)
    new_book_schema = load_json(PROJECT_DIR / "data/schemas/new_book_content.schema.json")
    rules = load_json(PROJECT_DIR / "data/validation_rules.json")
    forbidden = [s.lower() for s in rules["forbidden_original_character_names_in_new_books"]]

    new_books_dir = PROJECT_DIR / "exports/new_books"
    new_book_files = sorted(new_books_dir.glob("*.json")) if new_books_dir.exists() else []
    nb_results = []
    for nbf in new_book_files:
        nb = load_json(nbf)
        nb_errors = []
        try:
            jsonschema.validate(instance=nb, schema=new_book_schema)
        except jsonschema.ValidationError as e:
            nb_errors.append(f"Schema error: {e.message}")

        if len(nb.get("pages", [])) != nb.get("page_count"):
            nb_errors.append(f"Page count mismatch: declared {nb.get('page_count')} vs actual {len(nb.get('pages', []))}")

        raw_str = json.dumps(nb).lower()
        for term in forbidden:
            if term in raw_str:
                nb_errors.append(f"Copyright originality violation: forbidden original term '{term}' found")

        nb_results.append({
            "book_id": nb.get("book_id", nbf.name),
            "target_stage_id": nb.get("target_stage_id"),
            "page_count": nb.get("page_count"),
            "status": "PASS" if not nb_errors else "FAIL",
            "errors": nb_errors,
        })
        report["errors"].extend([f"{nbf.name}: {e}" for e in nb_errors])

    report["checks"]["new_original_books"] = nb_results

    if report["errors"]:
        report["overall_status"] = "FAIL"

    out_path = PROJECT_DIR / "validation/reports/validation_report.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"=== VALIDATION {report['overall_status']} ===")
    print(f"Source checks passed: {sum(src_checks.values())}/{len(src_checks)}")
    print(f"Page JSONs validated: {page_valid}/{len(page_files)}")
    print(f"New original books validated: {len(nb_results)}")
    print(f"Errors: {len(report['errors'])}")
    return report


if __name__ == "__main__":
    validate_all()
