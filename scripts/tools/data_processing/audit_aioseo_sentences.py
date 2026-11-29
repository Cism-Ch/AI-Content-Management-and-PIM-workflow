#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_aioseo_sentences.py — AIOSEO / Yoast Readability, Transition & Hyperbole Auditor (EN + FR).

Checks on long_description & short_description:
  1. Sentence length: 0% of sentences > 20 words (strict mode) or <= 25% (default AIOSEO threshold; configurable via --max-long-pct)
  2. Transition word rate: strictly > 30% and < 50% (target: 36.5%, formula 15/41)
  3. Zero forbidden promotional hyperboles (supports both English and French)
  4. Consecutive sentence opener diversity (flags 3+ consecutive sentences starting with the same word)
  5. Standard B H1 compliance (bans generic "Specifications / Technical Sheet / Fiche Technique" titles)

Usage:
  python scripts/audit_aioseo_sentences.py "product-data/acme-phone.json"
  python scripts/audit_aioseo_sentences.py "product-data/acme-phone.json" --lang en --max-long-pct 0
"""

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Tuple

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

TRANSITION_WORDS_EN = [
    # Addition
    "furthermore", "moreover", "in addition", "additionally", "besides", "also", "as well as",
    # Contrast
    "however", "nevertheless", "nonetheless", "conversely", "on the other hand", "although",
    "whereas", "while", "despite", "yet", "instead",
    # Cause & Effect
    "therefore", "consequently", "thus", "hence", "as a result", "accordingly",
    "because", "since", "due to", "thanks to", "so that",
    # Order & Sequence
    "first", "firstly", "second", "secondly", "third", "next", "then", "finally",
    "meanwhile", "subsequently", "ultimately",
    # Illustration & Clarification
    "for example", "for instance", "specifically", "notably", "in particular",
    "indeed", "in fact", "in other words", "namely", "overall", "in summary",
]

TRANSITION_WORDS_FR = [
    "de plus", "en outre", "par ailleurs", "également", "de surcroît", "ainsi que",
    "qui plus est", "de même", "pareillement",
    "cependant", "toutefois", "néanmoins", "en revanche", "pourtant", "alors que",
    "bien que", "malgré", "à l'inverse", "inversement", "certes",
    "en effet", "car", "étant donné que", "puisque", "parce que", "grâce à",
    "c'est pourquoi", "de ce fait",
    "par conséquent", "ainsi", "dès lors", "en conséquence", "donc", "alors",
    "d'abord", "ensuite", "enfin", "puis", "premièrement", "deuxièmement",
    "troisièmement", "en premier lieu", "en second lieu", "pour finir", "finalement",
    "en dernier lieu", "après", "parallèlement",
    "par exemple", "notamment", "en particulier", "spécifiquement",
    "d'une part", "d'autre part", "quant à", "concernant", "relativement à",
    "autrement dit", "c'est-à-dire", "bref", "d'ailleurs", "aussi", "en complément",
]

FORBIDDEN_HYPERBOLES_EN = [
    r"unbelievable", r"revolutionary", r"game[- ]changer", r"game[- ]changing",
    r"masterpiece", r"breathtaking", r"unmatched", r"unparalleled", r"unprecedented",
    r"spectacular", r"phenomenal", r"exceptional", r"extraordinary", r"magical",
    r"sublime", r"ultimate", r"flawless", r"fabulous", r"miraculous", r"mind[- ]blowing",
    r"stunning", r"incredible", r"colossal", r"monstrous", r"invincible",
    r"groundbreaking", r"sensational", r"perfection",
]

FORBIDDEN_HYPERBOLES_FR = [
    r"incroyable(s)?", r"révolutionnaire(s)?", r"le summum",
    r"chef-d'œuvre(s)?", r"chef-d’œuvre(s)?", r"époustouflant(e)?(s)?",
    r"inégalé(e)?(s)?", r"sans précédent", r"spectaculaire(s)?",
    r"phénoménal(e)?(s)?", r"phénoménaux", r"exceptionnel(le)?(s)?",
    r"extraordinaire(s)?", r"magique(s)?", r"sublime(s)?", r"ultime(s)?",
    r"parfait(e)?(s)?", r"fabuleux(se)?(s)?", r"formidable(s)?",
    r"merveilleux(se)?(s)?", r"prodigieux(se)?(s)?", r"monstrueux(se)?(s)?",
    r"colossal(e)?(s)?", r"colossaux", r"vertigineux(se)?(s)?",
    r"inestimable(s)?", r"magistral(e)?(s)?", r"magistraux",
    r"sensationnel(le)?(s)?", r"invulnérable(s)?", r"rutilant(e)?(s)?",
    r"impitoyable(s)?", r"somptueux(se)?(s)?", r"luxueux(se)?(s)?",
    r"majestueux(se)?(s)?", r"majestueusement", r"fièrement",
    r"pulvérise(nt)?", r"victorieusement", r"magnifique(s)?",
    r"magnifiquement", r"prestigieux(se)?(s)?", r"divin(e)?(s)?",
]


def detect_language(text: str, explicit_lang: str = "auto", meta_lang: str = "") -> str:
    if explicit_lang in ("en", "fr"):
        return explicit_lang
    ml = str(meta_lang or "").strip().lower()
    if ml.startswith("fr"):
        return "fr"
    if ml.startswith("en"):
        return "en"
    low = text.lower()
    fr_markers = len(re.findall(r"\b(le|la|les|des|une|pour|avec|dans|est|sont|votre|cet|cette)\b", low))
    en_markers = len(re.findall(r"\b(the|and|with|for|this|that|your|from|are|is|into)\b", low))
    return "fr" if fr_markers > en_markers else "en"


def split_sentences(text: str) -> List[str]:
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    text = re.sub(r"\s+", " ", text).strip()
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return [s.strip() for s in sentences if len(s.strip()) > 3]


def count_words(sentence: str) -> int:
    return len([w for w in sentence.split() if w and not re.match(r"^[.,;:!?()\-–—]+$", w)])


def has_transition(sentence: str, lang: str) -> Tuple[bool, str | None]:
    low = sentence.lower()
    words = TRANSITION_WORDS_FR if lang == "fr" else TRANSITION_WORDS_EN
    for tw in words:
        if re.search(rf"\b{re.escape(tw)}\b", low):
            return True, tw
    return False, None


def analyze_json(
    file_path: str,
    lang_opt: str = "auto",
    max_long_pct: float = 0.0,
    min_words: int | None = None,
    max_words: int | None = None,
) -> Dict[str, Any]:
    if os.path.getsize(file_path) > 10 * 1024 * 1024:
        return {"file": file_path, "pass": False, "failures": ["File exceeds 10 MB safety limit."]}
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    long_desc = data.get("long_description", {})
    if not isinstance(long_desc, dict):
        return {"file": file_path, "pass": False, "failures": ["Missing long_description"]}

    # Resolve adaptive editorial formula from JSON (CLI flags override if provided)
    ef = data.get("generation_metadata", {}).get("editorial_formula")
    preset_label = "unspecified"
    declared_formula_str = "auto (ratio 31%-49%)"
    eff_min_words = 300
    eff_max_words = 1200
    if isinstance(ef, dict):
        preset_label = str(ef.get("preset", "custom")).lower()
        if isinstance(ef.get("target_words_min"), int):
            eff_min_words = ef["target_words_min"]
        if isinstance(ef.get("target_words_max"), int):
            eff_max_words = ef["target_words_max"]
        t_sent = ef.get("target_sentences")
        t_trans = ef.get("target_transitions")
        if isinstance(t_sent, int) and isinstance(t_trans, int) and t_sent > 0:
            declared_formula_str = f"{t_trans}/{t_sent} ({t_trans / t_sent * 100:.1f}%)"
    if min_words is not None:
        eff_min_words = min_words
    if max_words is not None:
        eff_max_words = max_words

    text_parts: List[str] = []
    if long_desc.get("intro_paragraph"):
        text_parts.append(str(long_desc["intro_paragraph"]))
    for sec in long_desc.get("sections", []):
        if isinstance(sec, dict):
            for p in sec.get("paragraphs", []):
                if isinstance(p, str) and p.strip():
                    text_parts.append(p)

    full_text = " ".join(text_parts)
    meta_lang = str((data.get("generation_metadata") or {}).get("language", "")).strip()
    lang = detect_language(full_text, lang_opt, meta_lang=meta_lang)
    sentences = split_sentences(full_text)
    total_sentences = len(sentences)
    total_words = sum(count_words(s) for s in sentences)

    long_sentences = []
    transitions_found = []
    for idx, sent in enumerate(sentences, 1):
        wc = count_words(sent)
        if wc > 20:
            long_sentences.append((idx, wc, sent))
        found_t, tw = has_transition(sent, lang)
        if found_t:
            transitions_found.append((idx, tw, sent))

    long_pct = (len(long_sentences) / total_sentences * 100.0) if total_sentences else 100.0
    transition_pct = (len(transitions_found) / total_sentences * 100.0) if total_sentences else 0.0

    # Hyperbole scan across ALL customer-facing editorial fields (synchronized with copywriting_remediation.py)
    editorial_fields: List[Tuple[str, str]] = []
    sd = data.get("short_description", {})
    if isinstance(sd, dict):
        for k in ("title_format", "brand_line", "marketing_conclusion", "teaser", "slogan_final"):
            if isinstance(sd.get(k), str) and sd[k].strip():
                editorial_fields.append((f"short_description.{k}", sd[k]))
        for i, feat in enumerate(sd.get("features", [])):
            if isinstance(feat, dict):
                for k in ("feature", "benefice", "benefit"):
                    if isinstance(feat.get(k), str) and feat[k].strip():
                        editorial_fields.append((f"short_description.features[{i}].{k}", feat[k]))
        sd_seo = sd.get("seo")
        if isinstance(sd_seo, dict):
            for k in ("meta_title", "meta_description"):
                if isinstance(sd_seo.get(k), str) and sd_seo[k].strip():
                    editorial_fields.append((f"short_description.seo.{k}", sd_seo[k]))

    if isinstance(long_desc.get("h1"), str) and long_desc["h1"].strip():
        editorial_fields.append(("long_description.h1", long_desc["h1"]))
    exp_box = long_desc.get("experience_box")
    if isinstance(exp_box, dict):
        if isinstance(exp_box.get("box_title"), str) and exp_box["box_title"].strip():
            editorial_fields.append(("long_description.experience_box.box_title", exp_box["box_title"]))
        for i, itm in enumerate(exp_box.get("items", [])):
            if isinstance(itm, dict):
                for k in ("feature", "benefice", "benefit"):
                    if isinstance(itm.get(k), str) and itm[k].strip():
                        editorial_fields.append((f"long_description.experience_box.items[{i}].{k}", itm[k]))
    if isinstance(long_desc.get("intro_paragraph"), str):
        editorial_fields.append(("long_description.intro_paragraph", long_desc["intro_paragraph"]))
    for i, sec in enumerate(long_desc.get("sections", [])):
        if isinstance(sec, dict):
            if isinstance(sec.get("h2_title"), str):
                editorial_fields.append((f"long_description.sections[{i}].h2_title", sec["h2_title"]))
            for j, p in enumerate(sec.get("paragraphs", [])):
                if isinstance(p, str):
                    editorial_fields.append((f"long_description.sections[{i}].paragraphs[{j}]", p))
    ld_seo = long_desc.get("seo")
    if isinstance(ld_seo, dict):
        for k in ("meta_title", "meta_description"):
            if isinstance(ld_seo.get(k), str) and ld_seo[k].strip():
                editorial_fields.append((f"long_description.seo.{k}", ld_seo[k]))

    hyperbole_patterns = FORBIDDEN_HYPERBOLES_FR + FORBIDDEN_HYPERBOLES_EN
    hyperboles_found = []
    for field, txt in editorial_fields:
        clean = re.sub(r"<[^>]+>", " ", txt)
        for hp in hyperbole_patterns:
            for m in re.finditer(rf"\b(?:{hp})\b", clean, re.IGNORECASE | re.UNICODE):
                hyperboles_found.append({"field": field, "term": m.group(0)})

    # Consecutive sentence starts
    first_words = []
    for s in sentences:
        cleaned = re.sub(r'^[«"\'\s\-,.]+', "", s).strip()
        toks = cleaned.split()
        first_words.append(re.sub(r'[.,;:!?()"\'»«]+$', "", toks[0]).lower() if toks else "")
    consecutive_issues = [
        (i + 1, first_words[i])
        for i in range(len(first_words) - 2)
        if first_words[i] and first_words[i] == first_words[i + 1] == first_words[i + 2]
    ]

    # H1 Standard B check
    h1_val = str(long_desc.get("h1") or "").strip()
    h1_issues = []
    if not h1_val:
        h1_issues.append("Missing H1 title.")
    else:
        for pat in (r"fiche\s+technique", r"spécification(s)?", r"technical\s+sheet", r"full\s+specifications"):
            if re.search(pat, h1_val, re.IGNORECASE):
                h1_issues.append(f"Generic H1 formula forbidden ('{pat}'): {h1_val}")

    pass_length = long_pct <= max_long_pct
    pass_transitions = 30.0 < transition_pct < 50.0
    pass_words = eff_min_words <= total_words <= eff_max_words
    pass_hyperboles = len(hyperboles_found) == 0
    pass_h1 = len(h1_issues) == 0

    failures = []
    if not pass_length:
        failures.append(f"Sentence length: {len(long_sentences)} sentence(s) > 20 words ({long_pct:.1f}% > {max_long_pct:.1f}% max).")
    if not pass_transitions:
        failures.append(f"Transition rate: {transition_pct:.1f}% ({len(transitions_found)}/{total_sentences}) must be strictly between 30% and 50%.")
    if not pass_words:
        failures.append(f"Editorial word count: {total_words} words outside target range [{eff_min_words}..{eff_max_words}] (preset={preset_label}).")
    if not pass_hyperboles:
        terms = sorted({h["term"].lower() for h in hyperboles_found})
        failures.append(f"Hyperboles detected ({len(hyperboles_found)}): {', '.join(terms)}.")
    if not pass_h1:
        failures.extend(h1_issues)

    model = (
        data.get("product_identity", {}).get("commercial_name")
        or data.get("metadata", {}).get("target_model")
        or os.path.basename(file_path)
    )

    print("=" * 70)
    print(f"  AIOSEO AUDIT ({lang.upper()}) — {model}")
    print(f"  Formula         : preset={preset_label} | declared={declared_formula_str} | measured={len(transitions_found)}/{total_sentences} ({transition_pct:.1f}%)")
    print("=" * 70)
    print(f"  [{'OK' if pass_length else 'FAIL'}] Sentence Length : {len(long_sentences)}/{total_sentences} > 20 words ({long_pct:.1f}%, max {max_long_pct:.1f}%)")
    for idx, wc, s in long_sentences:
        print(f"         [{idx}] {wc} words -> {s[:90]}")
    print(f"  [{'OK' if pass_transitions else 'FAIL'}] Transitions     : {len(transitions_found)}/{total_sentences} ({transition_pct:.1f}%, target 31%-49%)")
    print(f"  [{'OK' if pass_words else 'FAIL'}] Editorial Words : {total_words} words (target [{eff_min_words}..{eff_max_words}], {total_sentences} sentences)")
    print(f"  [{'OK' if pass_hyperboles else 'FAIL'}] Hyperboles      : {len(hyperboles_found)} detected (max 0)")
    for h in hyperboles_found:
        print(f"         [{h['field']}] '{h['term']}'")
    print(f"  [{'OK' if pass_h1 else 'FAIL'}] H1 Standard B   : {h1_val}")
    print(f"  [{'OK' if not consecutive_issues else 'WARN'}] Consecutive     : {len(consecutive_issues)} run(s) of 3+ identical openers")
    if failures:
        print("  VERDICT: FAIL")
        for fl in failures:
            print(f"    -> {fl}")
    else:
        print("  VERDICT: PASS")
    print("=" * 70)

    return {
        "file": file_path,
        "model": model,
        "lang": lang,
        "preset": preset_label,
        "total_sentences": total_sentences,
        "total_words": total_words,
        "long_pct": long_pct,
        "transition_pct": transition_pct,
        "pass": len(failures) == 0,
        "failures": failures,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit AIOSEO sentence length, transitions, word count, hyperboles & H1 (EN/FR).")
    parser.add_argument("target", help="Path to a JSON file or directory.")
    parser.add_argument("--lang", choices=["auto", "en", "fr"], default="auto", help="Content language (default: auto).")
    parser.add_argument("--max-long-pct", type=float, default=0.0, help="Max percentage of sentences > 20 words (default: 0.0).")
    parser.add_argument("--min-words", type=int, default=None, help="Override minimum editorial word count.")
    parser.add_argument("--max-words", type=int, default=None, help="Override maximum editorial word count.")
    args = parser.parse_args()

    files = []
    if os.path.isfile(args.target):
        files = [args.target]
    elif os.path.isdir(args.target):
        for root, _, fnames in os.walk(args.target):
            for fn in sorted(fnames):
                if fn.endswith(".json") and not fn.startswith("hyp_"):
                    files.append(os.path.join(root, fn))
    else:
        print(f"[ERROR] Target not found: {args.target}")
        sys.exit(1)

    if not files:
        print("[ERROR] No JSON files found.")
        sys.exit(1)

    all_ok = True
    for fp in files:
        res = analyze_json(
            fp,
            lang_opt=args.lang,
            max_long_pct=args.max_long_pct,
            min_words=args.min_words,
            max_words=args.max_words,
        )
        if not res["pass"]:
            all_ok = False

    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
