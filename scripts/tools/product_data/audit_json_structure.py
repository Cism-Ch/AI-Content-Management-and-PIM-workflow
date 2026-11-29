#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_json_structure.py — Structural audit for Parent Product JSON files (V4 standard).

Validates:
  1. Valid UTF-8 JSON syntax
  2. Schema version ("4.0" or "3.4")
  3. long_description completeness:
     - h1, intro_paragraph, experience_box (4 items), sections (3 H2 x 2 paragraphs)
     - full_specs / full_specs_table nested INSIDE long_description and positioned BEFORE cta
     - Non-empty specifications disclaimer inside footer
     - CTA block with top_link ("#"), top_label, store_link (or boutiques_link), store_label (or boutiques_label)
  4. short_description completeness (teaser + features)
  5. woocommerce_csv attribute ordering and enriched tags (8-14 tags, optional --required-tags)
  6. paired_variants consistency (no duplicate sku_suffix, color alignment with Attribute 1)
  7. Zero third-party review/competitor links inside customer-facing descriptions

Usage:
  python scripts/audit_json_structure.py --dir "product-data/"
  python scripts/audit_json_structure.py --files "product-data/acme-phone.json"
  python scripts/audit_json_structure.py --files "product-data/acme-phone.json" --required-tags "AcmeStore,Paris"
"""

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlparse

MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB DoS guard


def _is_safe_http_url(url: str) -> bool:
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


def _atomic_write_json(filepath: str, data: Dict[str, Any]) -> None:
    target = Path(filepath)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fw:
            json.dump(data, fw, ensure_ascii=False, indent=2)
        os.replace(tmp_name, target)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

DEFAULT_DISCLAIMER_EN = (
    "Specifications Disclaimer: Technical specifications and product visuals are provided for informational "
    "purposes based on official manufacturer documentation. Minor variations may occur depending on production "
    "batches and regional models. Please verify your selected configuration before completing your order."
)

DEFAULT_DISCLAIMER_FR = (
    "Avis de non-responsabilité (Spécifications) : Les caractéristiques techniques et les images de l'appareil "
    "sont fournies à titre purement indicatif et proviennent des données officielles des constructeurs et autres sources. "
    "Des variations peuvent survenir selon les lots de fabrication et les régions d'importation. "
    "Nous vous invitons à vérifier scrupuleusement la configuration exacte que vous avez sélectionnée dans vos "
    "options d'achat avant de valider définitivement votre commande."
)

FORBIDDEN_THIRD_PARTY_DOMAINS = [
    "gsmarena.com",
    "lesnumeriques.com",
    "frandroid.com",
    "kimovil.com",
    "versus.com",
    "nanoreview.net",
]

NO_MEMORY_CATEGORIES = [
    "audio", "wearable", "smartwatch", "watch", "montre",
    "ecouteur", "earbud", "headphone", "speaker", "enceinte",
    "accessory", "accessoire", "peripheral", "peripherique",
    "printer", "imprimante", "appliance",
]


def _has_disclaimer_keyword(text: str) -> bool:
    low = text.lower()
    return any(
        kw in low
        for kw in [
            "disclaimer",
            "non-responsabilité",
            "non-responsabilite",
            "indicatif",
            "informational purposes",
            "specifications may vary",
        ]
    )


def audit_file(
    filepath: str,
    required_tags: List[str] | None = None,
    fix_disclaimer: bool = False,
    min_sections: int = 2,
    max_sections: int = 6,
    min_paras: int = 1,
    max_paras: int = 3,
    require_cta: bool = False,
) -> Dict[str, Any]:
    rel_path = os.path.relpath(filepath)
    issues: List[str] = []
    warnings: List[str] = []
    disclaimer_status = "UNKNOWN"
    required_tags = required_tags or []

    # 1. JSON syntax & file size guard
    try:
        if os.path.getsize(filepath) > MAX_FILE_BYTES:
            raise ValueError(f"File exceeds maximum allowed size ({MAX_FILE_BYTES} bytes).")
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as exc:
        return {
            "file": rel_path,
            "status": "FATAL",
            "errors": [f"JSON parse/read error: {exc}"],
            "warnings": [],
            "disclaimer_status": "UNKNOWN",
        }

    # 2. Schema version
    version = str(data.get("template_version") or data.get("schema_version") or "").strip()
    if not version:
        issues.append("Missing schema version ('template_version' or 'schema_version').")
    elif version not in ("4.4", "4.3", "4.2", "4.1", "4.0", "3.4"):
        issues.append(f"Unsupported version '{version}' (expected '4.4', '4.3', '4.2', '4.1', '4.0', or '3.4').")

    # 2b. Optional generation_metadata workflow keys validation
    gm = data.get("generation_metadata") or {}
    if isinstance(gm, dict):
        if "default_stock" in gm and str(gm.get("default_stock", "")).strip():
            ds_val = str(gm["default_stock"]).strip()
            if not ds_val.isdigit():
                issues.append(f"'generation_metadata.default_stock' must be a non-negative integer string (found '{ds_val}').")
        if "sku_nomenclature" in gm and not isinstance(gm.get("sku_nomenclature"), str):
            issues.append("'generation_metadata.sku_nomenclature' must be a string.")
        if "enable_extra_attributes" in gm and not isinstance(gm.get("enable_extra_attributes"), bool):
            issues.append("'generation_metadata.enable_extra_attributes' must be a boolean.")

    # 2c. Optional adaptive editorial_formula validation
    expected_sections: int | None = None
    expected_paras: int | None = None
    ef = gm.get("editorial_formula") if isinstance(gm, dict) else None
    if ef is not None:
        if not isinstance(ef, dict):
            issues.append("'generation_metadata.editorial_formula' must be an object.")
        else:
            preset = str(ef.get("preset", "")).strip().lower()
            if preset not in ("compact", "standard", "longform", "custom"):
                issues.append(f"Invalid editorial_formula.preset '{preset}' (expected compact|standard|longform|custom).")
            w_min = ef.get("target_words_min")
            w_max = ef.get("target_words_max")
            if not isinstance(w_min, int) or not isinstance(w_max, int) or w_min <= 0 or w_min >= w_max:
                issues.append("editorial_formula requires valid integers 'target_words_min' < 'target_words_max'.")
            if isinstance(ef.get("sections_count"), int):
                expected_sections = ef["sections_count"]
                if not (min_sections <= expected_sections <= max_sections):
                    issues.append(
                        f"editorial_formula.sections_count ({expected_sections}) out of allowed range [{min_sections}..{max_sections}]."
                    )
            if isinstance(ef.get("paragraphs_per_section"), int):
                expected_paras = ef["paragraphs_per_section"]
                if not (min_paras <= expected_paras <= max_paras):
                    issues.append(
                        f"editorial_formula.paragraphs_per_section ({expected_paras}) out of allowed range [{min_paras}..{max_paras}]."
                    )

    # 3. long_description
    long_desc = data.get("long_description")
    if not isinstance(long_desc, dict):
        issues.append("Missing or invalid 'long_description' object.")
    else:
        h1 = long_desc.get("h1") or long_desc.get("title")
        if not h1 or not isinstance(h1, str) or not h1.strip():
            issues.append("Missing 'long_description.h1'.")

        intro = long_desc.get("intro_paragraph")
        if not isinstance(intro, str) or len(intro.strip()) < 20:
            issues.append("Missing or too short 'long_description.intro_paragraph'.")

        exp_box = long_desc.get("experience_box")
        if not isinstance(exp_box, dict):
            issues.append("Missing or invalid 'long_description.experience_box'.")
        else:
            items = exp_box.get("items", [])
            if not isinstance(items, list) or len(items) != 4:
                issues.append(
                    f"'experience_box.items' must contain exactly 4 items "
                    f"(found {len(items) if isinstance(items, list) else 0})."
                )
            else:
                for idx, itm in enumerate(items):
                    benefit = itm.get("benefice") or itm.get("benefit") if isinstance(itm, dict) else None
                    if not isinstance(itm, dict) or not itm.get("feature") or not benefit:
                        issues.append(f"'experience_box.items[{idx}]' must have non-empty 'feature' and 'benefice'/'benefit'.")

        sections = long_desc.get("sections")
        if not isinstance(sections, list) or not (min_sections <= len(sections) <= max_sections):
            issues.append(
                f"'long_description.sections' must contain between {min_sections} and {max_sections} H2 sections "
                f"(found {len(sections) if isinstance(sections, list) else 0})."
            )
        else:
            if expected_sections is not None and len(sections) != expected_sections:
                issues.append(
                    f"Section count mismatch: found {len(sections)} H2 sections, "
                    f"but editorial_formula.sections_count declares {expected_sections}."
                )
            for s_idx, sec in enumerate(sections, 1):
                if not isinstance(sec, dict):
                    issues.append(f"Section {s_idx} must be an object.")
                    continue
                if "title" in sec and "h2_title" not in sec:
                    issues.append(f"Section {s_idx} uses 'title' instead of 'h2_title'.")
                elif not sec.get("h2_title"):
                    issues.append(f"Section {s_idx} missing 'h2_title'.")
                paras = sec.get("paragraphs")
                if not isinstance(paras, list) or not (min_paras <= len(paras) <= max_paras):
                    issues.append(
                        f"Section {s_idx} must contain between {min_paras} and {max_paras} paragraphs "
                        f"(found {len(paras) if isinstance(paras, list) else 0})."
                    )
                else:
                    if expected_paras is not None and len(paras) != expected_paras:
                        issues.append(
                            f"Section {s_idx} has {len(paras)} paragraph(s), "
                            f"but editorial_formula.paragraphs_per_section declares {expected_paras}."
                        )
                    for p_idx, para in enumerate(paras, 1):
                        if not isinstance(para, str) or len(para.strip()) < 20:
                            issues.append(f"Section {s_idx} paragraph {p_idx} is missing or too short.")

        # full_specs / full_specs_table must be inside long_description and BEFORE cta
        has_specs = bool(long_desc.get("full_specs") or long_desc.get("full_specs_table"))
        if not has_specs:
            if "full_specs" in data or "full_specs_table" in data:
                issues.append("'full_specs' placed at root instead of inside 'long_description'.")
            else:
                issues.append("Missing 'full_specs' / 'full_specs_table' inside 'long_description'.")
        else:
            ld_keys = list(long_desc.keys())
            specs_key = "full_specs" if "full_specs" in ld_keys else "full_specs_table"
            if "cta" in ld_keys and ld_keys.index(specs_key) > ld_keys.index("cta"):
                issues.append(f"'{specs_key}' must be positioned BEFORE 'cta' in 'long_description'.")

            fs = long_desc.get("full_specs")
            if isinstance(fs, dict):
                footer = fs.get("footer")
                if not isinstance(footer, dict) or not str(footer.get("disclaimer", "")).strip():
                    disclaimer_status = "MISSING"
                    if fix_disclaimer:
                        lang = str(data.get("generation_metadata", {}).get("language", "en")).lower()
                        fs.setdefault("footer", {})["disclaimer"] = (
                            DEFAULT_DISCLAIMER_FR if lang.startswith("fr") else DEFAULT_DISCLAIMER_EN
                        )
                        _atomic_write_json(filepath, data)
                        disclaimer_status = "FIXED"
                    else:
                        issues.append("Missing non-empty 'disclaimer' in 'long_description.full_specs.footer'.")
                else:
                    disc_val = str(footer.get("disclaimer", "")).strip()
                    if _has_disclaimer_keyword(disc_val):
                        disclaimer_status = "OK"
                    else:
                        disclaimer_status = "INVALID"
                        issues.append("Disclaimer text in 'full_specs.footer' does not include a standard specification notice.")

        # Optional CTA block (validated if present or if --require-cta is set)
        cta = long_desc.get("cta")
        if cta is None:
            if require_cta:
                issues.append("Missing 'long_description.cta' object (--require-cta enabled).")
        elif not isinstance(cta, dict):
            issues.append("Invalid 'long_description.cta' object (must be a dict).")
        else:
            top_link = str(cta.get("top_link", "")).strip()
            top_label = str(cta.get("top_label", "")).strip()
            store_link = str(cta.get("store_link") or cta.get("boutiques_link") or "").strip()
            store_label = str(cta.get("store_label") or cta.get("boutiques_label") or "").strip()

            if top_link != "#":
                issues.append(f"CTA 'top_link' must be '#' (found '{top_link}').")
            if not top_label:
                issues.append("CTA 'top_label' must not be empty.")
            if not store_link or (not _is_safe_http_url(store_link) and not re.fullmatch(r"\{\{[A-Z0-9_]+\}\}", store_link)):
                issues.append(f"CTA 'store_link'/'boutiques_link' must be a valid safe http(s) URL (found '{store_link}').")
            if not store_label:
                issues.append("CTA 'store_label'/'boutiques_label' must not be empty.")

    # 4. short_description
    short_desc = data.get("short_description")
    if not isinstance(short_desc, dict):
        issues.append("Missing or invalid 'short_description' object.")
    else:
        if not short_desc.get("teaser") and not short_desc.get("synthesis_paragraph"):
            warnings.append("Missing 'teaser' in 'short_description'.")
        feats = short_desc.get("features") or short_desc.get("top_features_detailed") or []
        if not isinstance(feats, list) or len(feats) < 3:
            warnings.append("Expected 3-4 features in 'short_description.features'.")

    # 5. woocommerce_csv
    woo = data.get("woocommerce_csv")
    prod_ident = data.get("product_identity", {})
    cat_blob = " ".join(
        str(x).lower()
        for x in [
            data.get("product_type", ""),
            data.get("template_group", ""),
            prod_ident.get("category", ""),
            prod_ident.get("sub_category", ""),
        ]
    )
    skip_memory_attrs = any(tok in cat_blob for tok in NO_MEMORY_CATEGORIES)

    if not isinstance(woo, dict):
        issues.append("Missing or invalid 'woocommerce_csv' object.")
    else:
        a1 = woo.get("Attribute 1 name", "")
        a2 = woo.get("Attribute 2 name", "")
        a3 = woo.get("Attribute 3 name", "")
        a4 = woo.get("Attribute 4 name", "")
        a5 = woo.get("Attribute 5 name", "")

        if a1 not in ("Color", "Couleur"):
            issues.append(f"Attribute 1 name must be 'Color' or 'Couleur' (found '{a1}').")

        if not skip_memory_attrs:
            if a2 not in ("Storage", "Stockage"):
                issues.append(f"Attribute 2 name must be 'Storage' or 'Stockage' (found '{a2}').")
            if a3 != "RAM":
                issues.append(f"Attribute 3 name must be 'RAM' (found '{a3}').")
        else:
            if a2 and a2 not in ("Storage", "Stockage"):
                issues.append(f"Attribute 2 name invalid: '{a2}'.")
            if a3 and a3 != "RAM":
                issues.append(f"Attribute 3 name invalid: '{a3}'.")

        # Attribute 4 is disabled by default; Attribute 5 is removed from defaults.
        # Any user-requested extra attribute (Attribute 4+) is permitted cleanly.
        if a4 in ("Weight", "Poids"):
            w_val = str(woo.get("Attribute 4 value(s)", "")).strip()
            if w_val.lower() in ("n/a", "na", "tbd", "todo", "null", "none"):
                warnings.append(f"Placeholder weight '{w_val}' in Attribute 4 — omit Attribute 4 when weight is unavailable.")

        tags_val = str(woo.get("Tags", "")).strip()
        if not tags_val:
            issues.append("Missing or empty 'woocommerce_csv.Tags'.")
        else:
            tags_list = [t.strip() for t in tags_val.split(",") if t.strip()]
            if len(tags_list) < 8:
                warnings.append(f"Only {len(tags_list)} tags found (recommended: 10-14 enriched tags).")
            elif len(tags_list) > 14:
                warnings.append(f"{len(tags_list)} tags found (recommended maximum: 14).")
            tags_lower = {t.lower() for t in tags_list}
            for req in required_tags:
                if req.lower() not in tags_lower:
                    issues.append(f"Missing required tag '{req}' in 'woocommerce_csv.Tags'.")

    # 6. paired_variants
    pv_list = data.get("paired_variants")
    if pv_list is None:
        if not skip_memory_attrs:
            warnings.append("Root 'paired_variants' array missing (recommended to prevent blind Cartesian expansion).")
    elif not isinstance(pv_list, list) or len(pv_list) == 0:
        if not skip_memory_attrs:
            warnings.append("'paired_variants' is empty.")
    else:
        seen_suffixes = set()
        for idx, pv in enumerate(pv_list):
            if not isinstance(pv, dict):
                issues.append(f"paired_variants[{idx}] must be an object.")
                continue
            color_val = pv.get("color") or pv.get("color_fr") or pv.get("color_en")
            if not color_val:
                issues.append(f"paired_variants[{idx}] missing 'color' (or 'color_fr').")
            suf = str(pv.get("sku_suffix", "")).strip()
            if suf:
                suf_key = suf.upper()
                if suf_key in seen_suffixes:
                    issues.append(f"Duplicate 'sku_suffix' in paired_variants (case-insensitive): '{suf}'.")
                seen_suffixes.add(suf_key)

    # 7. Zero competitor/review links inside customer-facing descriptions & source blocks
    for block_name in ("long_description", "short_description", "sources", "sourcing"):
        if block_name in data:
            serialized = json.dumps(data[block_name], ensure_ascii=False).lower()
            for domain in FORBIDDEN_THIRD_PARTY_DOMAINS:
                if domain in serialized:
                    issues.append(f"Forbidden third-party link '{domain}' detected in '{block_name}'.")

    return {
        "file": rel_path,
        "status": "PASS" if not issues else "FAIL",
        "errors": issues,
        "warnings": warnings,
        "disclaimer_status": disclaimer_status,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Structural QA audit for V4 Parent Product JSON files.")
    parser.add_argument("--dir", default="", help="Directory to audit recursively.")
    parser.add_argument("--files", nargs="+", help="Explicit list of JSON files to audit.")
    parser.add_argument("--required-tags", default="", help="Comma-separated list of mandatory WooCommerce tags.")
    parser.add_argument("--min-sections", type=int, default=2, help="Minimum allowed H2 sections (default: 2).")
    parser.add_argument("--max-sections", type=int, default=6, help="Maximum allowed H2 sections (default: 6).")
    parser.add_argument("--min-paras", type=int, default=1, help="Minimum paragraphs per section (default: 1).")
    parser.add_argument("--max-paras", type=int, default=3, help="Maximum paragraphs per section (default: 3).")
    parser.add_argument("--require-cta", action="store_true", help="Require 'long_description.cta' block (optional by default).")
    parser.add_argument("--fix-disclaimer", action="store_true", help="Auto-insert default disclaimer if missing.")
    args = parser.parse_args()

    req_tags = [t.strip() for t in args.required_tags.split(",") if t.strip()]
    targets: List[str] = []

    if args.files:
        targets = [f for f in args.files if os.path.isfile(f)]
    elif args.dir:
        if not os.path.isdir(args.dir):
            print(f"[ERROR] Directory not found: {args.dir}")
            sys.exit(1)
        for root, _, files in os.walk(args.dir):
            for f in sorted(files):
                if f.endswith(".json") and not f.startswith("hyp_"):
                    targets.append(os.path.join(root, f))
    else:
        print("[ERROR] Provide --dir or --files.")
        sys.exit(1)

    if not targets:
        print("[ERROR] No JSON files found to audit.")
        sys.exit(1)

    print("=" * 70)
    print(f"  JSON STRUCTURE AUDIT (V4) — {len(targets)} file(s)")
    print("=" * 70)

    pass_count = 0
    fail_count = 0
    for idx, fp in enumerate(targets, 1):
        res = audit_file(
            fp,
            required_tags=req_tags,
            fix_disclaimer=args.fix_disclaimer,
            min_sections=args.min_sections,
            max_sections=args.max_sections,
            min_paras=args.min_paras,
            max_paras=args.max_paras,
            require_cta=args.require_cta,
        )
        if res["status"] == "PASS":
            pass_count += 1
            warn_s = f" ({len(res['warnings'])} warning(s))" if res["warnings"] else ""
            print(f"[{idx:03d}/{len(targets)}] [PASS] {res['file']}{warn_s}")
            for w in res["warnings"]:
                print(f"      [WARN] {w}")
        else:
            fail_count += 1
            print(f"[{idx:03d}/{len(targets)}] [FAIL] {res['file']}")
            for e in res["errors"]:
                print(f"      [ERR]  {e}")
            for w in res["warnings"]:
                print(f"      [WARN] {w}")

    print("-" * 70)
    print(f"  TOTAL: {len(targets)} | PASS: {pass_count} | FAIL: {fail_count}")
    print("=" * 70)
    sys.exit(0 if fail_count == 0 else 1)


if __name__ == "__main__":
    main()
