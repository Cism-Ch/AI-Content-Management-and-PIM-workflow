#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
theme_registry.py — Theme Palette Registry, WCAG Contrast Helper & Persistent Config (V4.4).

Single source of truth for the 4 built-in WooCommerce-safe inline CSS themes:
  - editorial-slate (default): minimalist slate + cobalt accent, light 2-column highlights card
  - nordic-emerald: soft sage/tinted highlights card, underlined H2 headings, clean table
  - obsidian-amber: matte charcoal card, numbered 01/02/03 H2 headings, monochrome high-contrast table
  - classic-orange: high-energy legacy orange + charcoal highlights block

Supports custom brand accent hex overrides (`--accent-color "#RRGGBB"`) with automatic:
  - strict #RRGGBB validation
  - W3C relative luminance calculation for WCAG-safe button text (`#111827` vs `#ffffff`)
  - automatic darkening on white/light backgrounds when a very bright accent (e.g. yellow) is chosen
  - automatic pastel tint & soft border derivation for tinted theme cards

Usage:
  python scripts/theme_registry.py --show
  python scripts/theme_registry.py --set-default editorial-slate --accent-color "#6D28D9"
  python scripts/theme_registry.py --set-default nordic-emerald --with-cta
  python scripts/theme_registry.py --reset
"""

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = SCRIPT_DIR.parent / "reference" / "theme_config.json"

AVAILABLE_THEMES = ("editorial-slate", "nordic-emerald", "obsidian-amber", "classic-orange")
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")

DEFAULT_CONFIG: Dict[str, Any] = {
    "default_theme": "editorial-slate",
    "default_accent_color": "",
    "default_with_cta": False,
    "default_stock": "10",
    "sku_nomenclature": "[BRAND]-[MODEL]-[SKU] / [PARENT]-[STORAGE]-[RAM]-[COLOR]",
    "enable_extra_attributes": False,
    "confirmed_by_user": False,
    "available_themes": list(AVAILABLE_THEMES),
}

THEME_DEFAULTS: Dict[str, Dict[str, Any]] = {
    "editorial-slate": {
        "default_accent": "#2563eb",
        "text_main": "#0f172a",
        "text_body": "#334155",
        "text_muted": "#64748b",
        "border_light": "#e2e8f0",
        "row_alt": "#f8fafc",
        "table_head_bg": "#0f172a",
        "table_head_fg": "#ffffff",
        "table_cat_bg": "#f8fafc",
        "h1_align": "left",
        "box_mode": "light-grid",
        "h2_mode": "left-bar-thin",
        "cta_radius": "10px",
    },
    "nordic-emerald": {
        "default_accent": "#059669",
        "text_main": "#0f172a",
        "text_body": "#374151",
        "text_muted": "#6b7280",
        "border_light": "#e5e7eb",
        "row_alt": "#f9fafb",
        "table_head_bg": "ACCENT_DARK",
        "table_head_fg": "AUTO_ON_DARK_ACCENT",
        "table_cat_bg": "ACCENT_SOFT_BG",
        "h1_align": "left",
        "box_mode": "tinted-grid",
        "h2_mode": "underline",
        "cta_radius": "999px",
    },
    "obsidian-amber": {
        "default_accent": "#d97706",
        "text_main": "#18181b",
        "text_body": "#3f3f46",
        "text_muted": "#71717a",
        "border_light": "#e4e4e7",
        "row_alt": "#fafafa",
        "table_head_bg": "#18181b",
        "table_head_fg": "#ffffff",
        "table_cat_bg": "#f4f4f5",
        "h1_align": "center",
        "box_mode": "dark-grid",
        "h2_mode": "numbered",
        "cta_radius": "8px",
    },
    "classic-orange": {
        "default_accent": "#ff4800",
        "text_main": "#1d1d1f",
        "text_body": "#1d1d1f",
        "text_muted": "#86868b",
        "border_light": "#f5f5f7",
        "row_alt": "#fbfbfb",
        "table_head_bg": "ACCENT",
        "table_head_fg": "AUTO_ON_ACCENT",
        "table_cat_bg": "#f5f5f7",
        "h1_align": "center",
        "box_mode": "dark-list",
        "h2_mode": "left-bar-thick",
        "cta_radius": "30px",
    },
}


def validate_hex_color(color: str) -> str:
    val = str(color or "").strip()
    if not val:
        return ""
    if not HEX_RE.match(val):
        raise ValueError(f"Invalid hex color '{val}'. Expected 6-digit hex format like '#2563EB'.")
    return val.lower()


def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0, min(255, r)):02x}{max(0, min(255, g)):02x}{max(0, min(255, b)):02x}"


def relative_luminance(hex_color: str) -> float:
    """W3C WCAG 2.1 relative luminance in [0.0, 1.0]."""
    r, g, b = _hex_to_rgb(hex_color)
    def chan(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
    return 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b)


def mix_with_white(hex_color: str, white_ratio: float) -> str:
    r, g, b = _hex_to_rgb(hex_color)
    nr = round(r * (1.0 - white_ratio) + 255 * white_ratio)
    ng = round(g * (1.0 - white_ratio) + 255 * white_ratio)
    nb = round(b * (1.0 - white_ratio) + 255 * white_ratio)
    return _rgb_to_hex(nr, ng, nb)


def darken_hex(hex_color: str, factor: float = 0.65) -> str:
    r, g, b = _hex_to_rgb(hex_color)
    return _rgb_to_hex(round(r * factor), round(g * factor), round(b * factor))


def contrast_text_on(bg_hex: str) -> str:
    """Returns WCAG-readable foreground (#111827 or #ffffff) on bg_hex."""
    return "#111827" if relative_luminance(bg_hex) > 0.42 else "#ffffff"


def readable_accent_on_light(accent_hex: str) -> str:
    """Darkens bright accents (e.g. yellow/cyan) so text/links remain readable on white backgrounds."""
    if relative_luminance(accent_hex) > 0.42:
        return darken_hex(accent_hex, 0.55)
    return accent_hex


def get_theme_tokens(theme_name: str, accent_override: str = "") -> Dict[str, str]:
    t_name = str(theme_name or "editorial-slate").strip().lower()
    if t_name not in THEME_DEFAULTS:
        raise ValueError(f"Unknown theme '{t_name}'. Available themes: {', '.join(AVAILABLE_THEMES)}.")

    base = dict(THEME_DEFAULTS[t_name])
    accent = validate_hex_color(accent_override) or base["default_accent"]
    accent_dark = darken_hex(accent, 0.72)
    accent_text = readable_accent_on_light(accent)
    accent_on_bg = contrast_text_on(accent)
    accent_soft_bg = mix_with_white(accent, 0.92)
    accent_soft_border = mix_with_white(accent, 0.72)

    head_bg = base["table_head_bg"]
    if head_bg == "ACCENT":
        head_bg = accent
    elif head_bg == "ACCENT_DARK":
        head_bg = accent_dark

    head_fg = base["table_head_fg"]
    if head_fg == "AUTO_ON_ACCENT":
        head_fg = accent_on_bg
    elif head_fg == "AUTO_ON_DARK_ACCENT":
        head_fg = contrast_text_on(head_bg)

    cat_bg = accent_soft_bg if base["table_cat_bg"] == "ACCENT_SOFT_BG" else base["table_cat_bg"]

    return {
        "name": t_name,
        "accent": accent,
        "accent_dark": accent_dark,
        "accent_text": accent_text,
        "accent_on_bg": accent_on_bg,
        "accent_soft_bg": accent_soft_bg,
        "accent_soft_border": accent_soft_border,
        "text_main": base["text_main"],
        "text_body": base["text_body"],
        "text_muted": base["text_muted"],
        "border_light": base["border_light"],
        "row_alt": base["row_alt"],
        "table_head_bg": head_bg,
        "table_head_fg": head_fg,
        "table_cat_bg": cat_bg,
        "h1_align": base["h1_align"],
        "box_mode": base["box_mode"],
        "h2_mode": base["h2_mode"],
        "cta_radius": base["cta_radius"],
    }


MAX_CONFIG_BYTES = 1 * 1024 * 1024  # 1 MB guard for theme_config.json


def load_config(config_path: Path = DEFAULT_CONFIG_PATH) -> Dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    if config_path.is_file():
        try:
            if config_path.stat().st_size > MAX_CONFIG_BYTES:
                print(f"[WARN] Theme config exceeds size limit ({MAX_CONFIG_BYTES} bytes); using defaults.", file=sys.stderr)
            else:
                loaded = json.loads(config_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    cfg.update(loaded)
        except Exception as exc:
            print(f"[WARN] Could not parse theme config '{config_path}' ({exc}); using defaults.", file=sys.stderr)
    cfg["available_themes"] = list(AVAILABLE_THEMES)
    return cfg


def save_config(
    theme: str,
    accent_color: str = "",
    with_cta: bool = False,
    confirmed: bool = True,
    config_path: Path = DEFAULT_CONFIG_PATH,
    default_stock: str = "10",
    sku_nomenclature: str = "[BRAND]-[MODEL]-[SKU] / [PARENT]-[STORAGE]-[RAM]-[COLOR]",
    enable_extra_attributes: bool = False,
) -> Dict[str, Any]:
    t_name = str(theme).strip().lower()
    if t_name not in THEME_DEFAULTS:
        raise ValueError(f"Unknown theme '{t_name}'. Available: {', '.join(AVAILABLE_THEMES)}.")
    clean_accent = validate_hex_color(accent_color)
    clean_stock = str(default_stock if default_stock not in (None, "") else "10").strip()
    clean_nom = str(sku_nomenclature or "[BRAND]-[MODEL]-[SKU] / [PARENT]-[STORAGE]-[RAM]-[COLOR]").strip()
    cfg = {
        "default_theme": t_name,
        "default_accent_color": clean_accent,
        "default_with_cta": bool(with_cta),
        "default_stock": clean_stock,
        "sku_nomenclature": clean_nom,
        "enable_extra_attributes": bool(enable_extra_attributes),
        "confirmed_by_user": bool(confirmed),
        "available_themes": list(AVAILABLE_THEMES),
    }
    if config_path.suffix.lower() != ".json":
        raise ValueError(f"Config path must end with '.json' (got '{config_path}').")
    config_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=str(config_path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fw:
            fw.write(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
        os.replace(tmp_name, config_path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return cfg


def resolve_theme_options(
    cli_theme: Optional[str] = None,
    cli_accent: Optional[str] = None,
    cli_with_cta: Optional[bool] = None,
    json_meta: Optional[Dict[str, Any]] = None,
    config_path: Path = DEFAULT_CONFIG_PATH,
) -> Tuple[Dict[str, str], bool]:
    """Resolves effective (theme_tokens, with_cta) using priority: CLI > JSON metadata > theme_config.json."""
    cfg = load_config(config_path)
    meta = json_meta or {}

    eff_theme = cli_theme or meta.get("theme") or cfg.get("default_theme") or "editorial-slate"
    eff_accent = (
        cli_accent
        if cli_accent is not None
        else (meta.get("accent_color") if meta.get("accent_color") is not None else cfg.get("default_accent_color", ""))
    )
    if cli_with_cta is not None:
        eff_cta = cli_with_cta
    elif "include_cta" in meta:
        eff_cta = bool(meta["include_cta"])
    else:
        eff_cta = bool(cfg.get("default_with_cta", False))

    return get_theme_tokens(eff_theme, eff_accent), eff_cta


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect or update persistent default WooCommerce HTML theme & brand color.")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG_PATH), help="Path to theme_config.json.")
    parser.add_argument("--show", action="store_true", help="Display active default theme configuration.")
    parser.add_argument("--set-default", default="", help="Set persistent default theme (editorial-slate|nordic-emerald|obsidian-amber|classic-orange).")
    parser.add_argument("--accent-color", default=None, help="Set custom brand hex accent color (e.g. '#6D28D9'), or '' to use theme default.")
    parser.add_argument("--with-cta", action="store_true", help="Enable bottom CTA buttons by default.")
    parser.add_argument("--no-cta", action="store_true", help="Disable bottom CTA buttons by default.")
    parser.add_argument("--default-stock", default=None, help="Set default stock quantity per variant (default: '10').")
    parser.add_argument("--nomenclature", default=None, help="Set SKU/product naming nomenclature convention.")
    parser.add_argument("--enable-extra-attributes", action="store_true", help="Enable Attribute 4+ extra attributes by default.")
    parser.add_argument("--disable-extra-attributes", action="store_true", help="Disable Attribute 4+ extra attributes by default.")
    parser.add_argument("--reset", action="store_true", help="Reset configuration to clean neutral defaults.")
    args = parser.parse_args()

    cfg_path = Path(args.config)

    try:
        if args.reset:
            cfg = save_config(
                "editorial-slate", "", False, confirmed=False, config_path=cfg_path,
                default_stock="10",
                sku_nomenclature="[BRAND]-[MODEL]-[SKU] / [PARENT]-[STORAGE]-[RAM]-[COLOR]",
                enable_extra_attributes=False,
            )
            print(f"[OK] Reset theme config to neutral defaults: {cfg_path}")
            print(json.dumps(cfg, indent=2))
            return

        if args.set_default:
            current = load_config(cfg_path)
            accent = args.accent_color if args.accent_color is not None else current.get("default_accent_color", "")
            with_cta = True if args.with_cta else (False if args.no_cta else bool(current.get("default_with_cta", False)))
            d_stock = args.default_stock if args.default_stock is not None else str(current.get("default_stock", "10"))
            nom = args.nomenclature if args.nomenclature is not None else str(current.get("sku_nomenclature", DEFAULT_CONFIG["sku_nomenclature"]))
            extra_attrs = (
                True if args.enable_extra_attributes
                else (False if args.disable_extra_attributes else bool(current.get("enable_extra_attributes", False)))
            )
            cfg = save_config(
                args.set_default, accent, with_cta, confirmed=True, config_path=cfg_path,
                default_stock=d_stock, sku_nomenclature=nom, enable_extra_attributes=extra_attrs,
            )
            tokens = get_theme_tokens(cfg["default_theme"], cfg["default_accent_color"])
            print(
                f"[OK] Saved default config: theme='{tokens['name']}' (accent={tokens['accent']}, "
                f"cta={'ON' if cfg['default_with_cta'] else 'OFF'}, stock={cfg['default_stock']}, "
                f"extra_attrs={'ON' if cfg['enable_extra_attributes'] else 'OFF'}) -> {cfg_path}"
            )
            return

        cfg = load_config(cfg_path)
        tokens = get_theme_tokens(cfg["default_theme"], cfg.get("default_accent_color", ""))
        print(json.dumps({**cfg, "resolved_accent": tokens["accent"], "cta_button_text_contrast": tokens["accent_on_bg"]}, indent=2))
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
