#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run_pipeline.py — Single-Entry Orchestrator for the V4.4 WooCommerce PIM Workflow.

Executes the full Parent-First QA & Compilation pipeline in deterministic order and stops
immediately at the first failing gate with a unified summary:

  Gate 1: audit_json_structure.py       (V4 schema, paired_variants, editorial_formula)
  Gate 2: validate_product_data.py      (Required category specs, optional weight, safe http(s) sources)
  Gate 3: audit_batch_aioseo.py         (0% >20 words, 31-49% transitions, word count bounds, 0 hyperboles, H1)
  Gate 4: copywriting_remediation.py    (Standalone EN/FR hyperbole detection gate)
  Step 5: compile_woocommerce_csv.py    (Themed LONG + SHORT HTML + Parent-Child WooCommerce CSV + taxonomy check)
  Gate 6: validate_html_template.py     (Strict theme-agnostic HTML + XSS/safety validation per pack)

Usage:
  python scripts/run_pipeline.py --input "product-data/" --outdir "out/catalog" --output-csv "out/catalog/woocommerce-import.csv"
  python scripts/run_pipeline.py --input "product-data/acme.json" --outdir "out/" --output-csv "out/acme.csv" --theme nordic-emerald --accent-color "#0284C7" --with-cta
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import compile_woocommerce_csv as cwc  # noqa: E402
import theme_registry  # noqa: E402


def run_step(label: str, cmd: List[str]) -> bool:
    print("\n" + "=" * 72, flush=True)
    print(f"  {label}", flush=True)
    print("=" * 72, flush=True)
    res = subprocess.run(cmd, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        print(f"\n[STOPPED] Pipeline halted at: {label} (exit code {res.returncode})", flush=True)
        return False
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="End-to-end WooCommerce PIM QA + HTML + CSV pipeline (V4.4).")
    parser.add_argument("--input", required=True, help="Parent Product JSON file or directory of JSON files.")
    parser.add_argument("--outdir", required=True, help="Output directory for compiled HTML product packs.")
    parser.add_argument("--output-csv", required=True, help="Output path for consolidated WooCommerce CSV.")
    parser.add_argument("--lang", choices=["auto", "en", "fr"], default="auto", help="AIOSEO language mode (default: auto).")
    parser.add_argument("--store-name", default="", help="Store name fallback for SEO metadata.")
    parser.add_argument("--store-url", default="", help="Optional secondary CTA store URL.")
    parser.add_argument("--cta-label", default="", help="Optional secondary CTA button label.")
    parser.add_argument("--theme", default=None, choices=list(theme_registry.AVAILABLE_THEMES), help="Override HTML theme.")
    parser.add_argument("--accent-color", default=None, help="Override brand accent hex color (#RRGGBB).")
    parser.add_argument("--with-cta", action="store_true", help="Enable bottom CTA buttons in compiled HTML.")
    parser.add_argument("--no-cta", action="store_true", help="Disable bottom CTA buttons in compiled HTML.")
    parser.add_argument("--default-stock", default=None, help="Default stock per variant if unspecified (default: '10').")
    parser.add_argument("--enable-extra-attributes", action="store_true", help="Include user-requested Attribute 4+ columns in CSV export.")
    parser.add_argument("--required-tags", default="", help="Optional comma-separated mandatory WooCommerce tags.")
    parser.add_argument("--taxonomy-csv", default="", help="Optional store categories CSV to verify taxonomy paths.")
    parser.add_argument("--strict-data", action="store_true", help="Treat validate_product_data.py warnings as fatal errors.")
    parser.add_argument("--max-long-pct", type=float, default=0.0, help="Max percentage of sentences >20 words (default: 0.0).")
    args = parser.parse_args()

    inp = Path(args.input)
    if not inp.exists():
        print(f"[ERROR] Input path not found: {inp}")
        sys.exit(2)

    if args.taxonomy_csv and not Path(args.taxonomy_csv).is_file():
        print(f"[ERROR] Taxonomy CSV not found: {args.taxonomy_csv}")
        sys.exit(2)

    is_dir = inp.is_dir()
    json_files = sorted(p for p in inp.rglob("*.json") if not p.name.startswith("hyp_")) if is_dir else [inp]
    if not json_files:
        print(f"[ERROR] No JSON files found in: {inp}")
        sys.exit(1)

    pack_slugs = cwc.resolve_pack_slugs(json_files)
    cta_override: Optional[bool] = True if args.with_cta else (False if args.no_cta else None)
    py = sys.executable

    # Gate 1: Structural JSON audit
    cmd_g1 = [py, str(SCRIPT_DIR / "tools" / "product_data" / "audit_json_structure.py")]
    cmd_g1.extend(["--dir", str(inp)] if is_dir else ["--files", str(inp)])
    if args.required_tags:
        cmd_g1.extend(["--required-tags", args.required_tags])
    if not run_step("GATE 1/6 — JSON Structure & paired_variants Audit", cmd_g1):
        sys.exit(1)

    # Gate 2: Factual specs & anti-hallucination sources
    cmd_g2 = [py, str(SCRIPT_DIR / "tools" / "product_data" / "validate_product_data.py"), "--input", str(inp)]
    if is_dir:
        cmd_g2.append("--batch")
    if args.strict_data:
        cmd_g2.append("--strict")
    if not run_step("GATE 2/6 — Factual Specifications & Sources Validation", cmd_g2):
        sys.exit(1)

    # Gate 3: AIOSEO readability, transitions & editorial word count
    cmd_g3 = [
        py,
        str(SCRIPT_DIR / "tools" / "data_processing" / "audit_batch_aioseo.py"),
        "--lang",
        args.lang,
        "--max-long-pct",
        str(args.max_long_pct),
    ]
    cmd_g3.extend(["--dir", str(inp)] if is_dir else ["--files", str(inp)])
    if not run_step("GATE 3/6 — AIOSEO Readability, Transitions & Word Count Gate", cmd_g3):
        sys.exit(1)

    # Gate 4: Standalone hyperbole detection
    cmd_g4 = [
        py,
        str(SCRIPT_DIR / "tools" / "data_processing" / "copywriting_remediation.py"),
        "detect",
        "--products-dir",
        str(inp),
        "--fail-on-detect",
    ]
    if not run_step("GATE 4/6 — Copywriting Zero-Hyperbole Gate", cmd_g4):
        sys.exit(1)

    # Step 5: Compile themed LONG + SHORT HTML + Parent-Child WooCommerce CSV
    cmd_s5 = [
        py,
        str(SCRIPT_DIR / "compile_woocommerce_csv.py"),
        "--input",
        str(inp),
        "--outdir",
        args.outdir,
        "--output-csv",
        args.output_csv,
    ]
    if args.store_name:
        cmd_s5.extend(["--store-name", args.store_name])
    if args.store_url:
        cmd_s5.extend(["--store-url", args.store_url])
    if args.cta_label:
        cmd_s5.extend(["--cta-label", args.cta_label])
    if args.theme:
        cmd_s5.extend(["--theme", args.theme])
    if args.accent_color:
        cmd_s5.extend(["--accent-color", args.accent_color])
    if args.with_cta:
        cmd_s5.append("--with-cta")
    elif args.no_cta:
        cmd_s5.append("--no-cta")
    if args.default_stock is not None:
        cmd_s5.extend(["--default-stock", str(args.default_stock)])
    if args.enable_extra_attributes:
        cmd_s5.append("--enable-extra-attributes")
    if args.taxonomy_csv:
        cmd_s5.extend(["--taxonomy-csv", args.taxonomy_csv])
    if not run_step("STEP 5/6 — HTML Compilation & Parent-Child WooCommerce CSV Build", cmd_s5):
        sys.exit(1)

    # Gate 6: Validate every compiled HTML pack against its Parent JSON editorial_formula & effective CTA mode
    print("\n" + "=" * 72, flush=True)
    print(f"  GATE 6/6 — Compiled HTML & Security Validation ({len(json_files)} pack(s))", flush=True)
    print("=" * 72, flush=True)
    outdir = Path(args.outdir)
    for jf in json_files:
        slug = pack_slugs[jf]
        pack_dir = outdir / slug
        json_meta = {}
        try:
            json_meta = json.loads(jf.read_text(encoding="utf-8")).get("generation_metadata") or {}
        except Exception:
            pass
        _, eff_cta = theme_registry.resolve_theme_options(
            cli_theme=args.theme,
            cli_accent=args.accent_color,
            cli_with_cta=cta_override,
            json_meta=json_meta,
        )
        cmd_g6 = [
            py,
            str(SCRIPT_DIR / "validate_html_template.py"),
            "--product-path",
            str(pack_dir),
            "--data",
            str(jf),
        ]
        if eff_cta:
            cmd_g6.append("--with-cta")
        res = subprocess.run(cmd_g6, text=True, encoding="utf-8", errors="replace")
        if res.returncode != 0:
            print(f"\n[STOPPED] HTML validation failed for '{slug}'.", flush=True)
            sys.exit(1)

    print("\n" + "=" * 72, flush=True)
    print(f"  [ALL 6 GATES PASSED] {len(json_files)} product(s) compiled & validated.", flush=True)
    print(f"  HTML Output : {outdir.resolve()}", flush=True)
    print(f"  CSV Output  : {Path(args.output_csv).resolve()}", flush=True)
    print("=" * 72, flush=True)


if __name__ == "__main__":
    main()
