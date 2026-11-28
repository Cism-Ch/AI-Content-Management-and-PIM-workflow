---
name: agensi-woocommerce-pim-skill
description: "Autonomous end-to-end WooCommerce PIM & catalog production workflow (V4.2 Parent-First Audit Gate): interactive offline theme & brand color studio (4 themes + custom #HEX accent with WCAG contrast), verified product sourcing, adaptive editorial formula (compact/standard/longform/custom), 3-persona factual & AIOSEO copywriting, blocking Python QA gates, LONG + SHORT HTML compilation with embedded specifications, Parent-Child WooCommerce CSV export, taxonomy verification, and 4-level existing store ID reconciliation."
version: "4.2.0"
---

# WooCommerce PIM & Catalog Production Workflow (V4 — Parent-First Audit Gate)

This skill turns raw product requests (single model or full catalog batch, High-Tech or Home Appliances) into **QA-certified Parent Product JSONs**, **responsive LONG + SHORT HTML descriptions** (with full technical specifications embedded inside the LONG HTML), and **import-ready WooCommerce Parent-Child CSV files** (`variable` + `variation`), with optional **store taxonomy checks** and **4-level existing Store ID reconciliation**.

All bundled Python scripts run on **Python 3.9+ standard library only** (zero third-party `pip` installs required). Resolve all script and template paths relative to this skill's root directory (`<SKILL_DIR>`).

---

## Core Architecture & Non-Negotiable Rules

1. **Parent-First Audit Gate**: Every structural, factual, SEO, and anti-hyperbole audit MUST pass 100% (`exit 0`) on the **Parent Product JSON** *before* compiling HTML or expanding variants into CSV rows.
2. **Never Hand-Write HTML**: Always author the structured Parent Product JSON from `reference/schemas/` and let `scripts/build_product_pack.py` or `scripts/compile_woocommerce_csv.py` compile `long-<slug>.html` and `short-<slug>.html`.
3. **No Standalone Specs HTML**: Technical specifications are embedded directly inside `long_description` (`long-<slug>.html`) immediately above `cta`. Never generate a separate `specs-*.html` file.
4. **Zero Blind Cartesian Variants (`paired_variants`)**: Never cross-multiply all colors × all RAM × all storage blindly. Always declare exact valid manufacturer pairings in root `paired_variants[]`.
5. **Anti-Hallucination Verification**: Never invent SKUs, weights, dimensions, battery capacities, or color lists from memory. Verify technical specs against official manufacturer pages and reputable specs databases in real time.
6. **Three Neutral Customer-Facing Source Links**: Outbound links inside customer-facing JSON/HTML must contain **zero** links to review/competitor websites (no `gsmarena.com`, `kimovil.com`, `versus.com`, `frandroid.com`, `lesnumeriques.com`). Include only:
   - Source 1: `[Brand] Official Store` (official product page URL)
   - Source 2: `Generic Web Search` (`https://www.google.com/search?q=[Brand]+[Model]`)
   - Source 3: `Technical Specifications Search` (`https://www.google.com/search?q=[Brand]+[Model]+specifications`)
7. **Unit-by-Unit Copywriting**: Never use scripts to procedurally generate marketing paragraphs. Author each model's copy individually for natural, factual prose.

---

## Configurable Store Parameters (Defaults)

Extract these from the user prompt if provided; otherwise apply the neutral defaults without stopping to ask unless critical pricing/store details are explicitly required by the user:

| Parameter | Description | Neutral Default |
| :--- | :--- | :--- |
| `store_name` | Storefront brand name for SEO titles & tags | `Official Store` |
| `store_url` | Secondary CTA destination URL (e.g., store locator / catalog page) | `https://example.com/store` |
| `cta_label` | Secondary CTA button label | `Visit Official Store` (FR: `Nos Boutiques Officielles`) |
| `city` | Optional target city/region for local-intent meta title & tags | *(omit if global)* |
| `currency` | Price currency code (`USD`, `EUR`, etc.) | `USD` |
| `language` | Output language for product copy & HTML labels (`en` or `fr`) | Match user request (`en` default) |
| `editorial_preset` | Editorial word-count profile (`compact`, `standard`, `longform`, or `custom`) | `standard` (auto-adapt to user target) |
| `theme` | Visual template layout (`editorial-slate`, `nordic-emerald`, `obsidian-amber`, `classic-orange`) | Saved default in `reference/theme_config.json` (`editorial-slate`) |
| `accent_color` | Custom brand accent hex color (`#RRGGBB`, auto WCAG contrast) | Theme default (or saved in `reference/theme_config.json`) |
| `with_cta` | Render bottom CTA buttons in `long-*.html` (`--with-cta` flag) | `false` (disabled by default, opt-in) |
| `taxonomy_csv` | Optional WooCommerce categories export CSV for exact category validation | *(skip if not provided)* |

---

## Step 0 — Theme, Brand Color & CTA Selection (One-Time Interactive Onboarding)

Before generating HTML, resolve the visual template using this **4-priority non-blocking policy**:

1. **Explicit Request**: If the user already specified a theme, accent color, or CTA preference in their prompt, pass `--theme`, `--accent-color`, and/or `--with-cta` directly.
2. **Saved Persistent Default**: Inspect `reference/theme_config.json` (or run `python <SKILL_DIR>/scripts/theme_registry.py --show`). If `"confirmed_by_user": true`, apply the saved default silently without asking again.
3. **First-Time Interactive Onboarding**: If `"confirmed_by_user": false` AND the session is interactive (the user did not request an unattended/default-only run), share the bundled **offline interactive previewer** `<SKILL_DIR>/reference/html/theme-preview.html` and ask the user **one concise question**:
   - Which layout theme they prefer (`editorial-slate`, `nordic-emerald`, `obsidian-amber`, `classic-orange`),
   - Optional brand accent hex color (`#RRGGBB` — tested live in the previewer with automatic WCAG contrast),
   - Whether bottom CTA buttons should stay `OFF` (default) or `ON`.
   Once they reply, persist their choice as the new permanent default so future runs use it automatically:
   ```bash
   python <SKILL_DIR>/scripts/theme_registry.py --set-default "<theme>" --accent-color "<#RRGGBB>"
   # Append --with-cta if the user opted into CTA buttons
   ```
4. **Autonomous / Non-Interactive Fallback**: If the user asks for an immediate default/batch run without questions, proceed directly with `reference/theme_config.json` (`editorial-slate`, CTA `OFF`).
| `store_export_csv` | Optional existing WooCommerce products export CSV for Store ID linking | *(skip if not provided)* |

---

## Step 1 — Product Intelligence & Schema Selection

1. **Verify Product Data Online**:
   - Confirm exact commercial name, **Global / International primary SKU** (avoid carrier-locked US or China-only SKUs unless requested), dimensions, numeric weight (`g` or `kg`), processor/chipset, display, camera/capacity, battery/energy class, and official **Standard** vs **Exclusive** colors.
   - Only **Standard** colors belong in sellable WooCommerce attributes and `paired_variants`.
   - Identify exact manufacturer RAM/Storage/Color pairings and record them in `paired_variants[]`.
2. **Select the Matching Neutral Schema** from `reference/schemas/`:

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

3. **Save the Parent Product JSON** in your working directory (e.g., `product-data/<brand>/<slug>.json`) with `"template_version": "4.0"` and `"schema_version": "4.0"`.

---

## Step 2 — 3-Persona Copywriting & V4 Structure (Parent JSON)

Apply the three personas sequentially when populating the Parent Product JSON:

### Persona 1 — Factual Dynamic Copywriter
- **Zero Hyperboles**: Never use exaggerated promotional adjectives (`revolutionary`, `unmatched`, `breathtaking`, `ultimate`, `flawless`, `incredible`, `game-changer`, `spectacular`, `extraordinary`, `magical`, `stunning`, or French equivalents `ultime`, `révolutionnaire`, `inégalé`, `exceptionnel`, `époustouflant`, `parfait`, `magique`).
- **Tier-Calibrated Tone**:
  - *Entry-level*: practical reliability, ease of use, durability, budget value.
  - *Mid-range*: versatility, responsiveness, multimedia comfort, price-to-performance balance.
  - *Flagship / Premium*: precision engineering, high-throughput components, durable materials.
- **Pure Product Introduction (`intro_paragraph`)**: Focus 100% on real product capabilities and daily benefits. Do **not** include store shipping/guarantee sales pitches in `intro_paragraph`.

### Persona 2 — AIOSEO TruSEO Expert & Adaptive Editorial Formula Policy

Because every storefront and product tier has different content depth requirements, **never force a rigid word count when the user asks for shorter or longer copy**. Instead, keep the **AIOSEO readability ratios invariant** while adapting the structural formula to the desired editorial word count (measured strictly on `intro_paragraph` + `sections[].paragraphs`, excluding the specifications table):

- **Invariant Ratios**:
  - **Sentence Length**: **0% of sentences over 20 words** (aim for **12–18 words** per sentence, ~14 words average).
  - **Transition Word Rate**: strictly **> 30% and < 50%** (sweet spot **35%–40%**, derived dynamically as `target_transitions = round(0.365 * target_sentences)`).
  - **Paragraph Density**: **60–95 words** per paragraph (4–6 sentences); `intro_paragraph` **60–100 words** (4–6 sentences). Never start 3 consecutive sentences with the same word.

- **Pre-Calibrated Presets & Dynamic Custom Formula**:

| Preset | Editorial Words (excl. specs table) | H2 Layout | Indicative Formula (`T/N`) | Recommended Use |
| :--- | :---: | :---: | :---: | :--- |
| **`compact`** | `300 – 450` words | `2 H2 × 2 §` *(or `3 H2 × 1 §`)* | ~`10/27` (`37.0%`) | Accessories, entry-level items, concise listings |
| **`standard`** *(default)* | `450 – 650` words | `3 H2 × 2 §` | `15/41` (`36.6%`) | Smartphones, tablets, home appliances |
| **`longform`** | `700 – 1000` words | `4–5 H2 × 2 §` | ~`22/60` (`36.7%`) | Flagships, laptops, high-ticket / deep SEO pages |
| **`custom`** | User-specified `[min..max]` | `2–6 H2 × 1–3 §` | `N = round(W_mid / 14)`, `T = round(0.365 * N)` | Any explicit merchant word-count brief |

- **Mandatory Formula Declaration & Live Adjustment**:
  1. Record the chosen formula in `generation_metadata.editorial_formula` (`preset`, `target_words_min`, `target_words_max`, `target_sentences`, `target_transitions`, `sections_count`, `paragraphs_per_section`, `rationale`). All QA scripts (`audit_json_structure.py`, `audit_aioseo_sentences.py`, `validate_html_template.py --data`) **automatically inherit** these exact bounds from the JSON.
  2. Always state the applied formula clearly in your final delivery report (e.g., `Formula: standard | 450–650 editorial words | 3 H2 × 2 § | 15/41 transitions (36.6%)`).
  3. If the user asks to shorten or expand copy mid-workflow, update `generation_metadata.editorial_formula` and the editorial sections accordingly, then re-run the QA gate.

- **Standard B Titles (No Generic "Technical Sheet / Specifications" Titles)**:
  - `short_description.seo.meta_title` (50–60 chars): `Buy [Brand] [Model] ([RAM]/[ROM]) | [Store]` (add `in [City]` if localized).
  - `long_description.seo.meta_title` (50–60 chars): `[Brand] [Model] [ROM]: [Top Spec 1] & [Top Spec 2] | [Store]`.
  - `long_description.h1`: `[Brand] [Model]: [Top Spec 1], [Top Spec 2] and [Top Spec 3]`.
- **Enriched WooCommerce Tags (`woocommerce_csv.Tags`)**: Provide **10 to 14** deduplicated comma-separated tags covering Brand, Model, Series, Category/OS, Network, Display, Camera/Capacity, Battery/Energy, Chipset/Motor, Key Feature, plus optional City and Store Name.

### Persona 3 — V4 Structural Integrator
- Place `full_specs` (or `full_specs_table` for appliances) **inside `long_description`**, strictly **before `cta`**.
- Include exactly **4 items** in `long_description.experience_box.items` (`feature` + `benefice`/`benefit`) and **3–4 items** in `short_description.features`.
- Populate `long_description.full_specs.footer.disclaimer` with the standard informational specifications disclaimer and 3 neutral source links.
- **CTA buttons are OFF by default** in compiled HTML. Only pass `--with-cta` (or set `generation_metadata.include_cta: true` + `long_description.cta`) when the user explicitly requests bottom CTA buttons.
- Follow the official WooCommerce attribute order in `woocommerce_csv`:
  1. `Attribute 1 name`: `Color` (or `Couleur`)
  2. `Attribute 2 name`: `Storage` (or `Stockage`) *(optional for audio/wearable/appliance)*
  3. `Attribute 3 name`: `RAM` *(optional for audio/wearable/appliance)*
  4. `Attribute 4 name`: `Weight` (`X.XXX kg`) or `Processor` *(for PCs)*
  5. `Attribute 5 name`: `Network` *(e.g., `5G`, `4G`, `Wi-Fi 7`)*
- Synchronize `Attribute 1/2/3 value(s)` with the exact values present in root `paired_variants[]`.

---

## Step 3 — Blocking Parent-First QA Gate

Run **all four** validation scripts on the Parent JSON before any HTML or CSV compilation. Every command MUST return **exit code 0**:

```bash
# 1. Structural JSON V4 & paired_variants audit
python <SKILL_DIR>/scripts/audit_json_structure.py --files "<path/to/parent.json>"

# 2. Factual specifications, weight bounds & anti-hallucination source validation
python <SKILL_DIR>/scripts/validate_product_data.py --input "<path/to/parent.json>"

# 3. AIOSEO readability (0% > 20 words, 31-49% transitions, 0 hyperboles, H1 Standard B)
python <SKILL_DIR>/scripts/audit_aioseo_sentences.py "<path/to/parent.json>" --lang auto --max-long-pct 0
# (For a full folder batch: python <SKILL_DIR>/scripts/audit_batch_aioseo.py --dir "<product-data-dir>")

# 4. Standalone hyperbole scan across all editorial fields
python <SKILL_DIR>/scripts/copywriting_remediation.py detect --products-dir "<path/to/parent.json>" --fail-on-detect
```

If **any** check fails:
- Fix the flagged field directly in the Parent Product JSON (you may optionally run `copywriting_remediation.py rewrite --products-dir "<dir>"` for quick hyperbole cleanup, then refine manually for fluency).
- Re-run the failed gate(s) until **all 4 pass with exit code 0**.

---

## Step 4 — HTML Compilation (LONG + SHORT) & HTML QA

Compile `short-<slug>.html` and `long-<slug>.html` (with the responsive technical specifications table embedded inside `long-<slug>.html`):

```bash
python <SKILL_DIR>/scripts/build_product_pack.py \
  --data "<path/to/parent.json>" \
  --outdir "<output-dir>/<slug>" \
  --modele "<slug>" \
  --store-name "<Store Name>"
# Automatically uses saved default theme, accent color, and CTA setting from reference/theme_config.json.
# Optional per-run overrides: --theme editorial-slate|nordic-emerald|obsidian-amber|classic-orange --accent-color "#6D28D9" --with-cta --store-url "<https://example.com/store>" --cta-label "<Visit Official Store>"

python <SKILL_DIR>/scripts/validate_html_template.py \
  --product-path "<output-dir>/<slug>" \
  --data "<path/to/parent.json>"
# Optional: append --with-cta if CTA buttons were enabled
```

Passing `--data "<path/to/parent.json>"` automatically inherits the exact `editorial_formula` word count and H2 section bounds declared in the Parent JSON (you can also pass `--preset compact|standard|longform` or explicit `--min-words`/`--max-words`). Verify that `validate_html_template.py` prints `[PASS]` (exit code 0) and that **only** `short-<slug>.html` and `long-<slug>.html` exist (never `specs-<slug>.html`).

---

## Step 5 — WooCommerce Parent-Child CSV Export & Taxonomy Verification

Compile one JSON or an entire catalog folder into HTML packs + a consolidated WooCommerce CSV (`Type=variable` Parent row + `N` `Type=variation` Child rows derived strictly from `paired_variants[]`, with 100% unique SKUs and weights normalized to `kg`):

```bash
python <SKILL_DIR>/scripts/compile_woocommerce_csv.py \
  --input "<product-data-dir-or-file>" \
  --outdir "<output-dir>" \
  --output-csv "<output-dir>/woocommerce-import.csv" \
  --store-name "<Store Name>" \
  --store-url "<https://example.com/store>" \
  --cta-label "<Visit Official Store>"
```

- If the user provides an existing store taxonomy file (`Categories.csv`), pass `--taxonomy-csv "<path/to/categories.csv>"` to verify every category hierarchy (`Parent > Child`) matches existing WooCommerce categories and prevent duplicate category creation.

---

## Step 6 — Existing Store ID Reconciliation (Optional Post-Build)

When updating an **existing** WooCommerce catalog, link existing product/variation IDs before importing (with WooCommerce's *"Update existing products"* option enabled) so existing SKUs are overwritten cleanly and truly new items retain an empty `ID`:

```bash
python <SKILL_DIR>/scripts/link_store_ids.py \
  --store-export "<path/to/wc-store-export.csv>" \
  --master-csv "<output-dir>/woocommerce-import.csv" \
  --output "<output-dir>/woocommerce-import-linked.csv"
```

Verify that output reports `[PASS] 100% UNIQUE (0 duplicates)` (exit code 0).

---

## Bundled Files Reference

- `scripts/theme_registry.py` — 4 built-in themes, `#RRGGBB` custom brand color + WCAG contrast helper, and persistent `reference/theme_config.json` CLI.
- `scripts/audit_json_structure.py` — V4 JSON structural & `paired_variants` gate.
- `scripts/validate_product_data.py` — Category required specs, weight bounds, and source URL validator.
- `scripts/audit_aioseo_sentences.py` — Unitary EN/FR AIOSEO readability, transition rate, word count, hyperbole & H1 auditor.
- `scripts/audit_batch_aioseo.py` — Directory batch runner for `audit_aioseo_sentences.py`.
- `scripts/copywriting_remediation.py` — EN/FR hyperbole detector & neutral rewriter.
- `scripts/build_product_pack.py` — Compiles validated Parent JSON into themed `short-*.html` + `long-*.html` (embedded specs, opt-in CTA).
- `scripts/validate_html_template.py` — Theme-agnostic strict validator for compiled LONG + SHORT HTML.
- `scripts/compile_woocommerce_csv.py` — End-to-end themed HTML + Parent-Child WooCommerce CSV compiler + taxonomy verifier.
- `scripts/link_store_ids.py` — 4-level deterministic Store ID matcher (EN `SKU`/`Name` & FR `UGS`/`Nom` exports).
- `reference/theme_config.json` — Persistent default theme, brand accent hex color, and CTA opt-in state.
- `reference/schemas/` — 9 neutral V4 product pack JSON templates (with `editorial_formula`) + `category_specs_map.json`.
- `reference/html/` — Offline interactive `theme-preview.html`, neutral HTML templates (`TEMPLATE_LONG.html`, `TEMPLATE_SHORT.html`, `TEMPLATE_APPLIANCE_LONG.html`, `TEMPLATE_APPLIANCE_SHORT.html`), and `Template-woocommerce-import.csv`.

---

## Completion Checklist

A run is complete only when **all** items below succeed with exit code `0`:
- [ ] Parent Product JSON saved with verified specs, `paired_variants`, `generation_metadata.editorial_formula`, and 3 neutral sources.
- [ ] `audit_json_structure.py` → `[PASS]`
- [ ] `validate_product_data.py` → `[PASS]`
- [ ] `audit_aioseo_sentences.py` → `VERDICT: PASS` (0% > 20 words, 31–49% transitions, editorial words inside declared formula bounds, 0 hyperboles, valid H1).
- [ ] `copywriting_remediation.py detect --fail-on-detect` → `0 flagged`.
- [ ] `build_product_pack.py` + `validate_html_template.py --data <parent.json>` → `[PASS]` (`long-*.html` + `short-*.html` only, exact editorial word match).
- [ ] `compile_woocommerce_csv.py` → `[PASS]` (Parent-Child rows, 0 duplicate SKUs).
- [ ] *(If updating an existing store)* `link_store_ids.py` → `[PASS] 100% UNIQUE (0 duplicates)`.
- [ ] Final delivery summary explicitly states the applied editorial formula (`preset`, target word range, H2 layout, and measured `T/N` ratio).
