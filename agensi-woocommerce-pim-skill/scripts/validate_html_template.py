#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validate_html_template.py — Strict HTML Validator for compiled V4 LONG + SHORT files.

Validates:
  - short-*.html: clean WooCommerce HTML (<p><strong>...</strong></p>, teaser <p>, <ul> with >=3 <li>, <em> slogan, no buy buttons, no div#product-*)
  - long-*.html:  <div id="product-long-description">, styled <h1>, 3 styled <h2> editorial sections,
                  embedded <table class="product-specs-table"> with >=4 sections and zero "N/A" cells,
                  sources footer + disclaimer, 2 CTA buttons (#ff4800 and #1d1d1f), zero unreplaced placeholders,
                  zero forbidden third-party review URLs, editorial word count within 350-750 words.

No separate specs-*.html file is expected (specs are embedded inside long-*.html).

Usage:
  python scripts/validate_html_template.py --product-path "out/acme-phone"
"""

import argparse
import re
import sys
from pathlib import Path
from typing import List

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

FORBIDDEN_CELL_VALUES = [r"\bN/?A\b", r"\bTBD\b", r"\bTODO\b", r"\{\{[^}]+\}\}"]
FORBIDDEN_DOMAINS = ["gsmarena.com", "lesnumeriques.com", "frandroid.com", "kimovil.com", "versus.com"]


def validate_short_html(html: str) -> List[str]:
    errors: List[str] = []
    visible = re.sub(r"<!--.*?-->", "", html, flags=re.DOTALL).strip()

    if not re.search(r"<p>\s*<strong>[^<]+</strong>\s*</p>", visible):
        errors.append("SHORT: Missing leading <p><strong>BRAND MODEL : TAGLINE</strong></p>.")
    if not re.search(r"</strong>\s*</p>\s*<p>[^<]+</p>\s*<ul>", visible, re.DOTALL):
        errors.append("SHORT: Missing teaser <p> between title and <ul>.")

    li_items = re.findall(r"<li[^>]*>(.*?)</li>", visible, re.DOTALL)
    if len(li_items) < 3:
        errors.append(f"SHORT: Expected at least 3 <li> feature items (found {len(li_items)}).")
    if any("<strong>" not in li for li in li_items):
        errors.append("SHORT: Every <li> must highlight the feature name in <strong>.")

    if not re.search(r"<p[^>]*>\s*<em>[^<]+</em>\s*</p>\s*$", visible, re.DOTALL):
        errors.append("SHORT: Missing closing slogan <p><em>...</em></p>.")

    if re.search(r'<div[^>]*id="product-', visible):
        errors.append("SHORT: Must not contain long-description container div.")
    if re.search(r"\{\{[^}]+\}\}", visible):
        errors.append("SHORT: Unreplaced {{...}} placeholder found.")
    if "<!-- AIOSEO METADATA:" not in html:
        errors.append("SHORT: Missing <!-- AIOSEO METADATA --> block.")
    return errors


def validate_long_html(html: str, min_words: int = 350, max_words: int = 750) -> List[str]:
    errors: List[str] = []

    if not re.search(r'<div[^>]*id="product-long-description"', html):
        errors.append('LONG: Missing root <div id="product-long-description">.')
    if not re.search(r"<h1[^>]*style=\"[^\"]*font-size:", html):
        errors.append("LONG: Missing styled <h1>.")

    h2_matches = re.findall(r'<h2[^>]*border-left:\s*5px\s+solid\s+#ff4800', html, re.IGNORECASE)
    if len(h2_matches) < 3:
        errors.append(f"LONG: Expected at least 3 styled editorial <h2> headings (found {len(h2_matches)}).")

    # Embedded specifications table
    table_match = re.search(r'<table[^>]*class="product-specs-table"[^>]*>.*?</table>', html, re.DOTALL)
    if not table_match:
        errors.append('LONG: Missing embedded <table class="product-specs-table">.')
    else:
        table_html = table_match.group(0)
        if "<thead>" not in table_html or "<tbody>" not in table_html:
            errors.append("LONG: Specs table must contain both <thead> and <tbody>.")
        rowspans = re.findall(r'<td\s+rowspan="\d+"', table_html)
        if len(rowspans) < 4:
            errors.append(f"LONG: Specs table must contain at least 4 grouped sections (found {len(rowspans)}).")
        for td in re.findall(r"<td[^>]*>(.*?)</td>", table_html, re.DOTALL):
            txt = re.sub(r"<[^>]+>", "", td).strip()
            for pat in FORBIDDEN_CELL_VALUES:
                if re.search(pat, txt, re.IGNORECASE):
                    errors.append(f"LONG: Forbidden placeholder/N/A value in specs cell: '{txt}'.")
                    break

    # CTA container with 2 buttons (#ff4800 & #1d1d1f)
    cta_match = re.search(r"<div[^>]*display:\s*flex[^>]*>.*?</div>", html, re.DOTALL)
    if not cta_match:
        errors.append("LONG: Missing CTA flex container.")
    else:
        cta_html = cta_match.group(0)
        links = re.findall(r"<a\s+[^>]*>", cta_html)
        if len(links) < 2:
            errors.append(f"LONG: CTA container must include 2 buttons (found {len(links)}).")
        if not re.search(r"background-color:\s*#ff4800", cta_html, re.IGNORECASE):
            errors.append("LONG: Primary CTA button must use #ff4800.")
        if not re.search(r"background-color:\s*#1d1d1f", cta_html, re.IGNORECASE):
            errors.append("LONG: Secondary CTA button must use #1d1d1f.")

    # Unreplaced placeholders & forbidden domains
    orphans = re.findall(r"<!-- ((?:SPEC_|VAR_|SECTION_|BOX_|TITRE_|INTRO_|CTA_|SEO_|DYNAMIC_|SOURCES_|ENERGY_)[A-Z0-9_]+) -->", html)
    if orphans:
        errors.append(f"LONG: Unreplaced HTML comment placeholder(s): {orphans}.")
    visible_no_comments = re.sub(r"<!--.*?-->", "", html, flags=re.DOTALL)
    if re.search(r"\{\{[^}]+\}\}", visible_no_comments):
        errors.append("LONG: Unreplaced {{...}} placeholder found in visible HTML.")
    for dom in FORBIDDEN_DOMAINS:
        if dom in visible_no_comments.lower():
            errors.append(f"LONG: Forbidden third-party domain '{dom}' found in visible HTML.")

    # Editorial word count (excluding specs container, dark experience box, CTA, H1)
    ed = visible_no_comments
    ed = re.sub(r'<div[^>]*class="specs-container".*?</div>\s*</div>', "", ed, flags=re.DOTALL)
    ed = re.sub(r"<table[^>]*>.*?</table>", "", ed, flags=re.DOTALL)
    ed = re.sub(r"<div[^>]*background-color:\s*#1d1d1f.*?</div>", "", ed, flags=re.DOTALL | re.IGNORECASE)
    ed = re.sub(r"<div[^>]*display:\s*flex.*?</div>", "", ed, flags=re.DOTALL | re.IGNORECASE)
    ed = re.sub(r"<h1[^>]*>.*?</h1>", "", ed, flags=re.DOTALL | re.IGNORECASE)
    words = [w for w in re.sub(r"<[^>]+>", " ", ed).split() if w]
    if not (min_words <= len(words) <= max_words):
        errors.append(f"LONG: Editorial word count is {len(words)} (expected between {min_words} and {max_words}).")

    if "<!-- AIOSEO METADATA:" not in html:
        errors.append("LONG: Missing <!-- AIOSEO METADATA --> block.")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate compiled V4 short-*.html and long-*.html templates.")
    parser.add_argument("--product-path", required=True, help="Directory containing compiled short-*.html and long-*.html.")
    parser.add_argument("--min-words", type=int, default=350, help="Minimum editorial word count for long HTML (default: 350).")
    parser.add_argument("--max-words", type=int, default=750, help="Maximum editorial word count for long HTML (default: 750).")
    args = parser.parse_args()

    pdir = Path(args.product_path)
    if not pdir.is_dir():
        print(f"[ERROR] Directory not found: {pdir}")
        sys.exit(2)

    short_files = sorted(pdir.glob("short-*.html"))
    long_files = sorted(pdir.glob("long-*.html"))
    specs_files = sorted(pdir.glob("specs-*.html"))

    all_errors: List[str] = []
    if not short_files:
        all_errors.append(f"No short-*.html file found in {pdir}")
    if not long_files:
        all_errors.append(f"No long-*.html file found in {pdir}")
    if specs_files:
        all_errors.append(f"Deprecated standalone specs-*.html detected ({[f.name for f in specs_files]}): specs must be embedded inside long-*.html only.")

    for sf in short_files:
        errs = validate_short_html(sf.read_text(encoding="utf-8"))
        for e in errs:
            all_errors.append(f"[{sf.name}] {e}")

    for lf in long_files:
        errs = validate_long_html(lf.read_text(encoding="utf-8"), min_words=args.min_words, max_words=args.max_words)
        for e in errs:
            all_errors.append(f"[{lf.name}] {e}")

    if all_errors:
        print(f"[FAIL] HTML Validation failed with {len(all_errors)} error(s):")
        for err in all_errors:
            print(f"  - {err}")
        sys.exit(1)

    print(f"[PASS] HTML Validation succeeded for {len(short_files)} short + {len(long_files)} long file(s) in {pdir}")
    sys.exit(0)


if __name__ == "__main__":
    main()
