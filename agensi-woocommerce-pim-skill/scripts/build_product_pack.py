#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_product_pack.py — Generic HTML Builder (LONG + SHORT only) from Parent Product JSON (V4).

Compiles a validated Parent Product JSON into:
  - short-<slug>.html (WooCommerce short description + SEO metadata comments)
  - long-<slug>.html  (WooCommerce long description with embedded full specifications table + CTA)

No separate specs-*.html file is generated (specifications are embedded inside long-*.html).

Usage:
  python scripts/build_product_pack.py --data "product-data/acme-phone.json" --outdir "out/acme-phone" --modele "acme-phone"
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_DIR = Path(__file__).resolve().parent
REFERENCE_HTML_DIR = SCRIPT_DIR.parent / "reference" / "html"

STYLE_H2 = (
    "font-size: clamp(20px, 3.5vw, 28px); font-weight: 700; color: #1d1d1f; "
    "margin-top: 50px; margin-bottom: 20px; border-left: 5px solid #ff4800; padding-left: 15px;"
)
STYLE_BODY_P = "font-size: 16px; line-height: 1.75; margin-bottom: 20px;"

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


def sanitize_value(value: Any, lang: str = "en") -> str:
    raw = str(value).strip() if value is not None else ""
    if raw.upper() in {"", "N/A", "NA", "N/D", "NONE", "NULL", "TBD", "UNKNOWN", "NON DISPONIBLE", "INCONNU"}:
        return "Non communiquée" if lang == "fr" else "Not specified by manufacturer"
    return raw


def convert_weight_to_kg(weight_str: str, group: str = "tech") -> str:
    if not weight_str:
        return ""
    clean = str(weight_str).lower().replace("\xa0", " ").strip()
    if any(tok in clean for tok in ("n/a", "not applicable", "non applicable", "none")):
        return ""
    m = re.search(r"(\d+(?:[.,]\d+)?)", clean)
    if not m:
        return weight_str
    val = float(m.group(1).replace(",", "."))
    if re.search(r"\b(kg|kilo|kilogram|kilograms|kilogramme|kilogrammes)\b", clean):
        kg = val
    elif re.search(r"\b(g|gr|gram|grams|gramme|grammes)\b", clean) or (clean.endswith("g") and not clean.endswith("kg")):
        kg = val / 1000.0
    elif group == "tech":
        kg = val / 1000.0 if val >= 2.0 else val
    else:
        kg = val / 1000.0 if val >= 1000.0 else val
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


def clean_html_for_csv(html: str) -> str:
    html = re.sub(r"<!--.*?-->", "", html, flags=re.DOTALL)
    html = html.replace("\n", " ").replace("\r", " ").replace("\t", " ")
    return re.sub(r"\s+", " ", html).strip()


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
    brand, model, full_model = extract_brand_model(data)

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

    lines = [f"<p><strong>{hook}</strong></p>"]
    if teaser:
        lines.append(f"<p>{teaser}</p>")

    if features:
        ul_lines = ["<ul>"]
        for feat in features:
            if isinstance(feat, dict):
                f_name = str(feat.get("feature", "")).strip()
                f_ben = str(feat.get("benefice") or feat.get("benefit") or "").strip()
                if f_name and f_ben:
                    suffix = "" if f_ben.endswith(".") else "."
                    ul_lines.append(f"  <li><strong>{f_name} :</strong> {f_ben}{suffix}</li>")
                elif f_name:
                    ul_lines.append(f"  <li><strong>{f_name}</strong></li>")
            elif isinstance(feat, str) and feat.strip():
                ul_lines.append(f"  <li>{feat.strip()}</li>")
        ul_lines.append("</ul>")
        lines.append("\n".join(ul_lines))

    slogan = str(sd.get("slogan_final", "")).strip()
    if slogan:
        lines.append(f"<p><em>{slogan}</em></p>")

    seo_title, meta_desc, focus_kw, lsi_kws = resolve_seo(data, store_name, lang)
    sd_seo = sd.get("seo", {}) or {}
    short_title = str(sd_seo.get("meta_title") or seo_title).strip()
    short_desc = str(sd_seo.get("meta_description") or meta_desc).strip()

    lines.append(f"<!-- AIOSEO METADATA:\nSEO Title: {short_title}\nMeta Description: {short_desc}\n-->")
    if lsi_kws:
        lines.append(f"<!-- KEYWORDS:\nFocus Keyword: {focus_kw}\nLSI Keywords: {', '.join(lsi_kws)}\n-->")

    return "\n\n".join(lines) + "\n"


def render_specs_table_html(specs_obj: Dict[str, Any], group: str, lang: str) -> str:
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
        col_widths = specs_obj.get("column_widths", ["30%", "30%", "40%"])
        default_headers = ["Catégorie", "Caractéristique", "Détails"] if lang == "fr" else ["Category", "Feature", "Details"]
    else:
        col_widths = specs_obj.get("column_widths", ["22%", "28%", "50%"])
        default_headers = ["Spécifications", "Caractéristique", "Détails"] if lang == "fr" else ["Specifications", "Feature", "Details"]
    col_headers = specs_obj.get("column_headers", default_headers)

    out = [
        '    <div class="specs-table-wrapper" style="overflow-x: auto; -webkit-overflow-scrolling: touch; width: 100%; max-width: 100%; border-radius: 12px; margin: 25px 0; box-shadow: 0 4px 12px rgba(0,0,0,0.06);">',
        '    <table class="product-specs-table" style="width: 100%; min-width: 480px; border-collapse: collapse; background: #ffffff;">',
        "        <thead>",
        "            <tr>",
    ]
    for hdr, width in zip(col_headers, col_widths):
        out.append(
            f'                <th style="background-color: #ff4800; color: #ffffff; padding: 13px 10px; text-align: left; font-weight: 600; font-size: 13px; width: {width}; overflow-wrap: break-word; word-wrap: break-word;">{hdr}</th>'
        )
    out.extend(["            </tr>", "        </thead>", "        <tbody>"])

    total_sec = len(sections)
    for sec_idx, sec in enumerate(sections):
        sec_name = str(sec.get("name", "")).strip()
        rows = sec.get("rows", [])
        if not rows:
            continue
        rowspan = len(rows)
        border_top = " border-top: 3px solid #ff4800;" if sec_idx > 0 else ""
        for r_idx, row in enumerate(rows):
            label = str(row.get("label", "")).strip()
            val = sanitize_value(row.get("valeur") if "valeur" in row else row.get("value", ""), lang)
            bg = "#ffffff" if r_idx % 2 == 0 else "#fbfbfb"
            is_last = (sec_idx == total_sec - 1) and (r_idx == rowspan - 1)
            border_bottom = "" if is_last else " border-bottom: 1px solid #f5f5f7;"
            tr_style = f"background-color: {bg};{border_bottom}{border_top if r_idx == 0 else ''}"
            out.append(f'            <tr style="{tr_style}">')
            if r_idx == 0:
                out.append(
                    f'                <td rowspan="{rowspan}" style="background-color: #f5f5f7; padding: 14px 10px; vertical-align: top; font-weight: 600; color: #ff4800; font-size: 13px; overflow-wrap: break-word; word-wrap: break-word;">{sec_name}</td>'
                )
            out.append(
                f'                <td style="padding: 11px 10px; color: #86868b; font-size: 13px; overflow-wrap: break-word; word-wrap: break-word;">{label}</td>'
            )
            out.append(
                f'                <td style="padding: 11px 10px; color: #1d1d1f; font-size: 13px; overflow-wrap: break-word; word-wrap: break-word;">{val}</td>'
            )
            out.append("            </tr>")

    out.extend(["        </tbody>", "    </table>", "    </div>"])
    return "\n".join(out)


def _collect_sources(data: Dict[str, Any], full_specs: Dict[str, Any], brand: str, full_model: str, lang: str) -> List[Dict[str, str]]:
    candidates = []
    for src_list in (
        full_specs.get("footer", {}).get("sources", []) if isinstance(full_specs, dict) else [],
        data.get("sources", []),
        data.get("sourcing", {}).get("specs_sources", []),
    ):
        for s in src_list or []:
            if isinstance(s, dict):
                url = str(s.get("url", "")).strip()
                name = str(s.get("name", "")).strip()
                if url.startswith(("http://", "https://")) and not any(url == c["url"] for c in candidates):
                    candidates.append({"name": name or "Source", "url": url})

    q_model = re.sub(r"\s+", "+", full_model.strip())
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
) -> str:
    group = detect_group(data)
    lang = detect_lang(data)
    brand, model, full_model = extract_brand_model(data)
    ld = data.get("long_description", {}) or {}

    tpl_name = "TEMPLATE_APPLIANCE_LONG.html" if group == "appliance" else "TEMPLATE_LONG.html"
    tpl_path = REFERENCE_HTML_DIR / tpl_name
    if not tpl_path.exists():
        raise FileNotFoundError(f"HTML template not found: {tpl_path}")
    html = tpl_path.read_text(encoding="utf-8")

    # Specs object
    specs_obj = ld.get("full_specs_table") if group == "appliance" and ld.get("full_specs_table") else (ld.get("full_specs") or data.get("full_specs") or {})
    full_specs_meta = ld.get("full_specs") or {}

    # Experience box items
    box = ld.get("experience_box", {}) or {}
    box_items_html = []
    for item in box.get("items", []):
        feat = str(item.get("feature", "")).strip()
        ben = str(item.get("benefice") or item.get("benefit") or "").strip()
        suffix = "" if ben.endswith(".") else "."
        box_items_html.append(
            f'      <li style="list-style: none !important; margin-bottom: 10px;"><strong>{feat}</strong> — {ben}{suffix}</li>'
        )

    # Dynamic H2 sections (supports 2 to 6 editorial sections with 1 to 3 paragraphs each)
    sections = ld.get("sections", [])
    editorial_blocks: List[str] = []
    for sec in sections:
        if not isinstance(sec, dict):
            continue
        h2_title = str(sec.get("h2_title", "")).strip()
        if h2_title:
            editorial_blocks.append(f'  <h2 style="{STYLE_H2}">{h2_title}</h2>')
        for p in sec.get("paragraphs", []):
            if isinstance(p, str) and p.strip():
                editorial_blocks.append(f'  <p style="{STYLE_BODY_P}">{p.strip()}</p>')
    editorial_sections_html = "\n\n".join(editorial_blocks)

    # Specs header
    if group == "appliance":
        specs_title = str(specs_obj.get("title") or (f"Fiche Technique Complète : {full_model}" if lang == "fr" else f"Full Technical Specifications: {full_model}"))
        specs_subtitle = ""
    else:
        hdr = specs_obj.get("header", {}) if isinstance(specs_obj, dict) else {}
        specs_title = str(hdr.get("title") or (f"Fiche Technique : {full_model}" if lang == "fr" else f"Technical Specifications: {full_model}"))
        specs_subtitle = str(hdr.get("subtitle") or (f"Spécifications matérielles du {full_model}." if lang == "fr" else f"Hardware specifications of the {full_model}."))

    # Sources & disclaimer
    sources = _collect_sources(data, full_specs_meta if isinstance(full_specs_meta, dict) else specs_obj, brand, full_model, lang)
    sources_html = " &bull;\n      ".join(
        f'<a href="{s["url"]}" style="color: #ff4800; text-decoration: none; margin: 0 8px;">{s["name"]}</a>'
        for s in sources
    )

    disclaimer = ""
    if isinstance(full_specs_meta, dict):
        disclaimer = str(full_specs_meta.get("footer", {}).get("disclaimer", "")).strip()
    if not disclaimer and isinstance(specs_obj, dict):
        disclaimer = str(specs_obj.get("footer", {}).get("disclaimer", "")).strip()
    if not disclaimer:
        disclaimer = DEFAULT_DISCLAIMER_FR if lang == "fr" else DEFAULT_DISCLAIMER_EN

    # CTA
    cta = ld.get("cta", {}) or {}
    cta_top_url = str(cta.get("top_link") or "#").strip()
    cta_top_label = str(cta.get("top_label") or ("Remonter pour commander" if lang == "fr" else "Back to top to order")).strip()
    cta_store_url = str(store_url or cta.get("store_link") or cta.get("boutiques_link") or "#").strip()
    cta_store_label = str(cta_label or cta.get("store_label") or cta.get("boutiques_label") or ("Voir la boutique" if lang == "fr" else "Visit Official Store")).strip()

    seo_title, meta_desc, focus_kw, lsi_kws = resolve_seo(data, store_name, lang)

    replacements = {
        "<!-- TITRE_H1 -->": str(ld.get("h1", full_model)).strip(),
        "<!-- BOX_TITLE -->": str(box.get("box_title", "")).strip(),
        "<!-- BOX_ITEMS -->": "\n".join(box_items_html),
        "<!-- ENERGY_LABEL -->": "Efficacité Énergétique" if lang == "fr" else "Energy Rating",
        "<!-- ENERGY_RATING -->": str(data.get("energy_rating") or ("Voir sur emballage constructeur" if lang == "fr" else "See manufacturer packaging")).strip(),
        "<!-- INTRO_PARAGRAPHE -->": str(ld.get("intro_paragraph", "")).strip(),
        "<!-- EDITORIAL_SECTIONS -->": editorial_sections_html,
        "<!-- SPECS_HEADER_TITLE -->": specs_title,
        "<!-- SPECS_HEADER_SUBTITLE -->": specs_subtitle,
        "<!-- DYNAMIC_SPECS_TABLE -->": render_specs_table_html(specs_obj, group, lang),
        "<!-- SOURCES_LABEL -->": "Sources & Crédibilité" if lang == "fr" else "Sources & Verification",
        "<!-- SOURCES_LINKS -->": sources_html,
        "<!-- SPEC_DISCLAIMER -->": disclaimer,
        "<!-- CTA_TOP_URL -->": cta_top_url,
        "<!-- CTA_TOP_LABEL -->": cta_top_label,
        "<!-- CTA_STORE_URL -->": cta_store_url,
        "<!-- CTA_STORE_LABEL -->": cta_store_label,
        "<!-- SEO_TITLE -->": seo_title,
        "<!-- SEO_META_DESC -->": meta_desc,
        "<!-- SEO_FOCUS_KEYWORD -->": focus_kw,
        "<!-- SEO_LSI_KEYWORDS -->": ", ".join(lsi_kws),
    }
    for token, val in replacements.items():
        html = html.replace(token, val)

    # Check for leftover unreplaced placeholders
    orphans = re.findall(r"<!-- ((?:SPEC_|VAR_|SECTION_|EDITORIAL_|BOX_|TITRE_|INTRO_|CTA_|SEO_|DYNAMIC_|SOURCES_|ENERGY_)[A-Z0-9_]+) -->", html)
    if orphans:
        raise ValueError(f"Unreplaced HTML placeholders remaining: {orphans}")

    return html


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile Parent Product JSON into long & short HTML (V4).")
    parser.add_argument("--data", required=True, help="Path to validated Parent Product JSON.")
    parser.add_argument("--outdir", required=True, help="Output directory for generated HTML files.")
    parser.add_argument("--modele", required=True, help="Product slug (e.g., acme-x1-pro).")
    parser.add_argument("--store-name", default="", help="Optional store name fallback for SEO metadata.")
    parser.add_argument("--store-url", default="", help="Optional override for secondary CTA store URL.")
    parser.add_argument("--cta-label", default="", help="Optional override for secondary CTA label.")
    args = parser.parse_args()

    data = json.loads(Path(args.data).read_text(encoding="utf-8"))
    group = detect_group(data)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    short_html = build_short_html(data, store_name=args.store_name)
    long_html = build_long_html(data, store_name=args.store_name, store_url=args.store_url, cta_label=args.cta_label)

    short_path = outdir / f"short-{args.modele}.html"
    long_path = outdir / f"long-{args.modele}.html"
    short_path.write_text(short_html, encoding="utf-8")
    long_path.write_text(long_html, encoding="utf-8")

    print(f"[OK] Generated {short_path}")
    print(f"[OK] Generated {long_path} (group={group.upper()}, specs embedded)")


if __name__ == "__main__":
    main()
