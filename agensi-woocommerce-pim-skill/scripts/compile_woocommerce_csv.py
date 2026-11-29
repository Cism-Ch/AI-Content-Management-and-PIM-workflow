#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
compile_woocommerce_csv.py — Generic WooCommerce Parent-Child CSV Compiler (V4.4).

Reads one or more QA-validated Parent Product JSON files, compiles their LONG + SHORT HTML
(via build_product_pack.py), and exports a clean WooCommerce import CSV containing:
  - 1 Parent row (Type=variable) with full HTML descriptions, aggregated attribute values, tags, and categories
  - N Child rows (Type=variation) generated strictly from `paired_variants` (zero blind Cartesian expansion),
    linked to the parent via the `Parent` column with deterministic unique SKUs, individual prices, and stock.
  - Or 1 Simple row (Type=simple) if `paired_variants` is absent or has Type=simple (Attributes 1-3 by default; Attribute 4+ opt-in via --enable-extra-attributes).

Security & Reliability (V4.4):
  - CSV Formula Injection (CWE-1236) neutralization on all non-HTML cells
  - Collision-safe, path-traversal-safe pack slug resolution across nested brand directories
  - Optional weight handling (never auto-forces Attribute 4 = Weight if omitted in JSON)
  - Locale-aware price parsing (handles '499,99', '1 299.50', '550000')
  - Explicit error if --taxonomy-csv path does not exist
  - Guarantees 100% unique SKUs across the exported catalog

Usage:
  python scripts/compile_woocommerce_csv.py --input "product-data/" --outdir "out/catalog" --output-csv "out/catalog/woocommerce-import.csv"
"""

import argparse
import csv
import json
import os
import re
import sys
import tempfile
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import build_product_pack as bpp  # noqa: E402
import theme_registry  # noqa: E402

MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB DoS guard
HTML_CSV_COLUMNS = {"Short description", "Description"}
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

WOOCOMMERCE_HEADERS = [
    "ID", "Type", "SKU", "Name", "Published",
    "Visibility in catalog", "Short description", "Description",
    "In stock?", "Stock", "Regular price", "Categories", "Tags", "Parent",
    "Attribute 1 name", "Attribute 1 value(s)", "Attribute 1 default", "Attribute 1 visible", "Attribute 1 global",
    "Attribute 2 name", "Attribute 2 value(s)", "Attribute 2 default", "Attribute 2 visible", "Attribute 2 global",
    "Attribute 3 name", "Attribute 3 value(s)", "Attribute 3 default", "Attribute 3 visible", "Attribute 3 global",
]


def build_woocommerce_headers(extra_attr_indices: List[int]) -> List[str]:
    headers = list(WOOCOMMERCE_HEADERS)
    for idx in sorted(set(i for i in extra_attr_indices if i >= 4)):
        headers.extend([
            f"Attribute {idx} name",
            f"Attribute {idx} value(s)",
            f"Attribute {idx} default",
            f"Attribute {idx} visible",
            f"Attribute {idx} global",
        ])
    return headers


def ascii_token(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", str(text).strip())
    ascii_only = nfkd.encode("ASCII", "ignore").decode("ASCII")
    cleaned = re.sub(r"[^A-Za-z0-9]+", "-", ascii_only).strip("-")
    return cleaned.upper()


def slugify(text: str) -> str:
    return ascii_token(text).lower()


def resolve_pack_slugs(json_files: List[Path]) -> Dict[Path, str]:
    """
    Assign deterministic, non-empty, collision-free, path-traversal-safe slugs for all input JSONs.
    If two files in different folders share the same stem (e.g., brand-a/pro.json & brand-b/pro.json),
    disambiguate with '<parent>-<stem>' (or numeric suffix if still colliding).
    """
    raw_counts: Dict[str, int] = {}
    base_slugs: Dict[Path, str] = {}
    for idx, jf in enumerate(json_files, 1):
        s = slugify(jf.stem) or f"product-{idx}"
        base_slugs[jf] = s
        raw_counts[s] = raw_counts.get(s, 0) + 1

    used: Set[str] = set()
    resolved: Dict[Path, str] = {}
    for idx, jf in enumerate(json_files, 1):
        base = base_slugs[jf]
        if raw_counts[base] > 1:
            parent_tok = slugify(jf.parent.name)
            candidate = f"{parent_tok}-{base}" if parent_tok else f"{base}-{idx}"
        else:
            candidate = base
        final_slug = candidate
        n = 2
        while final_slug in used:
            final_slug = f"{candidate}-{n}"
            n += 1
        final_slug = bpp.validate_safe_slug(final_slug)
        used.add(final_slug)
        resolved[jf] = final_slug
    return resolved


def sanitize_csv_cell(value: Any, column: str = "") -> str:
    """Neutralize CSV/Excel DDE formula injection (CWE-1236) on non-HTML fields."""
    s = str(value if value is not None else "")
    if not s or column in HTML_CSV_COLUMNS:
        return s
    stripped = s.lstrip(" ")
    if stripped and stripped[0] in FORMULA_PREFIXES:
        return "'" + s
    return s


def sanitize_csv_row(row: Dict[str, str]) -> Dict[str, str]:
    return {k: sanitize_csv_cell(v, column=k) for k, v in row.items()}


def parse_price(raw_price: Any) -> str:
    """Parse decimal prices cleanly across EN/FR formats ('499,99' -> '499.99', '1 299.50' -> '1299.50', '550000' -> '550000')."""
    s = str(raw_price or "").replace("\xa0", "").replace(" ", "").strip()
    if not s:
        return ""
    s = re.sub(r"[^\d.,]", "", s)
    if not s:
        return ""
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        parts = s.split(",")
        if len(parts) == 2 and len(parts[1]) in (1, 2):
            s = f"{parts[0]}.{parts[1]}"
        else:
            s = "".join(parts)
    elif s.count(".") > 1:
        parts = s.split(".")
        if len(parts[-1]) in (1, 2):
            s = "".join(parts[:-1]) + "." + parts[-1]
        else:
            s = "".join(parts)
    return s


def load_taxonomy_set(taxonomy_csv: Path) -> Set[str]:
    if taxonomy_csv.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"Taxonomy CSV exceeds maximum allowed size ({MAX_FILE_BYTES} bytes): {taxonomy_csv}")
    valid_paths: Set[str] = set()
    with open(taxonomy_csv, "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        for row in reader:
            for cell in row:
                val = cell.strip()
                if val and val.lower() not in ("category", "categories", "catégorie", "catégories", "name", "nom"):
                    valid_paths.add(val)
    return valid_paths


def dedupe_preserve(items: List[str]) -> List[str]:
    seen = set()
    out = []
    for x in items:
        s = str(x).strip()
        if s and s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
    return out


def normalize_tags(raw_tags: str, max_tags: int = 14) -> str:
    tags = dedupe_preserve([t.strip() for t in str(raw_tags).split(",") if t.strip()])
    return ", ".join(tags[:max_tags])


def compile_product_rows(
    json_path: Path,
    outdir: Path,
    store_name: str,
    store_url: str,
    cta_label: str,
    taxonomy_set: Set[str],
    taxonomy_warnings: List[str],
    with_cta: Optional[bool] = None,
    theme: Optional[str] = None,
    accent_color: Optional[str] = None,
    pack_slug: Optional[str] = None,
    default_stock: Optional[str] = None,
    enable_extra_attributes: Optional[bool] = None,
    cfg_default_stock: str = "10",
    cfg_enable_extra_attributes: bool = False,
) -> List[Dict[str, str]]:
    if json_path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"JSON file exceeds max allowed size ({MAX_FILE_BYTES} bytes): {json_path}")
    data = json.loads(json_path.read_text(encoding="utf-8"))
    group = bpp.detect_group(data)
    _, _, full_model = bpp.extract_brand_model(data)
    slug = bpp.validate_safe_slug(pack_slug or slugify(json_path.stem) or "product")

    # Compile HTML files (long + short only) with containment check
    outdir_resolved = outdir.resolve()
    prod_out = (outdir_resolved / slug).resolve()
    if outdir_resolved not in prod_out.parents:
        raise ValueError(f"Unsafe pack output directory escapes outdir: {prod_out}")
    prod_out.mkdir(parents=True, exist_ok=True)

    short_html = bpp.build_short_html(data, store_name=store_name)
    long_html = bpp.build_long_html(
        data,
        store_name=store_name,
        store_url=store_url,
        cta_label=cta_label,
        with_cta=with_cta,
        theme=theme,
        accent_color=accent_color,
    )
    bpp.atomic_write_text(prod_out / f"short-{slug}.html", short_html, encoding="utf-8")
    bpp.atomic_write_text(prod_out / f"long-{slug}.html", long_html, encoding="utf-8")

    woo = dict(data.get("woocommerce_csv", {}))
    parent_sku = str(
        woo.get("SKU")
        or data.get("model_numbers", {}).get("primary_sku")
        or data.get("sourcing", {}).get("official_sku")
        or ascii_token(full_model)
    ).strip().upper()
    parent_name = str(woo.get("Name") or full_model).strip()
    categories = str(woo.get("Categories", "")).strip()

    if taxonomy_set and categories:
        for cat_entry in [c.strip() for c in categories.split(",") if c.strip()]:
            if cat_entry not in taxonomy_set:
                taxonomy_warnings.append(f"[{parent_sku}] Category '{cat_entry}' not found in taxonomy CSV.")

    # Attributes 1-3 are active by default; Attribute 4+ are disabled unless explicitly enabled
    # Priority: CLI > generation_metadata > theme_config.json > False / "10"
    gen_meta = data.get("generation_metadata") or {}
    if enable_extra_attributes is not None:
        eff_extra = bool(enable_extra_attributes)
    elif "enable_extra_attributes" in gen_meta:
        eff_extra = bool(gen_meta.get("enable_extra_attributes"))
    else:
        eff_extra = bool(cfg_enable_extra_attributes)

    a1_name = str(woo.get("Attribute 1 name") or "Color").strip()
    a2_name = str(woo.get("Attribute 2 name") or "").strip()
    a3_name = str(woo.get("Attribute 3 name") or "").strip()

    extra_attrs: Dict[int, Dict[str, str]] = {}
    if eff_extra:
        for k in list(woo.keys()):
            m = re.match(r"^Attribute\s+(\d+)\s+name$", str(k).strip())
            if not m:
                continue
            idx = int(m.group(1))
            if idx < 4:
                continue
            attr_name = str(woo.get(f"Attribute {idx} name") or "").strip()
            attr_raw = str(woo.get(f"Attribute {idx} value(s)", "")).replace("|", ",").strip()
            if attr_name in ("Weight", "Poids"):
                weight_source = (
                    attr_raw
                    or str(data.get("key_specifications", {}).get("weight") or "").strip()
                    or str(data.get("key_specifications", {}).get("weight_kg") or "").strip()
                )
                normalized_kg = bpp.convert_weight_to_kg(weight_source, group=group) if weight_source else ""
                attr_val = normalized_kg or ("" if weight_source.lower() in ("n/a", "na", "tbd", "none", "null") else weight_source)
            else:
                attr_val = attr_raw
            if attr_name and attr_val:
                attr_def = str(woo.get(f"Attribute {idx} default") or attr_val.split(",")[0].strip()).strip()
                extra_attrs[idx] = {
                    "name": attr_name,
                    "val": attr_val,
                    "default": attr_def,
                }

    def _apply_extra_attrs(row: Dict[str, str], include_default: bool = True) -> None:
        for idx, info in sorted(extra_attrs.items()):
            row[f"Attribute {idx} name"] = info["name"]
            row[f"Attribute {idx} value(s)"] = info["val"]
            if include_default:
                row[f"Attribute {idx} default"] = info["default"]
            row[f"Attribute {idx} visible"] = "1"
            row[f"Attribute {idx} global"] = "1"

    raw_meta_stock = str(gen_meta.get("default_stock") or "").strip()
    if default_stock not in (None, ""):
        eff_default_stock = str(default_stock).strip()
    elif raw_meta_stock and not raw_meta_stock.startswith("{{"):
        eff_default_stock = raw_meta_stock
    else:
        eff_default_stock = str(cfg_default_stock or "10").strip() or "10"
    paired = data.get("paired_variants") or []
    is_variable = len(paired) > 0 and str(woo.get("Type", "variable")).strip().lower() != "simple"

    rows: List[Dict[str, str]] = []

    if is_variable:
        colors = dedupe_preserve([str(pv.get("color") or pv.get("color_fr") or pv.get("color_en") or "") for pv in paired])
        storages = dedupe_preserve([str(pv.get("storage") or pv.get("rom") or "") for pv in paired])
        rams = dedupe_preserve([str(pv.get("ram") or "") for pv in paired])

        parent_row = {h: "" for h in WOOCOMMERCE_HEADERS}
        parent_row.update({
            "ID": str(woo.get("ID", "")).strip(),
            "Type": "variable",
            "SKU": parent_sku,
            "Name": parent_name,
            "Published": str(woo.get("Published", "1")),
            "Visibility in catalog": str(woo.get("Visibility in catalog", "visible")),
            "Short description": bpp.clean_html_for_csv(short_html),
            "Description": bpp.clean_html_for_csv(long_html),
            "In stock?": "1",
            "Stock": "",
            "Regular price": "",
            "Categories": categories,
            "Tags": normalize_tags(woo.get("Tags", "")),
            "Parent": "",
            "Attribute 1 name": a1_name if colors else "",
            "Attribute 1 value(s)": ", ".join(colors),
            "Attribute 1 default": colors[0] if colors else "",
            "Attribute 1 visible": "1" if colors else "",
            "Attribute 1 global": "1" if colors else "",
            "Attribute 2 name": a2_name if storages else "",
            "Attribute 2 value(s)": ", ".join(storages),
            "Attribute 2 default": storages[0] if storages else "",
            "Attribute 2 visible": "1" if storages else "",
            "Attribute 2 global": "1" if storages else "",
            "Attribute 3 name": a3_name if rams else "",
            "Attribute 3 value(s)": ", ".join(rams),
            "Attribute 3 default": rams[0] if rams else "",
            "Attribute 3 visible": "1" if rams else "",
            "Attribute 3 global": "1" if rams else "",
        })
        _apply_extra_attrs(parent_row, include_default=True)
        rows.append(sanitize_csv_row(parent_row))

        for pv in paired:
            v_color = str(pv.get("color") or pv.get("color_fr") or pv.get("color_en") or "").strip()
            v_storage = str(pv.get("storage") or pv.get("rom") or "").strip()
            v_ram = str(pv.get("ram") or "").strip()
            v_price = parse_price(pv.get("price") or woo.get("Regular price") or "")
            pv_stock_raw = pv.get("stock")
            woo_stock_raw = woo.get("Stock")
            if pv_stock_raw is not None and str(pv_stock_raw).strip() != "":
                v_stock = str(pv_stock_raw).strip()
            elif default_stock not in (None, ""):
                v_stock = str(default_stock).strip()
            elif woo_stock_raw is not None and str(woo_stock_raw).strip() != "":
                v_stock = str(woo_stock_raw).strip()
            else:
                v_stock = eff_default_stock

            suffix = str(pv.get("sku_suffix", "")).strip()
            if not suffix:
                parts = [ascii_token(x) for x in (v_storage, v_ram, pv.get("color_code") or v_color) if x]
                suffix = "-".join(parts)
            child_sku = f"{parent_sku}-{suffix}".upper() if suffix else parent_sku

            label_parts = [x for x in (v_ram, v_storage, v_color) if x]
            child_name = f"{parent_name} - {' / '.join(label_parts)}" if label_parts else parent_name

            child_row = {h: "" for h in WOOCOMMERCE_HEADERS}
            child_row.update({
                "ID": str(pv.get("id") or pv.get("ID") or "").strip(),
                "Type": "variation",
                "SKU": child_sku,
                "Name": child_name,
                "Published": "1",
                "Visibility in catalog": "visible",
                "In stock?": "1",
                "Stock": v_stock,
                "Regular price": v_price,
                "Parent": parent_sku,
                "Attribute 1 name": a1_name if v_color else "",
                "Attribute 1 value(s)": v_color,
                "Attribute 1 visible": "1" if v_color else "",
                "Attribute 1 global": "1" if v_color else "",
                "Attribute 2 name": a2_name if v_storage else "",
                "Attribute 2 value(s)": v_storage,
                "Attribute 2 visible": "1" if v_storage else "",
                "Attribute 2 global": "1" if v_storage else "",
                "Attribute 3 name": a3_name if v_ram else "",
                "Attribute 3 value(s)": v_ram,
                "Attribute 3 visible": "1" if v_ram else "",
                "Attribute 3 global": "1" if v_ram else "",
            })
            _apply_extra_attrs(child_row, include_default=False)
            rows.append(sanitize_csv_row(child_row))
    else:
        a1_val = str(woo.get("Attribute 1 value(s)", "")).replace("|", ",").strip()
        a2_val = str(woo.get("Attribute 2 value(s)", "")).replace("|", ",").strip()
        a3_val = str(woo.get("Attribute 3 value(s)", "")).replace("|", ",").strip()

        simple_row = {h: "" for h in WOOCOMMERCE_HEADERS}
        simple_row.update({
            "ID": str(woo.get("ID", "")).strip(),
            "Type": "simple",
            "SKU": parent_sku,
            "Name": parent_name,
            "Published": str(woo.get("Published", "1")),
            "Visibility in catalog": str(woo.get("Visibility in catalog", "visible")),
            "Short description": bpp.clean_html_for_csv(short_html),
            "Description": bpp.clean_html_for_csv(long_html),
            "In stock?": "1",
            "Stock": (
                str(woo.get("Stock")).strip()
                if (woo.get("Stock") is not None and str(woo.get("Stock")).strip() != "" and default_stock in (None, ""))
                else eff_default_stock
            ),
            "Regular price": parse_price(woo.get("Regular price", "")),
            "Categories": categories,
            "Tags": normalize_tags(woo.get("Tags", "")),
            "Attribute 1 name": a1_name if a1_val else "",
            "Attribute 1 value(s)": a1_val,
            "Attribute 1 default": str(woo.get("Attribute 1 default", "")).strip(),
            "Attribute 1 visible": "1" if (a1_name and a1_val) else "",
            "Attribute 1 global": "1" if (a1_name and a1_val) else "",
            "Attribute 2 name": a2_name if a2_val else "",
            "Attribute 2 value(s)": a2_val,
            "Attribute 2 default": str(woo.get("Attribute 2 default", "")).strip(),
            "Attribute 2 visible": "1" if (a2_name and a2_val) else "",
            "Attribute 2 global": "1" if (a2_name and a2_val) else "",
            "Attribute 3 name": a3_name if a3_val else "",
            "Attribute 3 value(s)": a3_val,
            "Attribute 3 default": str(woo.get("Attribute 3 default", "")).strip(),
            "Attribute 3 visible": "1" if (a3_name and a3_val) else "",
            "Attribute 3 global": "1" if (a3_name and a3_val) else "",
        })
        _apply_extra_attrs(simple_row, include_default=True)
        rows.append(sanitize_csv_row(simple_row))

    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile Parent JSONs into HTML + WooCommerce Parent-Child CSV (V4.4).")
    parser.add_argument("--input", required=True, help="Parent JSON file or directory of Parent JSON files.")
    parser.add_argument("--outdir", required=True, help="Output directory for compiled HTML packs.")
    parser.add_argument("--output-csv", required=True, help="Output path for consolidated WooCommerce CSV.")
    parser.add_argument("--store-name", default="", help="Store name fallback for SEO metadata.")
    parser.add_argument("--store-url", default="", help="Override secondary CTA store URL.")
    parser.add_argument("--cta-label", default="", help="Override secondary CTA label.")
    parser.add_argument("--theme", default=None, choices=list(theme_registry.AVAILABLE_THEMES), help="Visual template theme.")
    parser.add_argument("--accent-color", default=None, help="Custom brand accent color in #RRGGBB hex format.")
    parser.add_argument("--with-cta", action="store_true", help="Force-enable bottom CTA buttons in long HTML.")
    parser.add_argument("--no-cta", action="store_true", help="Force-disable bottom CTA buttons in long HTML.")
    parser.add_argument("--default-stock", default=None, help="Default stock per variant if unspecified (default: '10').")
    parser.add_argument("--enable-extra-attributes", action="store_true", help="Include user-requested Attribute 4+ columns in CSV export.")
    parser.add_argument("--taxonomy-csv", default="", help="Optional store categories CSV to verify taxonomy paths.")
    args = parser.parse_args()
    cta_override = True if args.with_cta else (False if args.no_cta else None)
    cfg = theme_registry.load_config()
    cli_default_stock = str(args.default_stock).strip() if args.default_stock is not None else None
    cli_extra_attrs = True if args.enable_extra_attributes else None
    cfg_default_stock = str(cfg.get("default_stock", "10")).strip() or "10"
    cfg_extra_attrs = bool(cfg.get("enable_extra_attributes", False))

    inp = Path(args.input)
    if inp.is_file():
        json_files = [inp]
    elif inp.is_dir():
        json_files = sorted(p for p in inp.rglob("*.json") if not p.name.startswith("hyp_"))
    else:
        print(f"[ERROR] Input not found: {inp}")
        sys.exit(2)

    if not json_files:
        print("[ERROR] No JSON files found.")
        sys.exit(1)

    taxonomy_set: Set[str] = set()
    if args.taxonomy_csv:
        tax_path = Path(args.taxonomy_csv)
        if not tax_path.is_file():
            print(f"[ERROR] Taxonomy CSV not found: {tax_path}")
            sys.exit(2)
        taxonomy_set = load_taxonomy_set(tax_path)
    taxonomy_warnings: List[str] = []

    pack_slugs = resolve_pack_slugs(json_files)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    all_rows: List[Dict[str, str]] = []

    for jf in json_files:
        all_rows.extend(
            compile_product_rows(
                jf,
                outdir,
                args.store_name,
                args.store_url,
                args.cta_label,
                taxonomy_set,
                taxonomy_warnings,
                with_cta=cta_override,
                theme=args.theme,
                accent_color=args.accent_color,
                pack_slug=pack_slugs[jf],
                default_stock=cli_default_stock,
                enable_extra_attributes=cli_extra_attrs,
                cfg_default_stock=cfg_default_stock,
                cfg_enable_extra_attributes=cfg_extra_attrs,
            )
        )

    # Strict 100% SKU uniqueness gate
    skus = [r["SKU"] for r in all_rows if r["SKU"]]
    dups = sorted({s for s in skus if skus.count(s) > 1})
    if dups:
        print(f"[FAIL] Duplicate SKUs detected in export: {dups}")
        sys.exit(1)

    extra_indices: List[int] = []
    for r in all_rows:
        for k, v in r.items():
            m = re.match(r"^Attribute\s+(\d+)\s+name$", k)
            if m and int(m.group(1)) >= 4 and str(v or "").strip():
                extra_indices.append(int(m.group(1)))
    csv_headers = build_woocommerce_headers(extra_indices)

    out_csv = Path(args.output_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_csv = tempfile.mkstemp(prefix=".tmp_", suffix=".csv", dir=str(out_csv.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=csv_headers, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(all_rows)
        os.replace(tmp_csv, out_csv)
    except Exception:
        if os.path.exists(tmp_csv):
            os.unlink(tmp_csv)
        raise

    var_parents = sum(1 for r in all_rows if r["Type"] == "variable")
    var_children = sum(1 for r in all_rows if r["Type"] == "variation")
    simples = sum(1 for r in all_rows if r["Type"] == "simple")

    print("=" * 70)
    print(f"  [PASS] WOOCOMMERCE CSV COMPILED: {out_csv}")
    print(f"  Parents (variable): {var_parents} | Variations: {var_children} | Simple: {simples}")
    print(f"  Total Rows: {len(all_rows)} | Unique SKUs: {len(skus)} (0 duplicates)")
    if taxonomy_warnings:
        print(f"  Taxonomy warnings ({len(taxonomy_warnings)}):")
        for tw in taxonomy_warnings:
            print(f"    [WARN] {tw}")
    print("=" * 70)


if __name__ == "__main__":
    main()
