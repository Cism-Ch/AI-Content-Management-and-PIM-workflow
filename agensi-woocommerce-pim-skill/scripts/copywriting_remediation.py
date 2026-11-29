#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
copywriting_remediation.py — Hyperbole detector & factual copywriting remediator (EN + FR).

Usage:
  python scripts/copywriting_remediation.py detect --products-dir "product-data/" --output "hyperboles-report.md"
  python scripts/copywriting_remediation.py detect --products-dir "product-data/" --fail-on-detect
  python scripts/copywriting_remediation.py rewrite --products-dir "product-data/"
"""

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB DoS guard

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SEVERE_WORDS = [
    # English (synchronized with audit_aioseo_sentences.py)
    r"unbelievable", r"revolutionary", r"game[- ]changer", r"game[- ]changing",
    r"masterpiece", r"breathtaking", r"unmatched", r"unparalleled", r"unprecedented",
    r"spectacular", r"phenomenal", r"exceptional", r"extraordinary", r"magical",
    r"sublime", r"ultimate", r"flawless", r"fabulous", r"miraculous", r"mind[- ]blowing",
    r"stunning", r"incredible", r"colossal", r"monstrous", r"invincible",
    r"groundbreaking", r"sensational", r"perfection",
    # French (synchronized with audit_aioseo_sentences.py)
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

SUBSTRING_REPLACEMENTS = {
    # English neutral rewrites
    "revolutionary": "advanced",
    "unmatched": "high",
    "unparalleled": "strong",
    "breathtaking": "crisp",
    "spectacular": "vivid",
    "phenomenal": "strong",
    "exceptional": "solid",
    "extraordinary": "notable",
    "magical": "smooth",
    "ultimate": "complete",
    "flawless": "consistent",
    "stunning": "sharp",
    "incredible": "high",
    "mind-blowing": "impressive",
    "game-changing": "practical",
    "game-changer": "useful upgrade",
    "groundbreaking": "modern",
    # French neutral rewrites
    "révolutionnaire": "avancé",
    "inégalé": "élevé",
    "époustouflant": "net",
    "spectaculaire": "marqué",
    "phénoménal": "élevé",
    "exceptionnel": "solide",
    "extraordinaire": "notable",
    "magique": "fluide",
    "ultime": "complet",
    "parfait": "adapté",
    "magnifique": "soigné",
    "majestueux": "sobre",
    "fièrement": "",
    "pulvérise": "dépasse",
    "victorieusement": "efficacement",
    "prestigieux": "haut de gamme",
}


def split_sentences(text: str):
    clean = re.sub(r"<[^>]+>", " ", text)
    clean = re.sub(r"<!--.*?-->", "", clean, flags=re.DOTALL).strip()
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean) if s.strip()]


def get_editorial_text(data: dict) -> str:
    parts = []
    sd = data.get("short_description", {})
    if isinstance(sd, dict):
        for k in ("title_format", "teaser", "brand_line", "marketing_conclusion", "slogan_final"):
            if isinstance(sd.get(k), str) and sd[k].strip():
                parts.append(sd[k])
        for f in sd.get("features", []):
            if isinstance(f, dict):
                for k in ("feature", "benefice", "benefit"):
                    if isinstance(f.get(k), str) and f[k].strip():
                        parts.append(f[k])
        sd_seo = sd.get("seo")
        if isinstance(sd_seo, dict):
            for k in ("meta_title", "meta_description"):
                if isinstance(sd_seo.get(k), str) and sd_seo[k].strip():
                    parts.append(sd_seo[k])
    ld = data.get("long_description", {})
    if isinstance(ld, dict):
        if isinstance(ld.get("h1"), str) and ld["h1"].strip():
            parts.append(ld["h1"])
        exp_box = ld.get("experience_box")
        if isinstance(exp_box, dict):
            if isinstance(exp_box.get("box_title"), str) and exp_box["box_title"].strip():
                parts.append(exp_box["box_title"])
            for itm in exp_box.get("items", []):
                if isinstance(itm, dict):
                    for k in ("feature", "benefice", "benefit"):
                        if isinstance(itm.get(k), str) and itm[k].strip():
                            parts.append(itm[k])
        if isinstance(ld.get("intro_paragraph"), str):
            parts.append(ld["intro_paragraph"])
        for s in ld.get("sections", []):
            if isinstance(s, dict):
                if isinstance(s.get("h2_title"), str):
                    parts.append(s["h2_title"])
                for p in s.get("paragraphs", []):
                    if isinstance(p, str):
                        parts.append(p)
        ld_seo = ld.get("seo")
        if isinstance(ld_seo, dict):
            for k in ("meta_title", "meta_description"):
                if isinstance(ld_seo.get(k), str) and ld_seo[k].strip():
                    parts.append(ld_seo[k])
    return " ".join(parts)


def collect_json_files(products_dir: str):
    p = Path(products_dir)
    if p.is_file():
        return [str(p)]
    if not p.is_dir():
        return []
    return sorted(str(fp) for fp in p.rglob("*.json") if fp.is_file() and not fp.name.startswith("hyp_"))


def rewrite_text(text: str) -> str:
    modified = text
    for old_sub, new_sub in SUBSTRING_REPLACEMENTS.items():
        modified = re.sub(rf"\b{re.escape(old_sub)}\b", new_sub, modified, flags=re.IGNORECASE)
    return re.sub(r"\s{2,}", " ", modified).strip()


def rewrite_dict(obj) -> int:
    changes = 0
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, str) and k in (
                "title_format", "brand_line", "marketing_conclusion", "teaser",
                "slogan_final", "feature", "benefice", "benefit", "intro_paragraph",
                "h1", "h2_title", "box_title", "meta_title", "meta_description",
            ):
                new_v = rewrite_text(v)
                if new_v != v:
                    obj[k] = new_v
                    changes += 1
            elif isinstance(v, list) and k == "paragraphs":
                for idx, item in enumerate(v):
                    if isinstance(item, str):
                        new_item = rewrite_text(item)
                        if new_item != item:
                            v[idx] = new_item
                            changes += 1
            else:
                changes += rewrite_dict(v)
    elif isinstance(obj, list):
        for item in obj:
            changes += rewrite_dict(item)
    return changes


def run_detect(args) -> None:
    json_files = collect_json_files(args.products_dir)
    compiled = [(w, re.compile(rf"\b(?:{w})\b", re.IGNORECASE | re.UNICODE)) for w in SEVERE_WORDS]
    failing = []
    read_errors = []

    for fp in json_files:
        rel_fp = os.path.relpath(fp, args.products_dir) if os.path.isdir(args.products_dir) else os.path.basename(fp)
        try:
            if os.path.getsize(fp) > MAX_FILE_BYTES:
                read_errors.append(f"{rel_fp}: exceeds {MAX_FILE_BYTES} bytes safety limit.")
                continue
            with open(fp, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as exc:
            read_errors.append(f"{rel_fp}: JSON read/parse error ({exc}).")
            continue

        flagged_sents = []
        found_words = set()
        for sent in split_sentences(get_editorial_text(data)):
            sent_words = []
            for _, pat in compiled:
                for m in pat.finditer(sent):
                    found_words.add(m.group(0).lower())
                    sent_words.append(m.group(0))
            if sent_words:
                hl = sent
                for w in set(sent_words):
                    hl = re.sub(rf"\b({re.escape(w)})\b", r"**\1**", hl, flags=re.IGNORECASE)
                flagged_sents.append(hl)

        if flagged_sents:
            failing.append({
                "file": os.path.relpath(fp, args.products_dir) if os.path.isdir(args.products_dir) else os.path.basename(fp),
                "words": sorted(found_words),
                "sentences": flagged_sents,
            })

    if args.output:
        lines = [
            "# Hyperbole Audit Report\n",
            f"Directory audited: `{args.products_dir}`\n",
            f"**Flagged files**: {len(failing)}/{len(json_files)}\n",
            "| # | File | Flagged Terms | Examples |",
            "|---|------|---------------|----------|",
        ]
        for idx, pack in enumerate(failing, 1):
            w_str = ", ".join(f"`{w}`" for w in pack["words"])
            s_str = "<br>".join(f"- {s}" for s in pack["sentences"][:3])
            lines.append(f"| {idx} | `{pack['file']}` | {w_str} | {s_str} |")
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".tmp_", suffix=out_path.suffix or ".md", dir=str(out_path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
            os.replace(tmp_name, out_path)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise

    print(f"[INFO] Audited {len(json_files)} JSON file(s): {len(failing)} flagged with hyperboles, {len(read_errors)} read error(s).")
    for err in read_errors:
        print(f"  [ERR]  {err}")
    for pack in failing:
        print(f"  [FAIL] {pack['file']}: {', '.join(pack['words'])}")
    if args.output:
        print(f"[INFO] Report written to: {args.output}")
    if read_errors:
        sys.exit(1)
    if args.fail_on_detect and failing:
        sys.exit(1)


def run_rewrite(args) -> None:
    json_files = collect_json_files(args.products_dir)
    modified = 0
    for fp in json_files:
        try:
            if os.path.getsize(fp) > MAX_FILE_BYTES:
                continue
            with open(fp, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            continue
        if rewrite_dict(data) > 0:
            target = Path(fp)
            fd, tmp_name = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=str(target.parent))
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                os.replace(tmp_name, target)
            except Exception:
                if os.path.exists(tmp_name):
                    os.unlink(tmp_name)
                raise
            modified += 1
    print(f"[OK] Neutralized hyperboles in {modified}/{len(json_files)} JSON file(s).")


def main() -> None:
    parser = argparse.ArgumentParser(description="Hyperbole detection & factual copywriting remediation tool.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_det = sub.add_parser("detect", help="Detect promotional hyperboles across product JSON files.")
    p_det.add_argument("--products-dir", required=True, help="Directory or JSON file to audit.")
    p_det.add_argument("--output", default="", help="Optional markdown report output path.")
    p_det.add_argument("--fail-on-detect", action="store_true", help="Exit with code 1 if any hyperbole is found.")

    p_rew = sub.add_parser("rewrite", help="Replace common hyperboles with neutral factual terms.")
    p_rew.add_argument("--products-dir", required=True, help="Directory or JSON file to rewrite.")

    args = parser.parse_args()
    if args.command == "detect":
        run_detect(args)
    else:
        run_rewrite(args)


if __name__ == "__main__":
    main()
