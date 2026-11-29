---
name: ai-content-management-and-pim-skill
description: "Autonomous end-to-end WooCommerce PIM & catalog production workflow (V4.4 Parent-First Audit Gate): automatic EN/FR language detection, interactive offline theme & brand color studio (4 themes + custom #HEX accent with WCAG contrast), verified product sourcing, optional weight policy, adaptive editorial formula (compact/standard/longform/custom), 3-persona factual & AIOSEO copywriting, security-hardened single-command QA + HTML + Parent-Child WooCommerce CSV pipeline, and optional taxonomy verification."
version: "4.4.0"
---

# WooCommerce PIM & Catalog Production Workflow (V4.4 — Parent-First Audit Gate)

This skill turns raw product requests (single model or full catalog batch, High-Tech or Home Appliances, in **English or French**) into **QA-certified Parent Product JSONs**, **themed responsive LONG + SHORT HTML descriptions** (with full technical specifications embedded inside the LONG HTML), and **import-ready WooCommerce Parent-Child CSV files** (`variable` + `variation`), with optional **store taxonomy verification**.

All bundled Python scripts run on **Python 3.9+ standard library only** (zero third-party `pip` installs) with defense-in-depth security hardening (HTML/XSS escaping, safe `http(s)` URL validation, CSV formula neutralization, path traversal & slug collision protection, 10 MB DoS guard, and atomic writes). Resolve all paths relative to `<SKILL_DIR>`.

---

## Core Architecture & Non-Negotiable Rules

1. **Upfront EN / FR Language Detection**: Detect `en` or `fr` from the user request before drafting. Author all prose, headings, specs labels, SEO metadata, and attributes in that language and set `generation_metadata.language`.
2. **Parent-First Audit Gate**: Every structural, factual, SEO, word-count, and anti-hyperbole audit MUST pass 100% (`exit 0`) on the **Parent Product JSON** *before* compiling HTML or expanding CSV variations.
3. **Never Hand-Write HTML**: Author structured Parent JSONs from `reference/schemas/` and let `scripts/run_pipeline.py` compile `long-<slug>.html` and `short-<slug>.html`.
4. **No Standalone Specs HTML**: Technical specs live inside `long_description` (`long-<slug>.html`). Never generate a separate `specs-*.html`.
5. **Zero Blind Cartesian Variants (`paired_variants`)**: Never cross-multiply Colors × RAM × Storage blindly. Declare only exact valid manufacturer configurations in root `paired_variants[]`.
6. **Anti-Hallucination & Optional Weight Policy**: Verify all specs online; never invent SKUs, weights, dimensions, battery capacities, or colors. Weight is **strictly optional** (no category min/max bounds) — omit if unpublished; when verified, record net weight (including multi-unit specs) in `full_specs` without confusing it with gross WooCommerce shipping weight.
7. **Three Neutral Customer-Facing Source Links**: Zero links to review/competitor sites (`gsmarena.com`, `kimovil.com`, `versus.com`, `frandroid.com`, `lesnumeriques.com`). Include only safe `http(s)` links: `[Brand] Official Store`, `Generic Web Search` (FR: `Recherche Générique`), and `Technical Specifications Search` (FR: `Recherche Spécialisée IA`).
8. **Unit-by-Unit Copywriting**: Never use scripts to procedurally generate marketing paragraphs. Author each model individually.
9. **Default Storefront Guardrails**: CTA buttons are **OFF** by default (`--with-cta` is opt-in); WooCommerce exports use **Attributes 1–3 only** (`Color`, `Storage`, `RAM`) by default (`Attribute 4+` requires explicit user request + `--enable-extra-attributes`); `default_stock` defaults to `"10"`.
10. **Strict Skill vs. Workspace Isolation**: Always save `product-data/`, `output/`, and WooCommerce CSVs inside the **user's active workspace (`<WORKSPACE_DIR>`)** — **never** inside `<SKILL_DIR>`.

---

## On-Demand Reference Modules (Progressive Disclosure)

Keep context lean — read the relevant module in `reference/` **only when your task requires it**:

| Load this file | When to read it |
| :--- | :--- |
| [`reference/onboarding-and-config.md`](./reference/onboarding-and-config.md) | First-time onboarding (`confirmed_by_user: false`), custom store parameters, or updating persistent studio defaults (`theme_registry.py`). |
| [`reference/copywriting-guide.md`](./reference/copywriting-guide.md) | Drafting or revising Parent JSON copy, `editorial_formula` presets (`compact`/`standard`/`longform`/`custom`), Standard B titles, 10–14 tags, and WooCommerce attribute rules. |
| [`reference/example-product.json`](./reference/example-product.json) | Before drafting your first Parent JSON, to inspect a complete 100% QA-passing reference structure. |
| [`reference/REFERENCE.md`](./reference/REFERENCE.md) | Full technical manual: 9 category schemas (`#schema-table`), weight/source policies (`#schemas-categories`), all CLI flags & 10 scripts (`#pipeline-cli`), security & QA troubleshooting (`#quick-troubleshooting`). |
| [`reference/PROMPT_LIBRARY.md`](./reference/PROMPT_LIBRARY.md) | Ready-to-use operator prompt templates (single flagship, batch + taxonomy, appliances, bilingual, rebranding). |

---

## Step 0 — Language Detection & Studio Configuration

1. Lock `generation_metadata.language` to `"en"` or `"fr"` based on the user's request.
2. Apply the **4-Priority Non-Blocking Policy**:
   - **Priority 1 (Explicit)**: Apply any theme, `#RRGGBB` accent, CTA, stock, nomenclature, extra attributes, or inventory file specified by the user.
   - **Priority 2 (Saved Default)**: Check `reference/theme_config.json` (or `python <SKILL_DIR>/scripts/theme_registry.py --show`). If `"confirmed_by_user": true`, apply silently.
   - **Priority 3 (First-Time Interactive Onboarding)**: If `"confirmed_by_user": false` in an interactive session, read [`reference/onboarding-and-config.md`](./reference/onboarding-and-config.md), share `<SKILL_DIR>/reference/html/theme-preview.html`, ask one concise onboarding message, and persist via `theme_registry.py --set-default ...`.
   - **Priority 4 (Autonomous Batch Fallback)**: For unattended/immediate runs, proceed directly with `reference/theme_config.json` (`editorial-slate`, CTA `OFF`, `default_stock="10"`, `Attribute 4` disabled).

---

## Step 1 — Product Intelligence & Schema Selection

1. Verify live manufacturer data: commercial name, Global/International primary SKU, dimensions, optional verified net weight, chipset, display, camera/capacity, battery/energy class, **Standard** (sellable) vs **Exclusive** colors, and exact `paired_variants[]`.
2. Select the matching V4.4 JSON skeleton from `reference/schemas/` (see [`reference/REFERENCE.md#schema-table`](./reference/REFERENCE.md#schema-table)):
   - `TECH`: `smartphone`, `pc_portable`, `pc_bureau`, `peripherique`, `stockage`, `imprimante`, `audio`, `wearable`
   - `APPLIANCE`: `appliance`
3. Save the Parent JSON in `<WORKSPACE_DIR>/product-data/<brand>/<slug>.json` with `"template_version": "4.4"` and `"schema_version": "4.4"`.

---

## Step 2 — 3-Persona Copywriting & Structural Integration (Parent JSON)

Read [`reference/copywriting-guide.md`](./reference/copywriting-guide.md) whenever authoring or revising product copy, and enforce all core invariants:
- **Persona 1 (Factual Copywriter)**: 0 hyperboles, tier-calibrated factual tone, pure product `intro_paragraph` (no store/shipping pitch).
- **Persona 2 (AIOSEO Expert)**: 0% sentences > 20 words, 31–49% transition words (sweet spot 35–40%), declared `generation_metadata.editorial_formula` (`compact` 300–450 / `standard` 450–650 / `longform` 700–1000 / `custom`), Standard B titles, and 10–14 enriched WooCommerce tags.
- **Persona 3 (V4 Integrator)**: `full_specs` (or `full_specs_table`) inside `long_description` before optional `cta`, 4 `experience_box.items`, 3–4 `short_description.features`, standard specifications disclaimer + 3 neutral sources, Attributes 1–3 synced with `paired_variants[]`.

---

## Step 3 — Single-Command 6-Gate QA, HTML & WooCommerce CSV Pipeline

Run the unified orchestrator `scripts/run_pipeline.py` (4 blocking JSON QA gates → themed LONG + SHORT HTML + Parent-Child WooCommerce CSV → HTML & XSS validation):

```bash
python <SKILL_DIR>/scripts/run_pipeline.py \
  --input "<product-data-dir-or-file>" \
  --outdir "<output-dir>/compiled" \
  --output-csv "<output-dir>/woocommerce-import.csv" \
  --lang auto \
  --store-name "<Store Name>"
```

Common optional flags (full CLI & individual scripts in [`reference/REFERENCE.md#pipeline-cli`](./reference/REFERENCE.md#pipeline-cli)): `--theme`, `--accent-color "#RRGGBB"`, `--default-stock "10"`, `--enable-extra-attributes`, `--with-cta --store-url "..." --cta-label "..."`, `--taxonomy-csv "<categories.csv>"`, `--strict-data`.

If any gate fails (`exit 1`), fix the reported field directly in the Parent Product JSON (optionally run `scripts/copywriting_remediation.py rewrite --products-dir "<dir>"` for quick hyperbole cleanup, then polish manually) and re-run `scripts/run_pipeline.py` until `[ALL 6 GATES PASSED]` (`exit 0`).

---

## Completion Checklist

A run is complete only when **all** items below succeed with exit code `0`:
- [ ] Language (`en` or `fr`) detected from the user before drafting and recorded in `generation_metadata.language`.
- [ ] Parent Product JSON saved in `<WORKSPACE_DIR>` with verified specs (weight omitted if unverified), `paired_variants`, `generation_metadata.editorial_formula`, and 3 neutral `http(s)` sources.
- [ ] `scripts/run_pipeline.py` returns `[ALL 6 GATES PASSED]` (`exit 0`): all 4 JSON QA gates passed, themed `long-*.html` + `short-*.html` compiled and validated (no standalone `specs-*.html`, 0 XSS/unsafe patterns), and Parent-Child WooCommerce CSV built with 0 duplicate SKUs.
- [ ] Final delivery summary explicitly reports the applied language, theme/accent color, CTA mode, `default_stock`, `sku_nomenclature`, WooCommerce attributes mode (`Attributes 1–3` default vs `extra_attributes` enabled), and editorial formula (`preset`, target word range, H2 layout, and measured `T/N` ratio).
