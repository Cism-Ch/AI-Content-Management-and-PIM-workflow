#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
link_store_ids.py — Generic 4-Level WooCommerce Store ID Reconciliation (V4).

Matches existing WooCommerce product/variation IDs from a store export CSV onto a freshly
compiled master import CSV so importing with "Update existing products" overwrites catalog
entries cleanly with ZERO duplicates, while truly new products retain an empty ID.

4-Level Deterministic Matching:
  Phase 1: Exact or normalized SKU match (supports English `SKU` and French `UGS` headers)
  Phase 2: Strict Model + Storage + Color match (bilingual EN/FR color normalization)
  Phase 3: Fallback Model + Color match (remediates legacy corrupted storage/RAM labels)
  Phase 4: Strict 100% ID uniqueness gate (0 duplicate IDs allowed)

Usage:
  python scripts/link_store_ids.py --store-export "store-export.csv" --master-csv "woocommerce-import.csv"
  python scripts/link_store_ids.py --store-export "store-export.csv" --master-csv "woocommerce-import.csv" --output "woocommerce-import-linked.csv"
"""

import argparse
import csv
import re
import sys
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

COLOR_CANONICAL_MAP = {
    "BLACK": "BLACK", "NOIR": "BLACK", "MIDNIGHT BLACK": "BLACK", "OBSIDIAN BLACK": "BLACK", "TITANIUM BLACK": "BLACK",
    "WHITE": "WHITE", "BLANC": "WHITE", "PEARL WHITE": "WHITE",
    "BLUE": "BLUE", "BLEU": "BLUE", "SKY BLUE": "BLUE", "NAVY": "BLUE", "OCEAN BLUE": "BLUE",
    "GREY": "GRAY", "GRAY": "GRAY", "GRIS": "GRAY", "SPACE GRAY": "GRAY", "SPACE GREY": "GRAY", "GRAPHITE": "GRAY",
    "SILVER": "SILVER", "ARGENT": "SILVER", "TITANIUM": "SILVER",
    "GREEN": "GREEN", "VERT": "GREEN", "EMERALD GREEN": "GREEN", "MINT": "GREEN",
    "RED": "RED", "ROUGE": "RED",
    "ORANGE": "ORANGE", "CORAL": "ORANGE",
    "YELLOW": "YELLOW", "JAUNE": "YELLOW",
    "GOLD": "GOLD", "OR": "GOLD", "CHAMPAGNE": "GOLD",
    "PURPLE": "PURPLE", "VIOLET": "PURPLE", "LAVENDER": "PURPLE",
    "PINK": "PINK", "ROSE": "PINK",
    "BROWN": "BROWN", "MARRON": "BROWN", "BRONZE": "BROWN",
}


def norm_alnum(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", str(text or ""))
    ascii_s = nfkd.encode("ASCII", "ignore").decode("ASCII")
    return re.sub(r"[^A-Z0-9]", "", ascii_s.upper())


def extract_storage(text: str) -> Optional[str]:
    matches = re.findall(r"(\d+)\s*(GB|GO|TB|TO)\b", str(text or "").upper())
    best = None
    for num_s, unit in matches:
        num = int(num_s)
        if unit in ("TB", "TO"):
            best = f"{num}TB"
        elif num >= 32:
            best = f"{num}GB"
    return best


def extract_color(text: str) -> Optional[str]:
    upper = unicodedata.normalize("NFKD", str(text or "")).encode("ASCII", "ignore").decode("ASCII").upper()
    for key in sorted(COLOR_CANONICAL_MAP.keys(), key=len, reverse=True):
        if re.search(rf"\b{re.escape(key)}\b", upper):
            return COLOR_CANONICAL_MAP[key]
    return None


def model_keys(row: Dict[str, str]) -> Tuple[str, str]:
    name = row.get("Name") or row.get("Nom") or ""
    cleaned_name = re.split(r"\s[-–|]\s", name)[0]
    name_key = norm_alnum(cleaned_name)
    sku_key = norm_alnum(row.get("Parent") or row.get("SKU") or row.get("UGS") or "")
    return name_key, sku_key


def models_match(s_keys: Tuple[str, str], m_keys: Tuple[str, str]) -> bool:
    for sk in s_keys:
        if len(sk) < 4:
            continue
        for mk in m_keys:
            if len(mk) < 4:
                continue
            if sk == mk or sk in mk or mk in sk:
                return True
    return False


def read_clean_csv(path: Path) -> Tuple[List[str], List[Dict[str, str]]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = [fn.replace("\ufeff", "").strip() for fn in (reader.fieldnames or [])]
        rows = []
        for r in reader:
            clean_r = {}
            for k, v in r.items():
                if k is None:
                    continue
                ck = k.replace("\ufeff", "").strip()
                clean_r[ck] = (v or "").strip()
            rows.append(clean_r)
    return fields, rows


def link_ids(store_export: Path, master_csv: Path, output_csv: Path) -> bool:
    _, store_rows = read_clean_csv(store_export)
    master_fields, master_rows = read_clean_csv(master_csv)

    if "ID" not in master_fields:
        master_fields.insert(0, "ID")

    used_store_ids: Set[str] = set()
    used_master_idx: Set[int] = set()
    matches: Dict[int, str] = {}

    # Phase 1: Exact or normalized SKU / UGS match
    p1 = 0
    for idx, m in enumerate(master_rows):
        m_sku = norm_alnum(m.get("SKU", ""))
        if not m_sku:
            continue
        for s in store_rows:
            s_id = (s.get("ID") or "").strip()
            if not s_id or s_id in used_store_ids:
                continue
            s_sku = norm_alnum(s.get("SKU") or s.get("UGS") or "")
            if s_sku and m_sku == s_sku:
                matches[idx] = s_id
                used_store_ids.add(s_id)
                used_master_idx.add(idx)
                p1 += 1
                break

    # Pre-extract attributes for Phase 2 & 3
    master_meta = []
    for idx, m in enumerate(master_rows):
        m_blob = f"{m.get('SKU', '')} {m.get('Name', '')} {m.get('Attribute 1 value(s)', '')} {m.get('Attribute 2 value(s)', '')}"
        m_type = m.get("Type", "").lower()
        master_meta.append((
            idx,
            m_type,
            model_keys(m),
            extract_storage(m.get("Attribute 2 value(s)", "") or m_blob),
            extract_color(m.get("Attribute 1 value(s)", "") or m_blob),
        ))

    # Phase 2: Strict Model + Storage + Color match (and Variable Parent match)
    p2 = 0
    for s in store_rows:
        s_id = (s.get("ID") or "").strip()
        if not s_id or s_id in used_store_ids:
            continue
        s_blob = f"{s.get('SKU') or s.get('UGS') or ''} {s.get('Name') or s.get('Nom') or ''}"
        s_type = (s.get("Type") or "").lower()
        s_keys = model_keys(s)
        s_rom = extract_storage(s_blob)
        s_col = extract_color(s_blob)

        for idx, m_type, m_keys, m_rom, m_col in master_meta:
            if idx in used_master_idx:
                continue
            if s_type and m_type and s_type != m_type:
                continue
            if not models_match(s_keys, m_keys):
                continue
            if m_type == "variable":
                matches[idx] = s_id
                used_store_ids.add(s_id)
                used_master_idx.add(idx)
                p2 += 1
                break
            if s_col and m_col == s_col and (s_rom is None or m_rom == s_rom):
                matches[idx] = s_id
                used_store_ids.add(s_id)
                used_master_idx.add(idx)
                p2 += 1
                break

    # Phase 3: Fallback Model + Color (remediates legacy corrupted storage labels)
    p3 = 0
    for s in store_rows:
        s_id = (s.get("ID") or "").strip()
        if not s_id or s_id in used_store_ids:
            continue
        s_blob = f"{s.get('SKU') or s.get('UGS') or ''} {s.get('Name') or s.get('Nom') or ''}"
        s_type = (s.get("Type") or "").lower()
        s_keys = model_keys(s)
        s_col = extract_color(s_blob)
        if not s_col:
            continue
        for idx, m_type, m_keys, _, m_col in master_meta:
            if idx in used_master_idx or m_type == "variable":
                continue
            if s_type and m_type and s_type != m_type:
                continue
            if models_match(s_keys, m_keys) and m_col == s_col:
                matches[idx] = s_id
                used_store_ids.add(s_id)
                used_master_idx.add(idx)
                p3 += 1
                break

    # Phase 4: Apply IDs & strict uniqueness check
    linked_count = 0
    new_count = 0
    for idx, row in enumerate(master_rows):
        if idx in matches:
            row["ID"] = matches[idx]
            linked_count += 1
        else:
            row["ID"] = ""
            new_count += 1

    assigned = [r["ID"] for r in master_rows if r["ID"]]
    unique_ok = len(assigned) == len(set(assigned))

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(output_csv, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=master_fields)
        writer.writeheader()
        writer.writerows(master_rows)

    print("=" * 70)
    print("  WOOCOMMERCE STORE ID RECONCILIATION (V4)")
    print("=" * 70)
    print(f"  Store Export Rows : {len(store_rows)}")
    print(f"  Master CSV Rows   : {len(master_rows)}")
    print(f"  Phase 1 (SKU)     : {p1}")
    print(f"  Phase 2 (Strict)  : {p2}")
    print(f"  Phase 3 (Fallback): {p3}")
    print(f"  Linked Existing   : {linked_count} | New Products (empty ID): {new_count}")
    print(f"  ID Uniqueness     : {'[PASS] 100% UNIQUE (0 duplicates)' if unique_ok else '[FAIL] Duplicate IDs!'}")
    print(f"  Output CSV        : {output_csv}")
    print("=" * 70)
    return unique_ok


def main() -> None:
    parser = argparse.ArgumentParser(description="4-level deterministic WooCommerce Store ID reconciliation (V4).")
    parser.add_argument("--store-export", required=True, help="Existing WooCommerce store export CSV (ID, SKU/UGS, Name/Nom).")
    parser.add_argument("--master-csv", required=True, help="Compiled master WooCommerce import CSV.")
    parser.add_argument("--output", default="", help="Output CSV path (defaults to overwriting --master-csv).")
    args = parser.parse_args()

    store_p = Path(args.store_export)
    master_p = Path(args.master_csv)
    out_p = Path(args.output) if args.output else master_p

    if not store_p.is_file():
        print(f"[ERROR] Store export CSV not found: {store_p}")
        sys.exit(2)
    if not master_p.is_file():
        print(f"[ERROR] Master CSV not found: {master_p}")
        sys.exit(2)

    ok = link_ids(store_p, master_p, out_p)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
