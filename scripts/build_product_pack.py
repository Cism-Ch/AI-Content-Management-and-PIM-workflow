#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_product_pack.py — Generic Theme-Aware HTML Builder (LONG + SHORT only) from Parent Product JSON (V4.4).

Compiles a validated Parent Product JSON into:
  - short-<slug>.html (WooCommerce short description + SEO metadata comments)
  - long-<slug>.html  (WooCommerce long description with embedded full specs table + themed inline CSS)

Features & Security Hardening (V4.4):
  - 4 built-in WooCommerce-safe themes (`editorial-slate`, `nordic-emerald`, `obsidian-amber`, `classic-orange`)
  - Custom brand hex accent color (`--accent-color "#RRGGBB"`) with automatic WCAG contrast adjustment
  - Persistent user defaults loaded automatically from `config/theme_config.json`
  - Bottom CTA buttons OFF by default (opt-in via `--with-cta` or `theme_config.json`)
  - Strict HTML escaping on all JSON text/attribute values, strict URL scheme validation (http/https only),
    CSS width validation, HTML comment breakout protection, and path traversal protection on `--modele`
  - Optional unit-aware weight normalization (never guesses unitless numbers or corrupts multi-unit weights)
  - No separate specs-*.html file is generated (specifications are embedded inside long-*.html)

Usage:
  python scripts/build_product_pack.py --data "product-data/acme-phone.json" --outdir "out/acme-phone" --modele "acme-phone"
  python scripts/build_product_pack.py --data "product-data/acme-phone.json" --outdir "out/acme-phone" --modele "acme-phone" --theme obsidian-amber --accent-color "#6D28D9" --with-cta
"""

import argparse
import html as html_lib
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote_plus, urlparse

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_DIR = Path(__file__).resolve().parent
TEMPLATES_TECH_DIR = SCRIPT_DIR.parent / "Templates"
TEMPLATES_APPLIANCE_DIR = SCRIPT_DIR.parent / "Template-Appliance"
sys.path.insert(0, str(SCRIPT_DIR))
import theme_registry  # noqa: E402

MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB DoS guard
SAFE_SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$")
SAFE_WIDTH_RE = re.compile(r"^(?:100(?:\.0+)?|[1-9]\d?(?:\.\d+)?)%$")
FORBIDDEN_THIRD_PARTY_DOMAINS = (
    "gsmarena.com",
    "lesnumeriques.com",
    "frandroid.com",
    "kimovil.com",
    "versus.com",
    "nanoreview.net",
)


def atomic_write_text(target: Path, content: str, encoding: str = "utf-8") -> None:
    """Atomically write text to target using a same-directory temporary file."""
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp_", suffix=target.suffix or ".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline="") as fw:
            fw.write(content)
        os.replace(tmp_name, target)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise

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


def esc_text(value: Any) -> str:
    """Escape text for safe HTML element bodies (&, <, >) while preserving natural apostrophes."""
    return html_lib.escape(str(value if value is not None else ""), quote=False)


def esc_attr(value: Any) -> str:
    """Escape text for safe HTML attribute values (&, <, >, ", ')."""
    return html_lib.escape(str(value if value is not None else ""), quote=True)


def esc_comment(value: Any) -> str:
    """Prevent HTML comment breakout (--> or <!--) and escape angle brackets inside metadata comments."""
    s = str(value if value is not None else "").replace("\r", " ").replace("\n", " ")
    s = s.replace("<!--", "").replace("-->", "").replace("--", "- -")
    return html_lib.escape(s, quote=False).strip()


def sanitize_url(url: Any, allow_hash: bool = False, fallback: str = "#") -> str:
    """Allow only safe http(s) URLs (no backslashes, credentials, control chars) and escape for href attributes."""
    raw = str(url or "").strip()
    if allow_hash and raw == "#":
        return "#"
    if not raw or any(ch in raw for ch in ('"', "'", "<", ">", "\\", " ", "\t", "\r", "\n")):
        return fallback
    if any(ord(ch) < 32 for ch in raw):
        return fallback
    try:
        parsed = urlparse(raw)
    except ValueError:
        return fallback
    host = (parsed.hostname or "").lower()
    if (
        parsed.scheme.lower() not in ("http", "https")
        or not host
        or "." not in host
        or parsed.username is not None
        or parsed.password is not None
    ):
        return fallback
    return esc_attr(raw)


def validate_safe_slug(raw_slug: str) -> str:
    """Reject path traversal characters and enforce a safe filename slug."""
    s = str(raw_slug or "").strip()
    if not s or not SAFE_SLUG_RE.match(s) or ".." in s:
        raise ValueError(
            f"Unsafe or invalid product slug '{raw_slug}'. Allowed characters: letters, digits, '-' and '_' (no paths)."
        )
    return s


def sanitize_value(value: Any, lang: str = "en") -> str:
    raw = str(value).strip() if value is not None else ""
    if raw.upper() in {"", "N/A", "NA", "N/D", "NONE", "NULL", "TBD", "UNKNOWN", "NON DISPONIBLE", "INCONNU"}:
        return "Non communiquée" if lang == "fr" else "Not specified by manufacturer"
    return raw


def convert_weight_to_kg(weight_str: str, group: str = "tech") -> str:
    """
    Optional, strictly unit-aware weight converter.
    - Returns "" when weight is empty, placeholder, composite/multi-unit (e.g. '11 kg / 28 kg'),
      or lacks an explicit unit (never guesses unitless numbers to avoid corrupting laptops/appliances).
    - Converts explicit kg, g, lb/lbs, and oz values (> 0) cleanly into 'X.XXX kg'.
    """
    if not weight_str:
        return ""
    clean = str(weight_str).lower().replace("\xa0", " ").strip()
    if any(
        tok in clean
        for tok in ("n/a", "not applicable", "non applicable", "none", "not specified", "non communiqué", "non communique")
    ):
        return ""
    # Do not mangle multi-unit / composite weights (e.g. split AC indoor/outdoor or range)
    if "/" in clean or "+" in clean:
        return ""
    nums = re.findall(r"-?\d+(?:[.,]\d+)?", clean)
    if len(nums) != 1:
        return ""
    val = float(nums[0].replace(",", "."))
    if val <= 0:
        return ""

    if re.search(r"(?:\d|\s)(kg|kilo|kilogram|kilograms|kilogramme|kilogrammes)\b", clean):
        kg = val
    elif re.search(r"(?:\d|\s)(g|gr|gram|grams|gramme|grammes)\b", clean) or (clean.endswith("g") and not clean.endswith("kg")):
        kg = val / 1000.0
    elif re.search(r"(?:\d|\s)(lb|lbs|pound|pounds)\b", clean):
        kg = val * 0.45359237
    elif re.search(r"(?:\d|\s)(oz|ounce|ounces)\b", clean):
        kg = val * 0.028349523125
    else:
        return ""
    return f"{kg:.3f}".rstrip("0").rstrip(".") + " kg"


def detect_group(data: Dict[str, Any]) -> str:
    if str(data.get("template_group", "")).upper() == "APPLIANCE" or str(data.get("product_type", "")).lower() == "appliance":
        return "appliance"
    return "tech"


def detect_lang(data: Dict[str, Any]) -> str:
    meta_lang = str(data.get("generation_metadata", {}).get("language", "")).strip().lower()
    if meta_lang.startswith("fr"):
        return "fr"
    if meta_lang.startswith("en"):
        return "en"
    sample = str(data.get("long_description", {}).get("intro_paragraph", "")).lower()
    fr_hits = len(re.findall(r"\b(le|la|les|des|une|pour|avec|dans|est|votre)\b", sample))
    en_hits = len(re.findall(r"\b(the|and|with|for|this|that|your|from|is|are)\b", sample))
    return "fr" if fr_hits > en_hits else "en"


def extract_brand_model(data: Dict[str, Any]) -> Tuple[str, str, str]:
    meta = data.get("metadata", {})
    ident = data.get("product_identity", {})
    brand = str(ident.get("brand") or meta.get("target_brand") or "Brand").strip()
    model = str(ident.get("commercial_name") or meta.get("target_model") or "Model").strip()
    full_model = model if model.lower().startswith(brand.lower()) else f"{brand} {model}"
    return brand, model, full_model


def clean_html_for_csv(html_content: str) -> str:
    html_content = re.sub(r"<!--.*?-->", "", html_content, flags=re.DOTALL)
    html_content = html_content.replace("\n", " ").replace("\r", " ").replace("\t", " ")
    return re.sub(r"\s+", " ", html_content).strip()


def resolve_seo(data: Dict[str, Any], store_name: str, lang: str) -> Tuple[str, str, str, List[str]]:
    _, _, full_model = extract_brand_model(data)
    ld_seo = data.get("long_description", {}).get("seo", {}) or {}
    sd_seo = data.get("short_description", {}).get("seo", {}) or {}
    root_seo = data.get("seo", {}) or {}

    title = str(ld_seo.get("meta_title") or root_seo.get("meta_title") or sd_seo.get("meta_title") or "").strip()
    if not title:
        title = f"{full_model} | {store_name}" if store_name else full_model

    desc = str(ld_seo.get("meta_description") or root_seo.get("meta_description") or sd_seo.get("meta_description") or "").strip()
    if not desc:
        if lang == "fr":
            desc = f"Découvrez le {full_model} et ses caractéristiques techniques complètes."
        else:
            desc = f"Explore the {full_model} with verified technical specifications and daily performance highlights."

    focus_kw = str(ld_seo.get("focus_keyword") or root_seo.get("focus_keyword") or full_model).strip()
    lsi_kws = ld_seo.get("lsi_keywords") or root_seo.get("lsi_keywords") or []
    if isinstance(lsi_kws, str):
        lsi_kws = [x.strip() for x in lsi_kws.split(",") if x.strip()]
    return title, desc, focus_kw, list(lsi_kws)


def build_short_html(data: Dict[str, Any], store_name: str = "") -> str:
    sd = data.get("short_description", {}) or {}
    ld = data.get("long_description", {}) or {}
    lang = detect_lang(data)
    _, model, full_model = extract_brand_model(data)

    brand_line = str(sd.get("brand_line") or sd.get("title_format") or "").strip()
    hook = str(sd.get("hook") or "").strip()
    teaser = str(sd.get("synthesis_paragraph") or sd.get("teaser") or sd.get("text") or "").strip()
    features = sd.get("top_features_detailed") or sd.get("features") or ld.get("experience_box", {}).get("items", []) or []

    if not hook:
        if brand_line and "TAGLINE" not in brand_line:
            if model.lower() in brand_line.lower() or full_model.lower() in brand_line.lower():
                hook = brand_line
            else:
                hook = f"{full_model} : {brand_line}"
        else:
            hook = f"{full_model} : Key Highlights" if lang == "en" else f"{full_model} : Points Clés"

    lines = [f"<p><strong>{esc_text(hook)}</strong></p>"]
    if teaser:
        lines.append(f"<p>{esc_text(teaser)}</p>")

    if features:
        ul_lines = ["<ul>"]
        for feat in features:
            if isinstance(feat, dict):
                f_name = str(feat.get("feature", "")).strip()
                f_ben = str(feat.get("benefice") or feat.get("benefit") or "").strip()
                if f_name and f_ben:
                    suffix = "" if f_ben.endswith(".") else "."
                    ul_lines.append(f"  <li><strong>{esc_text(f_name)} :</strong> {esc_text(f_ben)}{suffix}</li>")
                elif f_name:
                    ul_lines.append(f"  <li><strong>{esc_text(f_name)}</strong></li>")
            elif isinstance(feat, str) and feat.strip():
                ul_lines.append(f"  <li>{esc_text(feat.strip())}</li>")
        ul_lines.append("</ul>")
        lines.append("\n".join(ul_lines))

    slogan = str(sd.get("slogan_final", "")).strip()
    if slogan:
        lines.append(f"<p><em>{esc_text(slogan)}</em></p>")

    seo_title, meta_desc, focus_kw, lsi_kws = resolve_seo(data, store_name, lang)
    sd_seo = sd.get("seo", {}) or {}
    short_title = esc_comment(sd_seo.get("meta_title") or seo_title)
    short_desc = esc_comment(sd_seo.get("meta_description") or meta_desc)

    lines.append(f"<!-- AIOSEO METADATA:\nSEO Title: {short_title}\nMeta Description: {short_desc}\n-->")
    if lsi_kws:
        safe_lsi = ", ".join(esc_comment(k) for k in lsi_kws)
        lines.append(f"<!-- KEYWORDS:\nFocus Keyword: {esc_comment(focus_kw)}\nLSI Keywords: {safe_lsi}\n-->")

    return "\n\n".join(lines) + "\n"


def render_experience_box(box: Dict[str, Any], energy_label: str, energy_rating: str, show_energy: bool, t: Dict[str, str]) -> str:
    box_title = esc_text(str(box.get("box_title", "")).strip())
    items = box.get("items", []) or []
    mode = t["box_mode"]
    e_label = esc_text(energy_label)
    e_rating = esc_text(energy_rating)

    energy_block = ""
    if show_energy and e_rating:
        if mode == "light-grid":
            energy_block = f'\n    <div style="margin-top: 18px; padding-top: 12px; border-top: 1px solid {t["border_light"]}; font-size: 12px; color: {t["text_muted"]};">{e_label} : <strong style="color: {t["text_main"]};">{e_rating}</strong></div>'
        elif mode == "tinted-grid":
            energy_block = f'\n    <div style="margin-top: 16px; padding-top: 10px; border-top: 1px dashed {t["accent_soft_border"]}; font-size: 12px; color: {t["accent_text"]};">{e_label} : <strong>{e_rating}</strong></div>'
        elif mode == "dark-grid":
            energy_block = f'\n    <div style="margin-top: 18px; padding-top: 12px; border-top: 1px solid #27272a; font-size: 12px; color: #a1a1aa;">{e_label} : <strong style="color: {t["accent"]};">{e_rating}</strong></div>'
        else:
            energy_block = f'\n    <div style="margin-top: 18px; padding-top: 14px; border-top: 1px dashed rgba(255,255,255,0.18); font-size: 0.92em; font-weight: 700; color: {t["accent"]};">{e_label} : <span style="color: #ffffff;">{e_rating}</span></div>'

    li_html: List[str] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        feat = esc_text(str(item.get("feature", "")).strip())
        raw_ben = str(item.get("benefice") or item.get("benefit") or "").strip()
        ben = esc_text(raw_ben)
        suffix = "" if raw_ben.endswith(".") else "."
        if mode == "light-grid":
            li_html.append(
                f'      <li style="list-style: none !important; padding-left: 14px; border-left: 2px solid {t["accent"]}; font-size: 14px; color: {t["text_body"]};"><strong style="display: block; color: {t["text_main"]}; font-weight: 600; margin-bottom: 2px;">{feat}</strong>{ben}{suffix}</li>'
            )
        elif mode == "tinted-grid":
            li_html.append(
                f'      <li style="list-style: none !important; font-size: 14px; color: {t["text_body"]};"><span style="color: {t["accent_text"]}; font-weight: 700; margin-right: 6px;">&#9679;</span><strong style="color: {t["text_main"]};">{feat}</strong> — {ben}{suffix}</li>'
            )
        elif mode == "dark-grid":
            li_html.append(
                f'      <li style="list-style: none !important; font-size: 14px; color: #d4d4d8;"><strong style="display: block; color: #ffffff; margin-bottom: 2px;">{feat}</strong>{ben}{suffix}</li>'
            )
        else:
            li_html.append(
                f'      <li style="list-style: none !important; margin-bottom: 10px;"><strong>{feat}</strong> — {ben}{suffix}</li>'
            )

    items_joined = "\n".join(li_html)
    if mode == "light-grid":
        return (
            f'  <div class="experience-box" style="background-color: #f8fafc; border: 1px solid {t["border_light"]}; border-radius: 14px; padding: 24px 26px; margin: 0 0 32px 0;">\n'
            f'    <p style="margin: 0 0 16px 0; font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.12em; color: {t["accent_text"]};">{box_title}</p>\n'
            f'    <ul style="list-style: none !important; padding: 0; margin: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px 24px;">\n'
            f'{items_joined}\n'
            f'    </ul>{energy_block}\n'
            f'  </div>'
        )
    if mode == "tinted-grid":
        return (
            f'  <div class="experience-box" style="background-color: {t["accent_soft_bg"]}; border: 1px solid {t["accent_soft_border"]}; border-radius: 14px; padding: 24px 26px; margin: 0 0 32px 0;">\n'
            f'    <p style="margin: 0 0 14px 0; font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.1em; color: {t["accent_text"]};">{box_title}</p>\n'
            f'    <ul style="list-style: none !important; padding: 0; margin: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px 22px;">\n'
            f'{items_joined}\n'
            f'    </ul>{energy_block}\n'
            f'  </div>'
        )
    if mode == "dark-grid":
        return (
            f'  <div class="experience-box" style="background-color: #18181b; color: #f4f4f5; border-radius: 14px; padding: 26px 28px; margin: 0 0 34px 0; border-top: 3px solid {t["accent"]};">\n'
            f'    <p style="margin: 0 0 16px 0; font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.14em; color: {t["accent"]};">{box_title}</p>\n'
            f'    <ul style="list-style: none !important; padding: 0; margin: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px 24px;">\n'
            f'{items_joined}\n'
            f'    </ul>{energy_block}\n'
            f'  </div>'
        )
    return (
        f'  <div class="experience-box" style="background-color: #1d1d1f; color: #ffffff; border-radius: 16px; padding: 30px; margin: 30px 0; box-shadow: 0 8px 24px rgba(0,0,0,0.08);">\n'
        f'    <p style="margin: 0 0 18px 0;"><strong style="color: {t["accent"]}; text-transform: uppercase; letter-spacing: 2px; font-size: 0.95em; font-weight: 700;">{box_title}</strong></p>\n'
        f'    <ul style="list-style: none !important; padding-left: 0; margin: 0; color: #ffffff;">\n'
        f'{items_joined}\n'
        f'    </ul>{energy_block}\n'
        f'  </div>'
    )


def render_editorial_sections(sections: List[Dict[str, Any]], t: Dict[str, str]) -> str:
    body_p_style = f"font-size: 15.5px; line-height: 1.75; color: {t['text_body']}; margin: 0 0 16px 0;"
    blocks: List[str] = []
    for idx, sec in enumerate(sections):
        if not isinstance(sec, dict):
            continue
        title = esc_text(str(sec.get("h2_title", "")).strip())
        if title:
            if t["h2_mode"] == "underline":
                blocks.append(
                    f'  <h2 style="font-size: clamp(18px, 3vw, 24px); font-weight: 700; color: {t["text_main"]}; margin: 38px 0 14px 0; padding-bottom: 8px; border-bottom: 2px solid {t["accent_soft_border"]};">{title}</h2>'
                )
            elif t["h2_mode"] == "numbered":
                num = f"{idx + 1:02d}"
                blocks.append(
                    f'  <h2 style="font-size: clamp(18px, 3vw, 24px); font-weight: 700; color: {t["text_main"]}; margin: 38px 0 14px 0; border-bottom: 1px solid {t["border_light"]}; padding-bottom: 10px;"><span style="font-size: 13px; font-weight: 700; color: {t["accent_text"]}; margin-right: 10px;">{num}</span>{title}</h2>'
                )
            else:
                bar_w = "5px" if t["h2_mode"] == "left-bar-thick" else "3px"
                blocks.append(
                    f'  <h2 style="font-size: clamp(18px, 3vw, 25px); font-weight: 700; color: {t["text_main"]}; margin: 38px 0 14px 0; padding-left: 14px; border-left: {bar_w} solid {t["accent"]};">{title}</h2>'
                )
        for p in sec.get("paragraphs", []):
            if isinstance(p, str) and p.strip():
                blocks.append(f'  <p style="{body_p_style}">{esc_text(p.strip())}</p>')
    return "\n\n".join(blocks)


def render_specs_table_html(specs_obj: Dict[str, Any], group: str, lang: str, t: Dict[str, str]) -> str:
    if not isinstance(specs_obj, dict):
        return ""

    sections = list(specs_obj.get("sections", []))
    if not sections:
        for k, v in specs_obj.items():
            if k in ("header", "footer", "disclaimer", "sources", "title", "column_widths", "column_headers"):
                continue
            if isinstance(v, dict):
                rows = [{"label": str(rk), "valeur": str(rv)} for rk, rv in v.items()]
                if rows:
                    sections.append({"name": k.replace("_", " ").title(), "rows": rows})

    if not sections:
        return ""

    if group == "appliance":
        default_widths = ["30%", "30%", "40%"]
        default_headers = ["Catégorie", "Caractéristique", "Détails"] if lang == "fr" else ["Category", "Feature", "Details"]
    else:
        default_widths = ["22%", "28%", "50%"]
        default_headers = ["Spécifications", "Caractéristique", "Détails"] if lang == "fr" else ["Specifications", "Feature", "Details"]

    raw_widths = specs_obj.get("column_widths", default_widths)
    if not isinstance(raw_widths, list) or len(raw_widths) != 3:
        raw_widths = default_widths
    col_widths = [
        str(w).strip() if SAFE_WIDTH_RE.match(str(w).strip()) else dw
        for w, dw in zip(raw_widths, default_widths)
    ]
    raw_headers = specs_obj.get("column_headers", default_headers)
    col_headers = raw_headers if isinstance(raw_headers, list) and len(raw_headers) == 3 else default_headers

    sec_border = (
        "2px solid #cbd5e1"
        if t["name"] == "editorial-slate"
        else (f"2px solid {t['accent_soft_border']}" if t["name"] == "nordic-emerald" else f"2px solid {t['accent']}")
    )

    out = [
        f'    <div class="specs-table-wrapper" style="overflow-x: auto; -webkit-overflow-scrolling: touch; width: 100%; max-width: 100%; border: 1px solid {t["border_light"]}; border-radius: 12px; margin: 20px 0;">',
        '    <table class="product-specs-table" style="width: 100%; min-width: 480px; border-collapse: collapse; background: #ffffff;">',
        "        <thead>",
        f'            <tr style="background-color: {t["table_head_bg"]}; color: {t["table_head_fg"]};">',
    ]
    for hdr, width in zip(col_headers, col_widths):
        out.append(
            f'                <th style="background-color: {t["table_head_bg"]}; color: {t["table_head_fg"]}; padding: 12px 14px; text-align: left; font-weight: 600; font-size: 13px; width: {width}; overflow-wrap: break-word; word-wrap: break-word;">{esc_text(hdr)}</th>'
        )
    out.extend(["            </tr>", "        </thead>", "        <tbody>"])

    valid_sections = []
    for sec in sections:
        if not isinstance(sec, dict):
            continue
        dict_rows = [r for r in (sec.get("rows") or []) if isinstance(r, dict)]
        if dict_rows:
            valid_sections.append((esc_text(str(sec.get("name", "")).strip()), dict_rows))

    total_sec = len(valid_sections)
    for sec_idx, (sec_name, rows) in enumerate(valid_sections):
        rowspan = len(rows)
        border_top = f" border-top: {sec_border};" if sec_idx > 0 else ""
        for r_idx, row in enumerate(rows):
            label = esc_text(str(row.get("label", "")).strip())
            val = esc_text(sanitize_value(row.get("valeur") if "valeur" in row else row.get("value", ""), lang))
            bg = "#ffffff" if r_idx % 2 == 0 else t["row_alt"]
            is_last = (sec_idx == total_sec - 1) and (r_idx == rowspan - 1)
            border_bottom = "" if is_last else f" border-bottom: 1px solid {t['border_light']};"
            tr_style = f"background-color: {bg};{border_bottom}{border_top if r_idx == 0 else ''}"
            out.append(f'            <tr style="{tr_style}">')
            if r_idx == 0:
                out.append(
                    f'                <td rowspan="{rowspan}" style="background-color: {t["table_cat_bg"]}; padding: 12px 14px; vertical-align: top; font-weight: 600; color: {t["accent_text"]}; font-size: 13px; overflow-wrap: break-word; word-wrap: break-word;">{sec_name}</td>'
                )
            out.append(
                f'                <td style="padding: 11px 14px; color: {t["text_muted"]}; font-size: 13px; overflow-wrap: break-word; word-wrap: break-word;">{label}</td>'
            )
            out.append(
                f'                <td style="padding: 11px 14px; color: {t["text_main"]}; font-size: 13.5px; overflow-wrap: break-word; word-wrap: break-word;">{val}</td>'
            )
            out.append("            </tr>")

    out.extend(["        </tbody>", "    </table>", "    </div>"])
    return "\n".join(out)


def _collect_sources(data: Dict[str, Any], full_specs: Dict[str, Any], brand: str, full_model: str, lang: str) -> List[Dict[str, str]]:
    candidates: List[Dict[str, str]] = []
    for src_list in (
        full_specs.get("footer", {}).get("sources", []) if isinstance(full_specs, dict) else [],
        data.get("sources", []),
        data.get("sourcing", {}).get("specs_sources", []),
    ):
        for s in src_list or []:
            if isinstance(s, dict):
                raw_u = str(s.get("url", "")).strip()
                if any(dom in raw_u.lower() for dom in FORBIDDEN_THIRD_PARTY_DOMAINS):
                    continue
                safe_url = sanitize_url(raw_u, allow_hash=False, fallback="")
                name = str(s.get("name", "")).strip()
                if safe_url and not any(safe_url == c["url"] for c in candidates):
                    candidates.append({"name": name or "Source", "url": safe_url})

    q_model = quote_plus(full_model.strip())
    fallbacks = [
        {"name": f"{brand} Official Store", "url": f"https://www.google.com/search?q={q_model}+official"},
        {"name": "Recherche Générique" if lang == "fr" else "Generic Web Search", "url": f"https://www.google.com/search?q={q_model}"},
        {"name": "Recherche Spécialisée IA" if lang == "fr" else "Technical Specifications Search", "url": f"https://www.google.com/search?q={q_model}+specifications"},
    ]
    for fb in fallbacks:
        if len(candidates) >= 3:
            break
        if not any(fb["url"] == c["url"] for c in candidates):
            candidates.append(fb)
    return candidates[:3]


def build_long_html(
    data: Dict[str, Any],
    store_name: str = "",
    store_url: str = "",
    cta_label: str = "",
    with_cta: Optional[bool] = None,
    theme: Optional[str] = None,
    accent_color: Optional[str] = None,
    theme_config_path: Path = theme_registry.DEFAULT_CONFIG_PATH,
) -> str:
    group = detect_group(data)
    lang = detect_lang(data)
    brand, _, full_model = extract_brand_model(data)
    ld = data.get("long_description", {}) or {}

    t, cta_enabled = theme_registry.resolve_theme_options(
        cli_theme=theme,
        cli_accent=accent_color,
        cli_with_cta=with_cta,
        json_meta=data.get("generation_metadata"),
        config_path=theme_config_path,
    )

    if group == "appliance":
        tpl_path = TEMPLATES_APPLIANCE_DIR / "TEMPLATE_APPLIANCE_LONG.html"
        if not tpl_path.exists():
            tpl_path = TEMPLATES_TECH_DIR / "TEMPLATE_APPLIANCE_LONG.html"
    else:
        tpl_path = TEMPLATES_TECH_DIR / "TEMPLATE_LONG.html"
    if not tpl_path.exists():
        raise FileNotFoundError(f"HTML template not found: {tpl_path}")
    html = tpl_path.read_text(encoding="utf-8")

    # Container, H1, Intro styles
    style_container = (
        f"font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; "
        f"color: {t['text_main']}; line-height: 1.65; max-width: 100%; margin: 0 auto; padding: 32px 20px;"
    )
    style_h1 = (
        f"font-size: clamp(22px, 4.5vw, 36px); font-weight: 800; line-height: 1.22; "
        f"letter-spacing: -0.02em; margin: 0 0 24px 0; color: {t['text_main']}; text-align: {t['h1_align']};"
    )
    style_intro_p = f"font-size: clamp(16px, 2.2vw, 18px); line-height: 1.75; margin: 0 0 34px 0; color: {t['text_body']};"

    # Experience box
    energy_label = "Efficacité Énergétique" if lang == "fr" else "Energy Rating"
    energy_rating = str(data.get("energy_rating") or ("Voir sur emballage constructeur" if lang == "fr" else "See manufacturer packaging")).strip()
    box_html = render_experience_box(
        ld.get("experience_box", {}) or {},
        energy_label=energy_label,
        energy_rating=energy_rating,
        show_energy=(group != "appliance"),
        t=t,
    )

    # Editorial sections
    editorial_sections_html = render_editorial_sections(ld.get("sections", []), t)

    # Specs header & table
    specs_obj = ld.get("full_specs_table") if group == "appliance" and ld.get("full_specs_table") else (ld.get("full_specs") or data.get("full_specs") or {})
    full_specs_meta = ld.get("full_specs") or {}

    if group == "appliance":
        specs_title = str(specs_obj.get("title") or (f"Fiche Technique Complète : {full_model}" if lang == "fr" else f"Full Technical Specifications: {full_model}"))
        specs_subtitle = ""
    else:
        hdr = specs_obj.get("header", {}) if isinstance(specs_obj, dict) else {}
        specs_title = str(hdr.get("title") or (f"Fiche Technique : {full_model}" if lang == "fr" else f"Technical Specifications: {full_model}"))
        specs_subtitle = str(hdr.get("subtitle") or (f"Spécifications matérielles du {full_model}." if lang == "fr" else f"Hardware specifications of the {full_model}."))

    specs_header_html = (
        f'    <div style="margin-bottom: 18px; border-bottom: 1px solid {t["border_light"]}; padding-bottom: 12px;">\n'
        f'      <h2 style="font-size: clamp(1.25em, 3vw, 1.65em); font-weight: 700; margin: 0 0 6px 0; letter-spacing: -0.015em; color: {t["text_main"]};">{esc_text(specs_title)}</h2>'
    )
    if specs_subtitle:
        specs_header_html += f'\n      <p style="font-size: 0.92em; color: {t["text_muted"]}; line-height: 1.5; max-width: 800px; margin: 0;">{esc_text(specs_subtitle)}</p>'
    specs_header_html += "\n    </div>"

    # Sources & disclaimer
    sources = _collect_sources(data, full_specs_meta if isinstance(full_specs_meta, dict) else specs_obj, brand, full_model, lang)
    sources_links = " &bull;\n      ".join(
        f'<a href="{s["url"]}" target="_blank" rel="noopener noreferrer" style="color: {t["accent_text"]}; text-decoration: none; margin: 0 8px;">{esc_text(s["name"])}</a>'
        for s in sources
    )
    sources_label = "Sources & Crédibilité" if lang == "fr" else "Sources & Verification"
    disclaimer = ""
    if isinstance(full_specs_meta, dict):
        disclaimer = str(full_specs_meta.get("footer", {}).get("disclaimer", "")).strip()
    if not disclaimer and isinstance(specs_obj, dict):
        disclaimer = str(specs_obj.get("footer", {}).get("disclaimer", "")).strip()
    if not disclaimer:
        disclaimer = DEFAULT_DISCLAIMER_FR if lang == "fr" else DEFAULT_DISCLAIMER_EN

    sources_footer_html = (
        f'    <div style="font-size: 0.8em; color: {t["text_muted"]}; margin-top: 24px; text-align: center; border-top: 1px solid {t["border_light"]}; padding-top: 16px;">\n'
        f'      <strong>{esc_text(sources_label)} :</strong>\n'
        f'      {sources_links}\n'
        f'      <br>\n'
        f'      <span style="font-style: italic; display: block; margin-top: 8px;">{esc_text(disclaimer)}</span>\n'
        f'    </div>'
    )

    # Optional CTA block (OFF by default)
    cta = ld.get("cta", {}) or {}
    cta_block_html = ""
    if cta_enabled:
        cta_top_url = sanitize_url(cta.get("top_link") or "#", allow_hash=True, fallback="#")
        cta_top_label = esc_text(str(cta.get("top_label") or ("Remonter pour commander" if lang == "fr" else "Back to top to order")).strip())
        cta_store_url = sanitize_url(store_url or cta.get("store_link") or cta.get("boutiques_link") or "#", allow_hash=True, fallback="#")
        cta_store_label = esc_text(
            str(cta_label or cta.get("store_label") or cta.get("boutiques_label") or ("Voir la boutique" if lang == "fr" else "Visit Official Store")).strip()
        )
        cta_block_html = (
            '  <div class="product-cta-block" style="display: flex; gap: 14px; justify-content: center; margin: 28px 0; flex-wrap: wrap;">\n'
            f'    <a style="background-color: {t["accent"]}; color: {t["accent_on_bg"]} !important; padding: 14px 28px; text-decoration: none; border-radius: {t["cta_radius"]}; font-weight: 600; text-align: center; flex-grow: 1; max-width: 290px;" href="{cta_top_url}">{cta_top_label}</a>\n'
            f'    <a style="background-color: {t["text_main"]}; color: #ffffff !important; padding: 14px 28px; text-decoration: none; border-radius: {t["cta_radius"]}; font-weight: 600; text-align: center; flex-grow: 1; max-width: 290px;" href="{cta_store_url}">{cta_store_label}</a>\n'
            '  </div>'
        )

    seo_title, meta_desc, focus_kw, lsi_kws = resolve_seo(data, store_name, lang)

    replacements = {
        "<!-- STYLE_CONTAINER -->": style_container,
        "<!-- STYLE_H1 -->": style_h1,
        "<!-- TITRE_H1 -->": esc_text(str(ld.get("h1", full_model)).strip()),
        "<!-- EXPERIENCE_BOX_BLOCK -->": box_html,
        "<!-- STYLE_INTRO_P -->": style_intro_p,
        "<!-- INTRO_PARAGRAPHE -->": esc_text(str(ld.get("intro_paragraph", "")).strip()),
        "<!-- EDITORIAL_SECTIONS -->": editorial_sections_html,
        "<!-- SPECS_HEADER_BLOCK -->": specs_header_html,
        "<!-- DYNAMIC_SPECS_TABLE -->": render_specs_table_html(specs_obj, group, lang, t),
        "<!-- SOURCES_FOOTER_BLOCK -->": sources_footer_html,
        "<!-- CTA_BLOCK -->": cta_block_html,
        "<!-- SEO_TITLE -->": esc_comment(seo_title),
        "<!-- SEO_META_DESC -->": esc_comment(meta_desc),
        "<!-- SEO_FOCUS_KEYWORD -->": esc_comment(focus_kw),
        "<!-- SEO_LSI_KEYWORDS -->": ", ".join(esc_comment(k) for k in lsi_kws),
    }

    for token, val in replacements.items():
        html = html.replace(token, val)

    orphans = [
        o
        for o in re.findall(
            r"<!-- ((?:STYLE_|SPEC_|VAR_|SECTION_|EDITORIAL_|EXPERIENCE_BOX_BLOCK|BOX_|TITRE_|INTRO_|CTA_BLOCK|SEO_|DYNAMIC_|SOURCES_|ENERGY_)[A-Z0-9_]*) -->",
            html,
        )
        if not o.endswith(("_START", "_END"))
    ]
    if orphans:
        raise ValueError(f"Unreplaced HTML placeholders remaining: {orphans}")

    return html


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile Parent Product JSON into themed LONG + SHORT HTML (V4.4).")
    parser.add_argument("--data", required=True, help="Path to validated Parent Product JSON.")
    parser.add_argument("--outdir", required=True, help="Output directory for generated HTML files.")
    parser.add_argument("--modele", required=True, help="Safe product slug (e.g., acme-x1-pro).")
    parser.add_argument("--store-name", default="", help="Optional store name fallback for SEO metadata.")
    parser.add_argument("--store-url", default="", help="Optional override for secondary CTA store URL.")
    parser.add_argument("--cta-label", default="", help="Optional override for secondary CTA label.")
    parser.add_argument("--theme", default=None, choices=list(theme_registry.AVAILABLE_THEMES), help="Visual template theme.")
    parser.add_argument("--accent-color", default=None, help="Custom brand accent color in #RRGGBB hex format.")
    parser.add_argument("--with-cta", action="store_true", help="Force-enable bottom CTA buttons.")
    parser.add_argument("--no-cta", action="store_true", help="Force-disable bottom CTA buttons.")
    parser.add_argument("--theme-config", default=str(theme_registry.DEFAULT_CONFIG_PATH), help="Optional path to theme_config.json.")
    parser.add_argument("--serie", default="", help="Optional legacy series slug (accepted for compatibility).")
    parser.add_argument("--skip-validation", action="store_true", help="Accepted for legacy caller compatibility.")
    parser.add_argument("--no-csv", action="store_true", help="Accepted for legacy caller compatibility (HTML-only build).")
    args = parser.parse_args()

    try:
        safe_modele = validate_safe_slug(args.modele)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)

    data_path = Path(args.data)
    if not data_path.is_file():
        print(f"[ERROR] Input JSON not found: {data_path}", file=sys.stderr)
        sys.exit(2)
    if data_path.stat().st_size > MAX_FILE_BYTES:
        print(f"[ERROR] Input JSON exceeds max size ({MAX_FILE_BYTES} bytes).", file=sys.stderr)
        sys.exit(1)

    cta_override: Optional[bool] = True if args.with_cta else (False if args.no_cta else None)
    data = json.loads(data_path.read_text(encoding="utf-8"))
    group = detect_group(data)
    outdir = Path(args.outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)

    cfg_path = Path(args.theme_config)
    t_tokens, eff_cta = theme_registry.resolve_theme_options(
        cli_theme=args.theme,
        cli_accent=args.accent_color,
        cli_with_cta=cta_override,
        json_meta=data.get("generation_metadata"),
        config_path=cfg_path,
    )

    short_html = build_short_html(data, store_name=args.store_name)
    long_html = build_long_html(
        data,
        store_name=args.store_name,
        store_url=args.store_url,
        cta_label=args.cta_label,
        with_cta=cta_override,
        theme=args.theme,
        accent_color=args.accent_color,
        theme_config_path=cfg_path,
    )

    short_path = (outdir / f"short-{safe_modele}.html").resolve()
    long_path = (outdir / f"long-{safe_modele}.html").resolve()
    if outdir not in short_path.parents or outdir not in long_path.parents:
        print("[ERROR] Output path escapes target directory.", file=sys.stderr)
        sys.exit(1)

    atomic_write_text(short_path, short_html, encoding="utf-8")
    atomic_write_text(long_path, long_html, encoding="utf-8")

    print(f"[OK] Generated {short_path}")
    print(f"[OK] Generated {long_path} (group={group.upper()}, theme={t_tokens['name']}, accent={t_tokens['accent']}, cta={'ON' if eff_cta else 'OFF'})")


if __name__ == "__main__":
    main()
