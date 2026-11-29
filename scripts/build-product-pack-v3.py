#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build-product-pack-v3.py — Compatibility wrapper delegating to build_product_pack.py (V4.4).

Preserves the legacy CLI entry point (`--data`, `--outdir`, `--modele`, `--serie`,
`--skip-validation`, `--no-csv`) used by existing catalog scripts while running the
security-hardened, theme-aware V4.4 HTML engine (4 themes, custom #HEX accent with WCAG
contrast, opt-in CTA OFF by default, optional unit-aware weight, XSS & path traversal protection).
"""

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from build_product_pack import (  # noqa: E402, F401
    build_long_html,
    build_short_html,
    clean_html_for_csv as clean_html,
    convert_weight_to_kg,
    detect_group,
    extract_brand_model as extract_product_brand_model,
    main,
)

if __name__ == "__main__":
    main()
