#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validate_product_data.py — Factual & Schema Validator for Parent Product JSON files (V4.4).

Validates:
  - Product identity (brand, commercial_name, category)
  - Verified model numbers (primary_sku)
  - Colors & paired_variants consistency (synchronized with woocommerce_csv Attributes 1, 2, 3)
  - Required key_specifications per category (via reference/schemas/category_specs_map.json)
  - Optional weight handling (no hardcoded category min/max bounds; rejects only invalid <= 0 numeric values)
  - Rejection of vague unquantified terms in technical specifications
  - Minimum 2 documented safe HTTP(S) sourcing URLs across all source lists (anti-hallucination & security gate)

Usage:
  python scripts/validate_product_data.py --input "product-data/acme-phone.json"
  python scripts/validate_product_data.py --input "product-data/" --batch
  python scripts/validate_product_data.py --input "product-data/acme-phone.json" --strict
"""

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

PLACEHOLDER_VALUES = {
    "", "n/a", "na", "tbd", "todo", "???", "placeholder", "null", "undefined",
}
VALID_STATUSES = {"available", "discontinued", "upcoming", "limited"}
VALID_CONFIDENCE = {"high", "medium", "low"}
MIN_SOURCES = 2
MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB DoS guard
FORBIDDEN_THIRD_PARTY_DOMAINS = (
    "gsmarena.com",
    "lesnumeriques.com",
    "frandroid.com",
    "kimovil.com",
    "versus.com",
    "nanoreview.net",
)

VAGUE_TERMS = [
    "très bon", "rapide", "grande capacité", "haute définition", "performant",
    "excellent", "super", "incroyable", "very good", "high capacity",
    "amazing", "incredible", "unmatched", "revolutionary",
]

SCRIPT_DIR = Path(__file__).resolve().parent
SPECS_MAP_PATH = SCRIPT_DIR.parent / "reference" / "schemas" / "category_specs_map.json"


def load_specs_map() -> Dict[str, Any]:
    if not SPECS_MAP_PATH.exists():
        return {}
    return json.loads(SPECS_MAP_PATH.read_text(encoding="utf-8"))


def is_placeholder(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        v = value.strip()
        if v.lower() in PLACEHOLDER_VALUES:
            return True
        if v.startswith("{{") and v.endswith("}}"):
            return True
    return False


def is_valid_url(url: str) -> bool:
    """Strict safe HTTP/HTTPS URL validator (rejects javascript:, data:, backslashes, credentials, quotes, control chars)."""
    u = str(url or "").strip()
    if not u or any(ch in u for ch in ('"', "'", "<", ">", "\\", " ", "\t", "\r", "\n")):
        return False
    if any(ord(ch) < 32 for ch in u):
        return False
    try:
        parsed = urlparse(u)
    except ValueError:
        return False
    host = (parsed.hostname or "").lower()
    return (
        parsed.scheme.lower() in ("http", "https")
        and bool(host)
        and "." in host
        and parsed.username is None
        and parsed.password is None
    )


def validate_optional_weight_syntax(weight_val: Any) -> Optional[str]:
    """
    Weight is strictly optional with no hardcoded category min/max bounds.
    Supports simple numeric weights ('192 g', '0.192 kg', '2.1 lb') as well as
    composite multi-unit strings ('11 kg indoor / 28 kg outdoor').
    Rejects only negative or zero numeric weights (e.g. '-5 kg', '0 g').
    """
    raw = str(weight_val).replace("\xa0", " ").strip()
    if not raw or is_placeholder(raw):
        return None
    if raw.lower() in ("not specified", "not specified by manufacturer", "non communiqué", "non communiquée", "non applicable", "not applicable"):
        return None
    nums = re.findall(r"-?\d+(?:[.,]\d+)?", raw)
    if nums:
        for tok in nums:
            val = float(tok.replace(",", "."))
            if val <= 0:
                return f"Weight '{raw}' contains a non-positive value ({val}). Omit weight if unavailable."
    return None


class ProductDataValidator:
    def __init__(self, data: Dict[str, Any], filepath: Path, category_override: Optional[str] = None):
        self.data = data
        self.filepath = filepath
        self.category_override = category_override
        self.specs_map = load_specs_map()
        self.errors: List[Dict[str, str]] = []
        self.warnings: List[Dict[str, str]] = []

    def _err(self, code: str, msg: str) -> None:
        self.errors.append({"code": code, "message": msg, "severity": "FATAL"})

    def _warn(self, code: str, msg: str) -> None:
        self.warnings.append({"code": code, "message": msg, "severity": "WARNING"})

    def _effective_category(self) -> str:
        if self.category_override:
            return self.category_override
        ident = self.data.get("product_identity", {})
        cat = str(ident.get("category", "")).strip().lower()
        sub = str(ident.get("sub_category", "")).strip().lower()
        if (self.data.get("product_type") == "appliance" or cat == "appliance") and sub:
            comp = f"appliance_{sub}"
            if comp in self.specs_map:
                return comp
        return cat

    def validate_identity(self) -> None:
        ident = self.data.get("product_identity")
        if not isinstance(ident, dict):
            self._err("IDENTITY_MISSING_BLOCK", "Missing 'product_identity' object.")
            return
        for field in ("brand", "commercial_name", "category"):
            if is_placeholder(ident.get(field)):
                self._err("IDENTITY_MISSING", f"Missing or placeholder 'product_identity.{field}'.")
        status = str(ident.get("status", "")).strip().lower()
        if status and status not in VALID_STATUSES:
            self._warn("IDENTITY_STATUS", f"Unknown status '{status}' (expected one of {sorted(VALID_STATUSES)}).")

    def validate_model_numbers(self) -> None:
        mn = self.data.get("model_numbers", {})
        primary = str(mn.get("primary_sku") or self.data.get("sourcing", {}).get("official_sku") or "").strip()
        if is_placeholder(primary):
            self._err("MODEL_MISSING_SKU", "Missing verified 'model_numbers.primary_sku' (or 'sourcing.official_sku').")
            return
        if len(primary) < 3:
            self._warn("MODEL_SHORT_SKU", f"SKU '{primary}' looks unusually short.")

    def validate_paired_variants(self) -> None:
        paired = self.data.get("paired_variants")
        cat = self._effective_category()
        if paired is None:
            specs = self.data.get("key_specifications", {})
            colors = self.data.get("colors", {}).get("standard", [])
            if isinstance(specs.get("storage_options"), list) and len(specs["storage_options"]) > 1 and len(colors) > 1:
                self._warn("PAIRED_VARIANTS_RECOMMENDED", "Multi-storage & multi-color product should define 'paired_variants'.")
            return
        if not isinstance(paired, list) or len(paired) == 0:
            self._err("PAIRED_VARIANTS_EMPTY", "'paired_variants' must be a non-empty list when present.")
            return

        seen_skus = set()
        pv_colors = set()
        pv_storages = set()
        pv_rams = set()
        for i, pv in enumerate(paired):
            if not isinstance(pv, dict):
                self._err("PAIRED_VARIANTS_TYPE", f"paired_variants[{i}] must be an object.")
                continue
            color_val = pv.get("color") or pv.get("color_fr") or pv.get("color_en")
            if is_placeholder(color_val):
                self._err("PAIRED_VARIANTS_NO_COLOR", f"paired_variants[{i}] missing 'color'.")
            else:
                pv_colors.add(str(color_val).strip().lower())

            storage = pv.get("storage") or pv.get("rom")
            if storage and not is_placeholder(storage):
                pv_storages.add(str(storage).strip().lower())
            elif cat in ("smartphone", "tablet", "laptop"):
                self._err("PAIRED_VARIANTS_NO_STORAGE", f"paired_variants[{i}] missing 'storage'.")

            ram = pv.get("ram")
            if ram and not is_placeholder(ram):
                pv_rams.add(str(ram).strip().lower())

            price = pv.get("price")
            if is_placeholder(price):
                self._warn("PAIRED_VARIANTS_NO_PRICE", f"paired_variants[{i}] has no price set.")

            suffix = str(pv.get("sku_suffix", "")).strip()
            if suffix:
                suf_key = suffix.upper()
                if suf_key in seen_skus:
                    self._err("PAIRED_VARIANTS_DUP_SKU", f"Duplicate sku_suffix '{suffix}' in paired_variants (case-insensitive).")
                seen_skus.add(suf_key)

        woo = self.data.get("woocommerce_csv", {})
        if isinstance(woo, dict):
            sync_checks = [
                ("Attribute 1 value(s)", pv_colors, "PAIRED_VARIANTS_COLOR_MISMATCH", "colors"),
                ("Attribute 2 value(s)", pv_storages, "PAIRED_VARIANTS_STORAGE_MISMATCH", "storage values"),
                ("Attribute 3 value(s)", pv_rams, "PAIRED_VARIANTS_RAM_MISMATCH", "RAM values"),
            ]
            for attr_key, pv_set, code, label in sync_checks:
                if pv_set:
                    raw_attr = str(woo.get(attr_key, ""))
                    attr_set = {x.strip().lower() for x in re.split(r"[,|]", raw_attr) if x.strip()} if raw_attr else set()
                    orphans_in_attr = attr_set - pv_set
                    if orphans_in_attr:
                        self._warn(code, f"{attr_key} {label} missing from paired_variants: {sorted(orphans_in_attr)}")
                    missing_in_attr = pv_set - attr_set
                    if missing_in_attr:
                        self._warn(code, f"paired_variants {label} missing from {attr_key}: {sorted(missing_in_attr)}")

    def validate_specifications(self) -> None:
        specs = self.data.get("key_specifications")
        if not isinstance(specs, dict):
            self._err("SPECS_MISSING", "Missing 'key_specifications' object.")
            return

        cat = self._effective_category()
        if cat and cat in self.specs_map:
            for req_field in self.specs_map[cat].get("required", []):
                val = specs.get(req_field)
                if is_placeholder(val) or (isinstance(val, list) and len(val) == 0):
                    self._err("SPECS_REQUIRED_MISSING", f"Missing required specification for '{cat}': key_specifications.{req_field}")

        # Optional weight validation (no category min/max range; only rejects negative/zero values)
        weight_val = specs.get("weight") if specs.get("weight") is not None else specs.get("weight_kg")
        if weight_val is not None:
            w_err = validate_optional_weight_syntax(weight_val)
            if w_err:
                self._err("SPECS_INVALID_WEIGHT", w_err)

        for field, val in specs.items():
            if isinstance(val, str):
                low = val.lower()
                if any(vt in low for vt in VAGUE_TERMS) and not re.search(r"\d+", val):
                    self._err(
                        "SPECS_VAGUE_QUALIFIER",
                        f"key_specifications.{field} contains vague unquantified text ('{val}'). Replace with exact numeric value.",
                    )

    def validate_sources(self) -> None:
        source_blocks = [
            ("sources", self.data.get("sources") or []),
            ("sourcing.specs_sources", (self.data.get("sourcing") or {}).get("specs_sources") or []),
            (
                "long_description.full_specs.footer.sources",
                (((self.data.get("long_description") or {}).get("full_specs") or {}).get("footer") or {}).get("sources") or [],
            ),
            ("model_numbers.verification_sources", (self.data.get("model_numbers") or {}).get("verification_sources") or []),
        ]

        valid_urls = set()
        for block_name, src_list in source_blocks:
            if not isinstance(src_list, list):
                continue
            for idx, s in enumerate(src_list):
                if not isinstance(s, dict):
                    continue
                url = str(s.get("url", "")).strip()
                name = s.get("name")
                if url and not is_valid_url(url):
                    self._err("SOURCE_UNSAFE_URL", f"Invalid or unsafe URL in {block_name}[{idx}]: '{url}'. Only http(s) URLs are allowed.")
                elif url and any(dom in url.lower() for dom in FORBIDDEN_THIRD_PARTY_DOMAINS):
                    self._err("SOURCE_FORBIDDEN_DOMAIN", f"Forbidden third-party review/competitor domain in {block_name}[{idx}]: '{url}'.")
                elif not is_placeholder(name) and is_valid_url(url):
                    valid_urls.add(url)

        if len(valid_urls) < MIN_SOURCES:
            self._err(
                "SOURCES_INSUFFICIENT",
                f"Found {len(valid_urls)} unique valid source URL(s); at least {MIN_SOURCES} real http(s) URLs are required.",
            )

    def validate_metadata(self) -> None:
        meta = self.data.get("generation_metadata", {})
        if isinstance(meta, dict):
            gen_date = str(meta.get("generated_date", "")).strip()
            if gen_date and not is_placeholder(gen_date):
                try:
                    datetime.strptime(gen_date, "%Y-%m-%d")
                except ValueError:
                    self._warn("META_BAD_DATE", f"Invalid generated_date '{gen_date}' (expected YYYY-MM-DD).")
            conf = str(meta.get("confidence_level", "")).strip().lower()
            if conf and conf not in VALID_CONFIDENCE:
                self._warn("META_BAD_CONFIDENCE", f"Unknown confidence_level '{conf}'.")

    def run_all(self) -> Dict[str, Any]:
        self.validate_metadata()
        self.validate_identity()
        self.validate_model_numbers()
        self.validate_paired_variants()
        self.validate_specifications()
        self.validate_sources()
        return {
            "file": str(self.filepath),
            "product": (self.data.get("product_identity") or {}).get("commercial_name", self.filepath.stem),
            "sku": (self.data.get("model_numbers") or {}).get("primary_sku", "N/A"),
            "errors": self.errors,
            "warnings": self.warnings,
            "is_valid": len(self.errors) == 0,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate factual product data & schema completeness (V4.4).")
    parser.add_argument("--input", "-i", required=True, help="Path to a JSON file or directory (with --batch).")
    parser.add_argument("--batch", "-b", action="store_true", help="Validate all *.json files recursively in directory.")
    parser.add_argument("--category", "-c", default=None, help="Override product category.")
    parser.add_argument("--strict", "-s", action="store_true", help="Treat warnings as fatal errors.")
    parser.add_argument("--json-report", "-j", default=None, help="Optional path to write JSON report.")
    args = parser.parse_args()

    inp = Path(args.input)
    if not inp.exists():
        print(f"[ERROR] Path not found: {inp}")
        sys.exit(2)

    files: List[Path] = []
    if inp.is_file():
        files = [inp]
    elif inp.is_dir():
        if not args.batch:
            print(f"[ERROR] '{inp}' is a directory. Use --batch to validate all JSON files.")
            sys.exit(2)
        files = sorted(p for p in inp.rglob("*.json") if not p.name.startswith("hyp_"))
    if not files:
        print("[ERROR] No JSON files found.")
        sys.exit(1)

    results = []
    for fp in files:
        try:
            if fp.stat().st_size > MAX_FILE_BYTES:
                raise ValueError(f"File exceeds maximum allowed size ({MAX_FILE_BYTES} bytes).")
            data = json.loads(fp.read_text(encoding="utf-8"))
        except Exception as exc:
            results.append({
                "file": str(fp),
                "product": "PARSE_ERROR",
                "sku": "N/A",
                "errors": [{"code": "JSON_PARSE", "message": str(exc), "severity": "FATAL"}],
                "warnings": [],
                "is_valid": False,
            })
            print(f"[FAIL] PARSE_ERROR — {fp}\n    [ERR]  [JSON_PARSE] {exc}")
            continue

        res = ProductDataValidator(data, fp, args.category).run_all()
        if args.strict and res["warnings"]:
            res["errors"].extend(res["warnings"])
            res["warnings"] = []
            res["is_valid"] = len(res["errors"]) == 0
        results.append(res)

        status = "[PASS]" if res["is_valid"] else "[FAIL]"
        print(f"{status} {res['product']} (SKU: {res['sku']}) — {fp}")
        for e in res["errors"]:
            print(f"    [ERR]  [{e['code']}] {e['message']}")
        for w in res["warnings"]:
            print(f"    [WARN] [{w['code']}] {w['message']}")

    if args.json_report:
        report_target = Path(args.json_report)
        report_target.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=str(report_target.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fw:
                json.dump(results, fw, ensure_ascii=False, indent=2)
            os.replace(tmp_name, report_target)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise

    passed = sum(1 for r in results if r["is_valid"])
    print(f"\nSUMMARY: {passed}/{len(results)} valid")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
