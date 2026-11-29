#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_batch_aioseo.py — Batch runner for audit_aioseo_sentences.py.

Usage:
  python scripts/audit_batch_aioseo.py --dir "product-data/"
  python scripts/audit_batch_aioseo.py --files "product-data/a.json" "product-data/b.json"
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

AUDITOR_SCRIPT = Path(__file__).resolve().with_name("audit_aioseo_sentences.py")


def main() -> None:
    parser = argparse.ArgumentParser(description="Batch AIOSEO & 3-Persona QA Audit (V4).")
    parser.add_argument("--dir", help="Directory containing Parent Product JSON files.")
    parser.add_argument("--files", nargs="+", help="Explicit list of JSON files.")
    parser.add_argument("--file", default="", help="Single JSON file (legacy compatibility).")
    parser.add_argument("--lang", choices=["auto", "en", "fr"], default="auto", help="Language mode (default: auto).")
    parser.add_argument("--max-long-pct", type=float, default=0.0, help="Max percentage of sentences > 20 words (default: 0.0).")
    parser.add_argument("--min-words", type=int, default=None, help="Override minimum editorial word count.")
    parser.add_argument("--max-words", type=int, default=None, help="Override maximum editorial word count.")
    args = parser.parse_args()

    file_list = []
    if args.file:
        file_list = [args.file]
    elif args.files:
        file_list = args.files
    elif args.dir:
        if not os.path.isdir(args.dir):
            print(f"[ERROR] Directory not found: {args.dir}")
            sys.exit(1)
        for root, _, files in os.walk(args.dir):
            for f in sorted(files):
                if f.endswith(".json") and not f.startswith("hyp_"):
                    file_list.append(os.path.join(root, f))
    else:
        print("[ERROR] Provide --dir or --files.")
        sys.exit(1)

    if not file_list:
        print("[ERROR] No JSON files found to audit.")
        sys.exit(1)

    passed = 0
    failed = 0
    for idx, fp in enumerate(file_list, 1):
        cmd = [
            sys.executable,
            str(AUDITOR_SCRIPT),
            "--lang",
            args.lang,
            "--max-long-pct",
            str(args.max_long_pct),
        ]
        if args.min_words is not None:
            cmd.extend(["--min-words", str(args.min_words)])
        if args.max_words is not None:
            cmd.extend(["--max-words", str(args.max_words)])
        cmd.extend(["--", fp])
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        status = "PASS" if res.returncode == 0 else "FAIL"
        if res.returncode == 0:
            passed += 1
        else:
            failed += 1
        print(f"--- [{idx:02d}/{len(file_list)}] {os.path.basename(fp)} | [{status}] ---")
        if res.stdout.strip():
            print(res.stdout.strip())
        if res.stderr.strip():
            print(res.stderr.strip())

    print("=" * 70)
    print(f"  BATCH AIOSEO SUMMARY: Total={len(file_list)} | PASS={passed} | FAIL={failed}")
    print("=" * 70)
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
