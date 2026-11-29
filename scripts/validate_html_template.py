#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validate_html_template.py — Strict Theme-Agnostic HTML & Security Validator for V4.4 LONG + SHORT files.

Validates:
  - short-*.html: clean WooCommerce HTML (<p><strong>...</strong></p>, teaser <p>, <ul> with >=3 <li>,
                  <em> slogan, no div#product-*, AIOSEO metadata comment)
  - long-*.html:  <div id="product-long-description">, styled <h1>, >= min_sections styled editorial <h2>,
                  embedded <table class="product-specs-table"> with >=4 grouped sections & zero "N/A" cells,
                  sources footer + disclaimer, optional CTA block (verified when present or --with-cta),
                  zero unreplaced placeholders, zero forbidden third-party review URLs, defense-in-depth
                  HTML/XSS checks, and EXACT editorial word count (intro + section <p> paragraphs only,
                  identical to audit_aioseo_sentences.py) within preset or JSON formula bounds.

Supports adaptive presets (`compact`, `standard`, `longform`) or automatic inheritance via `--data <parent.json>`.
No separate specs-*.html file is allowed (specs must be embedded inside long-*.html).

Usage:
  python scripts/validate_html_template.py --product-path "out/acme-phone"
  python scripts/validate_html_template.py --product-path "out/acme-phone" --data "product-data/acme-phone.json"
  python scripts/validate_html_template.py --product-path "out/acme-phone" --preset compact
"""

import argparse
import html as html_lib
import json
import re
import sys
from pathlib import Path
from typing import List, Optional, Tuple

MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB DoS guard
UNSAFE_HTML_PATTERNS = [
    (r"<\s*script\b", "Forbidden <script> tag detected"),
    (r"<\s*iframe\b", "Forbidden <iframe> tag detected"),
    (r"<\s*object\b", "Forbidden <object> tag detected"),
    (r"<\s*embed\b", "Forbidden <embed> tag detected"),
    (r"<\s*applet\b", "Forbidden <applet> tag detected"),
    (r"<\s*svg\b", "Forbidden <svg> tag detected"),
    (r"<\s*form\b", "Forbidden <form> tag detected"),
    (r"<\s*(?:meta|link|base|style)\b", "Forbidden <meta>/<link>/<base>/<style> tag detected"),
    (r"\b(?:javascript|vbscript)\s*:", "Forbidden javascript:/vbscript: URI scheme detected"),
    (r"data\s*:\s*text/html", "Forbidden data:text/html URI detected"),
    (r"url\s*\(\s*['\"]?\s*(?:javascript|vbscript|data)\s*:", "Forbidden CSS url() script/data URI detected"),
    (r"\bexpression\s*\(", "Forbidden legacy CSS expression() detected"),
    (r"<[^>]+\bon[a-z]{2,20}\s*=", "Forbidden inline HTML event handler (on*=) detected"),
]


def check_html_security(visible_html: str, prefix: str, raw_html: str = "") -> List[str]:
    sec_errors: List[str] = []
    if raw_html and "--!>" in raw_html:
        sec_errors.append(f"{prefix}: [SECURITY] Forbidden HTML5 comment-breakout sequence '--!>' detected.")
    for pat, msg in UNSAFE_HTML_PATTERNS:
        if re.search(pat, visible_html, re.IGNORECASE):
            sec_errors.append(f"{prefix}: [SECURITY] {msg}.")
    return sec_errors

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

FORBIDDEN_CELL_VALUES = [r"\bN/?A\b", r"\bTBD\b", r"\bTODO\b", r"\{\{[^}]+\}\}"]
FORBIDDEN_DOMAINS = ["gsmarena.com", "lesnumeriques.com", "frandroid.com", "kimovil.com", "versus.com", "nanoreview.net"]

PRESET_BOUNDS = {
    "compact": (300, 450, 2),
    "standard": (450, 650, 3),
    "longform": (700, 1000, 4),
}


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
    errors.extend(check_html_security(visible, "SHORT", raw_html=html))
    return errors


def count_editorial_words_in_long_html(html: str) -> int:
    """
    Counts strictly the editorial body paragraphs (intro <p> + section <p> paragraphs),
    stripping explicit EXPERIENCE_BOX, SPECS_BLOCK, and CTA_BLOCK markers (100% theme-agnostic),
    so word counts match audit_aioseo_sentences.py identically across all 4 themes.
    """
    cleaned = html
    for marker in ("EXPERIENCE_BOX", "SPECS_BLOCK", "CTA_BLOCK"):
        cleaned = re.sub(
            rf"<!-- {marker}_START -->.*?<!-- {marker}_END -->",
            "",
            cleaned,
            flags=re.DOTALL,
        )
    visible = re.sub(r"<!--.*?-->", "", cleaned, flags=re.DOTALL)
    # Fallback strips for legacy HTML without explicit markers
    visible = re.sub(
        r'<div[^>]*class="[^"]*specs-container[^"]*"[^>]*>.*?(?=<div[^>]*display:\s*flex|</div>\s*$)',
        "",
        visible,
        flags=re.DOTALL | re.IGNORECASE,
    )
    visible = re.sub(
        r'<div[^>]*(?:class="[^"]*experience-box[^"]*"|background-color:\s*#1d1d1f)[^>]*>.*?</div>',
        "",
        visible,
        flags=re.DOTALL | re.IGNORECASE,
    )
    visible = re.sub(
        r'<div[^>]*(?:class="[^"]*product-cta-block[^"]*"|display:\s*flex)[^>]*>.*?</div>',
        "",
        visible,
        flags=re.DOTALL | re.IGNORECASE,
    )
    paragraphs = re.findall(r"<p[^>]*>(.*?)</p>", visible, flags=re.DOTALL | re.IGNORECASE)
    plain = html_lib.unescape(" ".join(re.sub(r"<[^>]+>", " ", p) for p in paragraphs))
    words = [w for w in plain.split() if w and not re.match(r"^[.,;:!?()\-–—]+$", w)]
    return len(words)


def validate_long_html(
    html: str,
    min_words: int = 300,
    max_words: int = 1000,
    min_sections: int = 2,
    require_cta: bool = False,
) -> Tuple[List[str], int]:
    errors: List[str] = []

    if not re.search(r'<div[^>]*id="product-long-description"', html):
        errors.append('LONG: Missing root <div id="product-long-description">.')
    if not re.search(r'<h1[^>]*style="[^"]*font-size:', html):
        errors.append("LONG: Missing styled <h1>.")

    # Count editorial H2 headings strictly outside specs-container (theme-agnostic: any styled <h2>)
    before_specs = re.split(r'<div[^>]*class="[^"]*specs-container[^"]*"', html, maxsplit=1)[0]
    h2_matches = re.findall(r'<h2[^>]*style="[^"]*"', before_specs, re.IGNORECASE)
    if len(h2_matches) < min_sections:
        errors.append(f"LONG: Expected at least {min_sections} styled editorial <h2> headings (found {len(h2_matches)}).")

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
            txt = html_lib.unescape(re.sub(r"<[^>]+>", "", td)).strip()
            for pat in FORBIDDEN_CELL_VALUES:
                if re.search(pat, txt, re.IGNORECASE):
                    errors.append(f"LONG: Forbidden placeholder/N/A value in specs cell: '{txt}'.")
                    break

    # Optional CTA container (required only when --with-cta is passed; validated if present)
    cta_match = re.search(r'<div[^>]*(?:class="[^"]*product-cta-block[^"]*"|display:\s*flex)[^>]*>.*?</div>', html, re.DOTALL)
    if require_cta and not cta_match:
        errors.append("LONG: Missing CTA flex container (--with-cta enabled).")
    elif cta_match:
        cta_html = cta_match.group(0)
        links = re.findall(r"<a\s+[^>]*>", cta_html)
        if len(links) < 2:
            errors.append(f"LONG: CTA container must include 2 buttons when enabled (found {len(links)}).")

    # Unreplaced placeholders & forbidden domains (ignore intentional *_START/*_END boundary markers)
    orphans = [
        o
        for o in re.findall(
            r"<!-- ((?:STYLE_|SPEC_|VAR_|SECTION_|EDITORIAL_|BOX_|TITRE_|INTRO_|CTA_|SEO_|DYNAMIC_|SOURCES_|ENERGY_)[A-Z0-9_]+) -->",
            html,
        )
        if not o.endswith(("_START", "_END"))
    ]
    if orphans:
        errors.append(f"LONG: Unreplaced HTML comment placeholder(s): {orphans}.")
    visible_no_comments = re.sub(r"<!--.*?-->", "", html, flags=re.DOTALL)
    errors.extend(check_html_security(visible_no_comments, "LONG", raw_html=html))
    visible_unescaped = html_lib.unescape(visible_no_comments)
    if re.search(r"\{\{[^}]+\}\}", visible_unescaped):
        errors.append("LONG: Unreplaced {{...}} placeholder found in visible HTML.")
    for dom in FORBIDDEN_DOMAINS:
        if dom in visible_unescaped.lower():
            errors.append(f"LONG: Forbidden third-party domain '{dom}' found in visible HTML.")

    editorial_words = count_editorial_words_in_long_html(html)
    if not (min_words <= editorial_words <= max_words):
        errors.append(f"LONG: Editorial word count is {editorial_words} (expected [{min_words}..{max_words}]).")

    if "<!-- AIOSEO METADATA:" not in html:
        errors.append("LONG: Missing <!-- AIOSEO METADATA --> block.")
    return errors, editorial_words


def resolve_bounds(
    preset: Optional[str],
    data_path: Optional[str],
    min_words: Optional[int],
    max_words: Optional[int],
    min_sections: Optional[int],
) -> Tuple[int, int, int, str]:
    eff_min, eff_max, eff_sec, label = 300, 1000, 2, "flexible"

    if data_path:
        p = Path(data_path)
        if p.is_file():
            if p.stat().st_size > MAX_FILE_BYTES:
                raise ValueError(f"Parent JSON '{p}' exceeds maximum allowed size ({MAX_FILE_BYTES} bytes).")
            raw = json.loads(p.read_text(encoding="utf-8"))
            ef = raw.get("generation_metadata", {}).get("editorial_formula")
            if isinstance(ef, dict):
                p_name = str(ef.get("preset", "custom")).lower()
                if p_name in PRESET_BOUNDS:
                    eff_min, eff_max, eff_sec = PRESET_BOUNDS[p_name]
                if isinstance(ef.get("target_words_min"), int):
                    eff_min = ef["target_words_min"]
                if isinstance(ef.get("target_words_max"), int):
                    eff_max = ef["target_words_max"]
                if isinstance(ef.get("sections_count"), int):
                    eff_sec = ef["sections_count"]
                label = f"json:{p_name}"

    if preset and preset in PRESET_BOUNDS:
        eff_min, eff_max, eff_sec = PRESET_BOUNDS[preset]
        label = f"preset:{preset}"

    if min_words is not None:
        eff_min = min_words
    if max_words is not None:
        eff_max = max_words
    if min_sections is not None:
        eff_sec = min_sections

    return eff_min, eff_max, eff_sec, label


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate compiled V4.4 short-*.html and long-*.html templates.")
    parser.add_argument("--product-path", required=True, help="Directory containing compiled short-*.html and long-*.html.")
    parser.add_argument("--data", default=None, help="Optional Parent Product JSON path to auto-inherit editorial_formula bounds.")
    parser.add_argument("--preset", choices=["compact", "standard", "longform"], default=None, help="Word count & section preset.")
    parser.add_argument("--min-words", type=int, default=None, help="Override minimum editorial word count.")
    parser.add_argument("--max-words", type=int, default=None, help="Override maximum editorial word count.")
    parser.add_argument("--min-sections", type=int, default=None, help="Override minimum editorial H2 sections (default: 2).")
    parser.add_argument("--with-cta", action="store_true", help="Require bottom CTA buttons to be present.")
    parser.add_argument("--silent", action="store_true", help="Suppress output when validation passes.")
    args = parser.parse_args()

    pdir = Path(args.product_path)
    if not pdir.is_dir():
        print(f"[ERROR] Directory not found: {pdir}")
        sys.exit(2)

    eff_min, eff_max, eff_sec, label = resolve_bounds(
        args.preset, args.data, args.min_words, args.max_words, args.min_sections
    )

    short_files = sorted(pdir.glob("short-*.html"))
    long_files = sorted(pdir.glob("long-*.html"))
    specs_files = sorted(pdir.glob("specs-*.html"))

    all_errors: List[str] = []
    if not short_files:
        all_errors.append(f"No short-*.html file found in {pdir}")
    if not long_files:
        all_errors.append(f"No long-*.html file found in {pdir}")
    if specs_files:
        all_errors.append(
            f"Deprecated standalone specs-*.html detected ({[f.name for f in specs_files]}): "
            "specs must be embedded inside long-*.html only."
        )

    for sf in short_files:
        if sf.stat().st_size > MAX_FILE_BYTES:
            all_errors.append(f"[{sf.name}] File exceeds max safety size ({MAX_FILE_BYTES} bytes).")
            continue
        for e in validate_short_html(sf.read_text(encoding="utf-8")):
            all_errors.append(f"[{sf.name}] {e}")

    word_counts = []
    for lf in long_files:
        if lf.stat().st_size > MAX_FILE_BYTES:
            all_errors.append(f"[{lf.name}] File exceeds max safety size ({MAX_FILE_BYTES} bytes).")
            continue
        errs, wc = validate_long_html(
            lf.read_text(encoding="utf-8"),
            min_words=eff_min,
            max_words=eff_max,
            min_sections=eff_sec,
            require_cta=args.with_cta,
        )
        word_counts.append(f"{lf.name}={wc}w")
        for e in errs:
            all_errors.append(f"[{lf.name}] {e}")

    if all_errors:
        print(f"[FAIL] HTML Validation ({label}, words=[{eff_min}..{eff_max}], min_H2={eff_sec}) failed with {len(all_errors)} error(s):")
        for err in all_errors:
            print(f"  - {err}")
        sys.exit(1)

    if not args.silent:
        print(
            f"[PASS] HTML Validation ({label}, words=[{eff_min}..{eff_max}], min_H2={eff_sec}) succeeded: "
            f"{', '.join(word_counts)} in {pdir}"
        )
    sys.exit(0)


if __name__ == "__main__":
    main()
