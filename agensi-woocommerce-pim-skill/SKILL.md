---
name: ai-content-management-and-pim-skill
description: "Autonomous end-to-end WooCommerce PIM & catalog production workflow (V4.4 Parent-First Audit Gate): automatic EN/FR language detection, interactive offline theme & brand color studio (4 themes + custom #HEX accent with WCAG contrast), verified product sourcing, optional weight policy, adaptive editorial formula (compact/standard/longform/custom), 3-persona factual & AIOSEO copywriting, security-hardened single-command QA + HTML + Parent-Child WooCommerce CSV pipeline, and optional taxonomy verification."
version: "4.4.0"
---

# WooCommerce PIM & Catalog Production Workflow (V4.4 — Parent-First Audit Gate)

This skill turns raw product requests (single model or full catalog batch, High-Tech or Home Appliances, in **English or French**) into **QA-certified Parent Product JSONs**, **themed responsive LONG + SHORT HTML descriptions** (with full technical specifications embedded inside the LONG HTML), and **import-ready WooCommerce Parent-Child CSV files** (`variable` + `variation`), with optional **store taxonomy verification**.

All bundled Python scripts run on **Python 3.9+ standard library only** (zero third-party `pip` installs required) and enforce defense-in-depth security hardening (HTML/XSS escaping, safe `http(s)` URL validation, CSV formula injection neutralization, path traversal & slug collision protection, 10 MB DoS guard, and atomic file writes). Resolve all script and reference paths relative to this skill's root directory (`<SKILL_DIR>`).

For the complete indexed technical reference manual (schemas, CLI options, attribute/stock/nomenclature rules, security, and troubleshooting), see [`reference/REFERENCE.md`](./reference/REFERENCE.md). For a complete, 100% QA-passing reference structure before drafting, inspect `<SKILL_DIR>/reference/example-product.json`.

---

## Core Architecture & Non-Negotiable Rules

1. **Upfront EN / FR Language Detection**: Before drafting any product JSON, automatically detect the user's language (`en` or `fr`) from their request (or use the language they explicitly ask for). Write **all** editorial copy, H1/H2 headings, specs table labels, SEO metadata, and WooCommerce attributes in that language, and record `"language": "en"` or `"language": "fr"` inside `generation_metadata`.
2. **Parent-First Audit Gate**: Every structural, factual, SEO, word-count, and anti-hyperbole audit MUST pass 100% (`exit 0`) on the **Parent Product JSON** *before* compiling HTML or expanding variants into CSV rows.
3. **Never Hand-Write HTML**: Always author the structured Parent Product JSON from `reference/schemas/` and let `scripts/run_pipeline.py` (or `build_product_pack.py` / `compile_woocommerce_csv.py`) compile `long-<slug>.html` and `short-<slug>.html`.
4. **No Standalone Specs HTML**: Technical specifications are embedded directly inside `long_description` (`long-<slug>.html`). Never generate a separate `specs-*.html` file.
5. **Zero Blind Cartesian Variants (`paired_variants`)**: Never cross-multiply all colors × all RAM × all storage blindly. Always declare exact valid manufacturer pairings in root `paired_variants[]`.
6. **Anti-Hallucination Verification**: Never invent SKUs, weights, dimensions, battery capacities, or color lists from memory. Verify technical specs against official manufacturer pages and reputable specs databases in real time.
7. **Three Neutral Customer-Facing Source Links**: Outbound links inside customer-facing JSON/HTML must contain **zero** links to review/competitor websites (no `gsmarena.com`, `kimovil.com`, `versus.com`, `frandroid.com`, `lesnumeriques.com`). Include only safe `http(s)` links:
   - Source 1: `[Brand] Official Store` (official product page URL)
   - Source 2: `Generic Web Search` / `Recherche Générique` (`https://www.google.com/search?q=[Brand]+[Model]`)
   - Source 3: `Technical Specifications Search` / `Recherche Spécialisée IA` (`https://www.google.com/search?q=[Brand]+[Model]+specifications`)
8. **Unit-by-Unit Copywriting**: Never use scripts to procedurally generate marketing paragraphs. Author each model's copy individually for natural, factual prose.
9. **Optional Product Weight (No Category Min/Max Ranges)**: Product weight is **strictly optional** and **no hardcoded category min/max bounds** are enforced. See [Weight Policy & E-Commerce Complexity](#weight-policy--e-commerce-complexity) below.
10. **Strict Skill vs. Workspace Isolation**: Always save generated `product-data/` JSONs, compiled HTML packs (`output/`), and WooCommerce CSVs inside the **user's active project/workspace directory** — **never** inside `<SKILL_DIR>` (the skill installation folder). Keep `<SKILL_DIR>` clean and read-only for distribution (and use a space-free kebab-case folder name such as `ai-content-management-and-pim-skill` to avoid CLI quoting errors).

---

## Weight Policy & E-Commerce Complexity

Product weight is intentionally **optional** across all categories (`category_specs_map.json`, `validate_product_data.py`, `audit_json_structure.py`, `compile_woocommerce_csv.py`) because weight is notoriously complex and unreliable to automate globally:

1. **Net Weight vs. Gross Shipping Weight**: Manufacturers publish **net device weight** (product alone), whereas WooCommerce shipping calculators require **gross packaged weight** (box, charger, cables, manuals, protective foam, pallet). Using net weight for shipping causes under-billed postage.
2. **Variant & Regional Drift**: Within a single Parent product, weight varies depending on chassis finish (glass, titanium, vegan leather), battery/storage edition, watch strap, or regional inbox accessories.
3. **Multi-Unit & Bulky Products**: Split air conditioners (indoor + outdoor unit), home-cinema bundles, and modular appliances have multiple distinct weights that cannot be reduced to a single scalar number.
4. **Unpublished Manufacturer Data**: Many accessories, local models, and OEM references do not publish a verified weight.

**Operational Rule**:
- **Never estimate or fabricate a weight.** If the manufacturer does not publish a verified weight, omit `key_specifications.weight` / `weight_kg` and leave `Attribute 4` empty (zero errors, zero warnings).
- When a verified **net weight** is available, include it for customer information inside `full_specs` (including multi-unit notation such as `"11 kg (indoor) / 28 kg (outdoor)"` when applicable).
- Only populate `woocommerce_csv["Attribute 4 name"] = "Weight"` (or `"Poids"`) if you want weight displayed as a storefront attribute; never confuse this display attribute with WooCommerce's native shipping `Weight (kg)` / Shipping Classes, which merchants should maintain directly from physical warehouse/parcel measurements.

---

## Configurable Store Parameters (Defaults)

Extract these from the user prompt if provided; otherwise apply the neutral defaults without unnecessary back-and-forth:

| Parameter | Description | Neutral Default |
| :--- | :--- | :--- |
| `language` | Output language (`en` or `fr`) — **auto-detected from user prompt before drafting** | Detected from user (`en` fallback) |
| `store_name` | Storefront brand name for SEO titles & tags | `Official Store` |
| `store_url` | Secondary CTA destination URL (used only when CTA is enabled) | `https://example.com/store` |
| `cta_label` | Secondary CTA button label (used only when CTA is enabled) | `Visit Official Store` (FR: `Voir la Boutique Officielle`) |
| `city` | Optional target city/region for local-intent meta title & tags | *(omit if global)* |
| `currency` | Price currency code (`USD`, `EUR`, etc.) | `USD` |
| `default_stock` | Default stock quantity per variant on first production (asked at onboarding) | `10` |
| `sku_nomenclature` | SKU & naming convention to follow across parents, variations, and slugs | `[BRAND]-[MODEL]-[SKU]` / `[PARENT]-[STORAGE]-[RAM]-[COLOR]` |
| `inventory_file` | Optional attached CSV / XLSX / JSON listing available models, variants, stock, colors, and prices *(a cleaned file accelerates agent processing)* | *(optional)* |
| `extra_attributes` | Additional WooCommerce attributes beyond Attributes 1–3 (`Attribute 4` is disabled by default; `Attribute 5` is removed; extra attributes are opt-in on user request) | `OFF` *(Attributes 1–3 only)* |
| `editorial_preset` | Editorial word-count profile (`compact`, `standard`, `longform`, or `custom`) | `standard` (auto-adapt to user target) |
| `theme` | Visual template layout (`editorial-slate`, `nordic-emerald`, `obsidian-amber`, `classic-orange`) | Saved default in `reference/theme_config.json` (`editorial-slate`) |
| `accent_color` | Custom brand accent hex color (`#RRGGBB`, auto WCAG contrast) | Theme default (or saved in `reference/theme_config.json`) |
| `with_cta` | Render bottom CTA buttons in `long-*.html` (`--with-cta` flag) | `false` (disabled by default, opt-in) |
| `taxonomy_csv` | Optional WooCommerce categories export CSV for exact category validation | *(skip if not provided)* |

---

## Step 0 — Language Detection, Onboarding (Theme, Stock, Nomenclature & Catalog File)

1. **Detect Language First (`en` or `fr`)**: Identify whether the user wrote in English or French (or specified a target storefront language) and lock `generation_metadata.language` to `"en"` or `"fr"`.
2. **Resolve Visual Theme, Default Stock, Nomenclature, Extra Attributes & Catalog File (4-Priority Non-Blocking Policy)**:
   - **Priority 1 (Explicit Request)**: If the user already specified theme, `#RRGGBB` accent color, CTA, default stock, nomenclature, extra attributes, or attached a catalog/inventory file (CSV, XLSX, JSON, etc.), apply those values directly.
   - **Priority 2 (Saved Persistent Default)**: Inspect `reference/theme_config.json` (or run `python <SKILL_DIR>/scripts/theme_registry.py --show`). If `"confirmed_by_user": true`, apply the saved defaults silently without asking again.
   - **Priority 3 (First-Time Interactive Onboarding)**: If `"confirmed_by_user": false` AND the session is interactive (the user did not request an unattended/default-only run), share `<SKILL_DIR>/reference/html/theme-preview.html` (100% offline studio) and ask **one concise onboarding message** covering:
     - **Visual Theme, Accent Color & CTA**: preferred theme (`editorial-slate`, `nordic-emerald`, `obsidian-amber`, `classic-orange`), optional `#RRGGBB` brand accent color, and CTA `OFF` (default) or `ON`.
     - **Default Stock**: stock quantity to assign per variant on first production (defaults to **`10`** if left unspecified).
     - **Workflow Nomenclature**: SKU and naming convention to follow (e.g., `[BRAND]-[MODEL]-[SKU]` / `[PARENT]-[STORAGE]-[RAM]-[COLOR]` or the merchant's own SKU/naming convention).
     - **Optional Attached Inventory / Catalog File**: invite the user to attach any CSV (or other structured file) specifying available models, variants, colors, prices, and stock levels — noting that a **cleaned input file significantly speeds up agent processing** while applying the full workflow.
     - **Optional Extra WooCommerce Attributes**: clarify that only Attributes 1–3 (`Color`/`Couleur`, `Storage`/`Stockage`, `RAM`) are active by default (`Attribute 4` is disabled by default; `Attribute 5` is removed) and ask if they need any additional attributes.
     Then persist their choices as the new permanent default:
     ```bash
     python <SKILL_DIR>/scripts/theme_registry.py --set-default "<theme>" --accent-color "<#RRGGBB>" --default-stock "<10>" --nomenclature "<pattern>"
     # Append --with-cta if the user opted into CTA buttons
     # Append --enable-extra-attributes if the user explicitly requested Attribute 4 / extra attributes
     ```
   - **Priority 4 (Autonomous / Non-Interactive Fallback)**: If the user asks for an immediate batch/default run without questions, proceed directly with `reference/theme_config.json` (`editorial-slate`, CTA `OFF`, `default_stock="10"`, `Attribute 4` disabled).

---

## Step 1 — Product Intelligence & Schema Selection

1. **Verify Product Data Online**:
   - Confirm exact commercial name, **Global / International primary SKU** (avoid carrier-locked US or China-only SKUs unless requested), dimensions, optional verified weight (`g` or `kg` — omit if unverified), processor/chipset, display, camera/capacity, battery/energy class, and official **Standard** vs **Exclusive** colors.
   - Only **Standard** colors belong in sellable WooCommerce attributes and `paired_variants`.
   - Identify exact manufacturer RAM/Storage/Color pairings and record them in `paired_variants[]`.
2. **Select the Matching Neutral Schema** from `reference/schemas/` (and consult `reference/example-product.json` if needed):

| Product Category | Schema File (`reference/schemas/`) | `template_group` |
| :--- | :--- | :--- |
| Smartphone / Tablet | `Template_Pack_smartphone.json` | `TECH` |
| Laptop | `Template_Pack_pc_portable.json` | `TECH` |
| Desktop / Mini PC / AIO | `Template_Pack_pc_bureau.json` | `TECH` |
| Peripheral / Accessory | `Template_Pack_peripherique.json` | `TECH` |
| SSD / Removable Storage | `Template_Pack_stockage.json` | `TECH` |
| Printer / Scanner | `Template_Pack_imprimante.json` | `TECH` |
| Audio (Earbuds, Headphones, Speakers) | `Template_Pack_audio.json` | `TECH` |
| Wearable (Smartwatch, Fitness Band) | `Template_Pack_wearable.json` | `TECH` |
| Home Appliance / HVAC / Cooling | `Template_Pack_appliance.json` | `APPLIANCE` |

3. **Save the Parent Product JSON** in the **user's project workspace** (e.g., `<WORKSPACE_DIR>/product-data/<brand>/<slug>.json` — never inside `<SKILL_DIR>`) with `"template_version": "4.4"` and `"schema_version": "4.4"`.

---

## Step 2 — 3-Persona Copywriting & Adaptive Editorial Formula (Parent JSON)

Apply the three personas sequentially in the detected language (`en` or `fr`):

### Persona 1 — Factual Dynamic Copywriter
- **Zero Hyperboles**: Never use exaggerated promotional adjectives (`revolutionary`, `unmatched`, `breathtaking`, `ultimate`, `flawless`, `incredible`, `game-changer`, `spectacular`, `extraordinary`, `magical`, `stunning`, or French equivalents `ultime`, `révolutionnaire`, `inégalé`, `exceptionnel`, `époustouflant`, `parfait`, `magique`).
- **Tier-Calibrated Tone**:
  - *Entry-level*: practical reliability, ease of use, durability, budget value.
  - *Mid-range*: versatility, responsiveness, multimedia comfort, price-to-performance balance.
  - *Flagship / Premium*: precision engineering, high-throughput components, durable materials.
- **Pure Product Introduction (`intro_paragraph`)**: Focus 100% on real product capabilities and daily benefits. Do **not** include store shipping/guarantee sales pitches in `intro_paragraph`.

### Persona 2 — AIOSEO TruSEO Expert & Adaptive Editorial Formula Policy

Keep the **AIOSEO readability ratios invariant** while adapting the structural formula to the desired editorial word count (measured strictly on `intro_paragraph` + `sections[].paragraphs`, excluding the specs table):

- **Invariant Ratios**:
  - **Sentence Length**: **0% of sentences over 20 words** (aim for **12–18 words** per sentence, ~14 words average).
  - **Transition Word Rate**: strictly **> 30% and < 50%** (sweet spot **35%–40%**, derived as `target_transitions = round(0.365 * target_sentences)`).
  - **Paragraph Density**: **60–95 words** per paragraph (4–6 sentences); `intro_paragraph` **60–100 words** (4–6 sentences). Never start 3 consecutive sentences with the same word.

- **Pre-Calibrated Presets & Custom Formula**:

| Preset | Editorial Words (excl. specs table) | H2 Layout | Indicative Formula (`T/N`) | Recommended Use |
| :--- | :---: | :---: | :---: | :--- |
| **`compact`** | `300 – 450` words | `2 H2 × 2 §` *(or `3 H2 × 1 §`)* | ~`10/27` (`37.0%`) | Accessories, entry-level items, concise listings |
| **`standard`** *(default)* | `450 – 650` words | `3 H2 × 2 §` | `15/41` (`36.6%`) | Smartphones, tablets, home appliances |
| **`longform`** | `700 – 1000` words | `4–5 H2 × 2 §` | ~`22/60` (`36.7%`) | Flagships, laptops, high-ticket / deep SEO pages |
| **`custom`** | User-specified `[min..max]` | `2–6 H2 × 1–3 §` | `N = round(W_mid / 14)`, `T = round(0.365 * N)` | Any explicit merchant word-count brief |

- **Mandatory Formula Declaration & Live Adjustment**:
  1. Record the chosen formula in `generation_metadata.editorial_formula` (`preset`, `target_words_min`, `target_words_max`, `target_sentences`, `target_transitions`, `sections_count`, `paragraphs_per_section`, `rationale`). All QA scripts automatically inherit these exact bounds.
  2. Always report the applied formula in your final delivery summary (e.g., `Formula: standard | 450–650 editorial words | 3 H2 × 2 § | 15/41 transitions (36.6%)`).
  3. If the user asks to shorten or expand copy mid-workflow, update `generation_metadata.editorial_formula` and re-run `scripts/run_pipeline.py`.

- **Standard B Titles (No Generic "Technical Sheet / Specifications" Titles)**:
  - `short_description.seo.meta_title` (50–60 chars): `Buy [Brand] [Model] ([RAM]/[ROM]) | [Store]` (FR: `Acheter [Marque] [Modèle] ([RAM]/[ROM]) | [Boutique]`).
  - `long_description.seo.meta_title` (50–60 chars): `[Brand] [Model] [ROM]: [Top Spec 1] & [Top Spec 2] | [Store]`.
  - `long_description.h1`: `[Brand] [Model]: [Top Spec 1], [Top Spec 2] and [Top Spec 3]`.
- **Enriched WooCommerce Tags (`woocommerce_csv.Tags`)**: Provide **10 to 14** deduplicated comma-separated tags covering Brand, Model, Series, Category/OS, Network, Display, Camera/Capacity, Battery/Energy, Chipset/Motor, Key Feature, plus optional City and Store Name.

### Persona 3 — V4 Structural Integrator
- Place `full_specs` (or `full_specs_table` for appliances) **inside `long_description`**, strictly **before** any optional `cta`.
- Include exactly **4 items** in `long_description.experience_box.items` (`feature` + `benefice`/`benefit`) and **3–4 items** in `short_description.features`.
- Populate `long_description.full_specs.footer.disclaimer` with the standard informational specifications disclaimer and 3 neutral source links.
- **CTA buttons are OFF by default** in compiled HTML. Only pass `--with-cta` (or enable via `theme_registry.py --set-default ... --with-cta`) when explicitly requested.
- Follow the official WooCommerce attribute order in `woocommerce_csv`:
  1. `Attribute 1 name`: `Color` (or `Couleur`)
  2. `Attribute 2 name`: `Storage` (or `Stockage`) *(optional for audio/wearable/appliance)*
  3. `Attribute 3 name`: `RAM` *(optional for audio/wearable/appliance)*
  4. `Attribute 4` *(disabled by default)*: Leave empty (`Attribute 4 name: ""`, `Attribute 4 value(s): ""`, `Attribute 4 visible: "0"`, `Attribute 4 global: "0"`) unless explicitly requested by the user. `Attribute 5` is removed from default exports.
  5. **Extra Attributes (User-Requested Only)**: Any additional attribute (`Attribute 4`, `Attribute 5`, etc., such as `Processor`, `Weight`, `Warranty`, or custom store attributes) may be added **only when explicitly requested by the user**, passed via `--enable-extra-attributes` in `run_pipeline.py` / `compile_woocommerce_csv.py`.
- Synchronize `Attribute 1/2/3 value(s)` with the exact values present in root `paired_variants[]`.
- Apply the user's chosen `default_stock` (`"10"` by default if unspecified) and `sku_nomenclature` across `woocommerce_csv` and `paired_variants[]` (or import exact per-variant stock/color/price rows directly from any attached catalog CSV/file).

---

## Step 3 — Single-Command End-to-End QA, HTML & WooCommerce CSV Pipeline

Run the unified orchestrator `scripts/run_pipeline.py` on a single Parent JSON or an entire catalog folder. It automatically runs all **4 blocking Parent-First JSON QA gates**, compiles the themed **LONG + SHORT HTML** and consolidated **Parent-Child WooCommerce CSV** (`Type=variable` + `Type=variation`, 0 duplicate SKUs, CSV formula injection protection), and validates every generated HTML file for structure, exact editorial word count, and XSS safety:

```bash
python <SKILL_DIR>/scripts/run_pipeline.py \
  --input "<product-data-dir-or-file>" \
  --outdir "<output-dir>/compiled" \
  --output-csv "<output-dir>/woocommerce-import.csv" \
  --lang auto \
  --store-name "<Store Name>"
```

Useful optional flags:
- `--theme editorial-slate|nordic-emerald|obsidian-amber|classic-orange` — per-run theme override (defaults to `reference/theme_config.json`).
- `--accent-color "#RRGGBB"` — custom brand hex accent with automatic WCAG contrast.
- `--default-stock "10"` — default stock quantity for variants without an explicit stock value (defaults to `"10"`).
- `--enable-extra-attributes` — opt-in flag to include `Attribute 4+` columns in the exported WooCommerce CSV when explicitly requested by the user (`Attribute 4` is disabled by default; `Attribute 5` is removed from defaults).
- `--with-cta --store-url "https://example.com/store" --cta-label "Visit Official Store"` — enable optional bottom CTA buttons.
- `--taxonomy-csv "<path/to/categories.csv>"` — verify every `Categories` path (`Parent > Child`) against existing WooCommerce categories to prevent duplicate category creation.
- `--strict-data` — treat factual validator warnings as fatal errors.

If any gate fails (`exit 1`), fix the reported field directly in the Parent Product JSON (you may optionally use `scripts/copywriting_remediation.py rewrite --products-dir "<dir>"` for quick hyperbole cleanup, then polish manually) and re-run `scripts/run_pipeline.py` until `[ALL 6 GATES PASSED]` (`exit 0`).

*(Individual scripts remain directly callable whenever you want to re-run a single gate during iterative fixes: `audit_json_structure.py`, `validate_product_data.py`, `audit_aioseo_sentences.py`, `audit_batch_aioseo.py`, `copywriting_remediation.py`, `build_product_pack.py`, `compile_woocommerce_csv.py`, `validate_html_template.py`.)*

---

## Bundled Files Reference

- `scripts/run_pipeline.py` — Unified 6-stage orchestrator (4 JSON QA gates → HTML + WooCommerce CSV → HTML & security QA).
- `scripts/theme_registry.py` — 4 built-in themes, `#RRGGBB` custom brand color + WCAG contrast helper, and atomic persistent `reference/theme_config.json` CLI.
- `scripts/audit_json_structure.py` — V4 JSON structural, `editorial_formula`, optional weight, and `paired_variants` gate.
- `scripts/validate_product_data.py` — Category required specs, optional weight sanity check (no arbitrary category bounds), Attribute 1/2/3 sync, and strict `http(s)` source URL validator.
- `scripts/audit_aioseo_sentences.py` — Unitary EN/FR AIOSEO readability, transition rate, editorial word count, hyperbole & H1 auditor (honors `generation_metadata.language`).
- `scripts/audit_batch_aioseo.py` — Directory batch runner for `audit_aioseo_sentences.py`.
- `scripts/copywriting_remediation.py` — EN/FR hyperbole detector & atomic neutral rewriter.
- `scripts/build_product_pack.py` — Security-hardened HTML compiler for themed `short-*.html` + `long-*.html` (embedded specs, opt-in CTA, XSS escaping, URL validation, path traversal guard).
- `scripts/compile_woocommerce_csv.py` — End-to-end themed HTML + Parent-Child WooCommerce CSV compiler (CSV formula neutralization, slug collision protection, locale-aware pricing, taxonomy check).
- `scripts/validate_html_template.py` — Theme-agnostic strict validator + defense-in-depth HTML/XSS security check for compiled LONG + SHORT HTML.
- `reference/REFERENCE.md` — Complete indexed technical guide with section anchors and direct links to every schema, template, CLI flag, and troubleshooting rule.
- `reference/example-product.json` — Complete, 100% QA-passing Parent Product JSON reference example.
- `reference/theme_config.json` — Persistent default theme, brand accent hex color, CTA opt-in state, `default_stock`, `sku_nomenclature`, and `enable_extra_attributes`.
- `reference/schemas/` — 9 neutral V4.4 product pack JSON templates (with `editorial_formula` and optional weight) + `category_specs_map.json`.
- `reference/html/` — Offline interactive `theme-preview.html`, neutral HTML templates (`TEMPLATE_LONG.html`, `TEMPLATE_SHORT.html`, `TEMPLATE_APPLIANCE_LONG.html`, `TEMPLATE_APPLIANCE_SHORT.html`), and `Template-woocommerce-import.csv`.

---

## Completion Checklist

A run is complete only when **all** items below succeed with exit code `0`:
- [ ] Language (`en` or `fr`) detected from the user before drafting and recorded in `generation_metadata.language`.
- [ ] Parent Product JSON saved with verified specs (weight omitted if unverified), `paired_variants`, `generation_metadata.editorial_formula`, and 3 neutral `http(s)` sources.
- [ ] `scripts/run_pipeline.py` returns `[ALL 6 GATES PASSED]` (`exit 0`): all 4 JSON QA gates passed, themed `long-*.html` + `short-*.html` compiled and validated (no standalone `specs-*.html`, 0 XSS/unsafe patterns), and Parent-Child WooCommerce CSV built with 0 duplicate SKUs.
- [ ] Final delivery summary explicitly reports the applied language, theme/accent color, CTA mode, `default_stock`, `sku_nomenclature`, WooCommerce attributes mode (`Attributes 1–3` default vs `extra_attributes` enabled), and editorial formula (`preset`, target word range, H2 layout, and measured `T/N` ratio).
