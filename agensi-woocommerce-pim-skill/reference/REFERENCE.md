# Technical Reference Manual — `AI Content Management and PIM Skill` (V4.4)

> **Workflow entry point**: [SKILL.md](../SKILL.md)  
> **Ready-to-use prompt library**: [PROMPT_LIBRARY.md](./PROMPT_LIBRARY.md)  
> **100% QA-passing reference example**: [example-product.json](./example-product.json)  
> **Offline visual theme studio**: [theme-preview.html](./html/theme-preview.html)  
> **Active persistent configuration**: [theme_config.json](./theme_config.json)

This reference manual documents the full capabilities, business rules, JSON schemas, CLI options, and quality guarantees of the **`AI Content Management and PIM Skill`** (`ai-content-management-and-pim-skill`). It is structured with **explicit anchors** and **direct relative links** so autonomous agents and operators can jump straight to any specification.

---

## Table of Contents & Quick Navigation

1. [Overview & Concrete Deliverables](#overview)
2. [Quick Agent Index (File Map)](#quick-index)
3. [Step 0 — Onboarding, Configuration & Key Priority Order](#onboarding-configuration)
4. [Attached Catalog / Inventory Files](#catalog-files)
5. [JSON Schemas, Categories & Weight / Source Policy](#schemas-categories)
6. [3-Persona Copywriting & Adaptive AIOSEO Formulas](#copywriting-aioseo)
7. [WooCommerce Attributes, Default Stock & SKU Nomenclature](#attributes-stock-nomenclature)
8. [Visual Theme Studio, `#RRGGBB` Brand Color & CTA](#visual-themes)
9. [6-Gate Pipeline & CLI Reference for All 10 Scripts](#pipeline-cli)
10. [Built-in Security & Quick Troubleshooting](#security-troubleshooting)

---

<a id="overview"></a>
## 1. Overview & Concrete Deliverables

`AI Content Management and PIM Skill` is an autonomous **PIM → WooCommerce** catalog production engine built around the **Parent-First Audit Gate** principle: every Parent Product JSON must pass **100% of structural, factual, AIOSEO, and anti-hyperbole gates** before any HTML compilation or variant expansion into the final CSV.

```text
Product Request / Catalog File (CSV, XLSX, JSON)
        │
        ▼
[Step 0] Language Detection (EN/FR) + Onboarding (Theme, Color, Stock, Nomenclature, Attributes)
        │
        ▼
[Step 1] Verified Specs Extraction + Schema Selection (reference/schemas/) + paired_variants[]
        │
        ▼
[Step 2] Unit-by-Unit 3-Persona Copywriting (Factual → Adaptive AIOSEO → V4 Integrator)
        │
        ▼
[Step 3] run_pipeline.py (6 Blocking Gates, Python 3.9+ stdlib only)
   ├─ Gate 1 : audit_json_structure.py     (V4 structure, paired_variants, metadata keys)
   ├─ Gate 2 : validate_product_data.py    (Required specs, optional weight, safe URLs)
   ├─ Gate 3 : audit_batch_aioseo.py       (0% > 20 words, 31–49% transitions, word count, H1)
   ├─ Gate 4 : copywriting_remediation.py  (0 hyperboles EN/FR)
   ├─ Step 5 : compile_woocommerce_csv.py  (LONG + SHORT HTML + Parent-Child WooCommerce CSV)
   └─ Gate 6 : validate_html_template.py   (HTML structure, exact editorial word count, XSS safety)
```

### What the Skill Produces
- **Certified Parent JSONs** (`<WORKSPACE_DIR>/product-data/<brand>/<slug>.json`): structured single source of truth.
- **Responsive HTML Descriptions** (`<WORKSPACE_DIR>/output/<batch>/compiled/<slug>/long-<slug>.html` + `short-<slug>.html`): WooCommerce-ready inline CSS with the full `full_specs` table embedded inside the LONG HTML (no standalone `specs-*.html` file).
- **Parent-Child WooCommerce Import CSV** (`<WORKSPACE_DIR>/output/<batch>/woocommerce-import.csv`): 1 `variable` row (parent) + N `variation` rows (children strictly derived from `paired_variants`), or `simple`, with **0 duplicate SKUs**.

> **Strict `<SKILL_DIR>` vs. `<WORKSPACE_DIR>` Isolation**: Never write `product-data/` or `output/` inside the skill installation folder (`<SKILL_DIR>`). Also keep the skill directory name in space-free kebab-case (e.g., `ai-content-management-and-pim-skill`) to avoid CLI quoting issues.

---

<a id="quick-index"></a>
## 2. Quick Agent Index (File Map)

| Need / Question | Section | Direct Reference File |
| :--- | :--- | :--- |
| Follow the step-by-step operational workflow | — | [SKILL.md](../SKILL.md) |
| Run Step 0 onboarding, store parameters & studio defaults | [§ 3](#onboarding-configuration) | [onboarding-and-config.md](./onboarding-and-config.md) |
| Apply Step 2 3-persona copywriting, AIOSEO formulas & attributes | [§ 6](#copywriting-aioseo) | [copywriting-guide.md](./copywriting-guide.md) |
| Copy a ready-to-use prompt (single, batch, appliance, QA, bilingual) | — | [PROMPT_LIBRARY.md](./PROMPT_LIBRARY.md) |
| Inspect a complete Parent JSON that passes all 6 gates | [§ 5](#schemas-categories) | [example-product.json](./example-product.json) |
| Read or update saved defaults (theme, stock, nomenclature) | [§ 3](#onboarding-configuration) | [theme_config.json](./theme_config.json) / [theme_registry.py](../scripts/theme_registry.py) |
| Preview all 4 themes and test a custom `#RRGGBB` accent color | [§ 8](#visual-themes) | [theme-preview.html](./html/theme-preview.html) |
| Check required fields for a product category | [§ 5](#schemas-categories) | [category_specs_map.json](./schemas/category_specs_map.json) |
| Clone the right JSON skeleton for a product category | [§ 5](#schemas-categories) | `reference/schemas/Template_Pack_*.json` ([see table](#schema-table)) |
| Check expected WooCommerce CSV columns | [§ 7](#attributes-stock-nomenclature) | [Template-woocommerce-import.csv](./html/Template-woocommerce-import.csv) |
| Run the entire QA + HTML + CSV pipeline in 1 command | [§ 9](#pipeline-cli) | [run_pipeline.py](../scripts/run_pipeline.py) |
| Debug a specific QA error | [§ 10](#security-troubleshooting) | [Quick Troubleshooting Table](#quick-troubleshooting) |

---

<a id="onboarding-configuration"></a>
## 3. Step 0 — Onboarding, Configuration & Key Priority Order

### 4-Priority Non-Blocking Policy
1. **Priority 1 — Explicit Request**: immediately apply parameters provided in the user prompt or attached file.
2. **Priority 2 — Confirmed Persistent Default**: inspect [theme_config.json](./theme_config.json) (or run `python scripts/theme_registry.py --show`). If `"confirmed_by_user": true`, apply silently without asking again.
3. **Priority 3 — First-Time Interactive Onboarding**: if `"confirmed_by_user": false` and the session is interactive, share [theme-preview.html](./html/theme-preview.html) and send **one concise onboarding message** covering:
   - Theme (`editorial-slate`, `nordic-emerald`, `obsidian-amber`, `classic-orange`), optional `#RRGGBB` accent color, CTA `OFF`/`ON`.
   - Default stock quantity for initial production (**`10`** if unspecified).
   - SKU and naming convention (`sku_nomenclature`).
   - Optional attached catalog / inventory file (CSV, XLSX, JSON…).
   - Whether any extra WooCommerce attributes beyond Attributes 1–3 are needed.
4. **Priority 4 — Autonomous Fallback**: if the user requests an immediate batch/default run without questions, proceed directly with [theme_config.json](./theme_config.json).

### Persistent Keys & Resolution Hierarchy

| Key | Neutral Default | Effective Resolution Hierarchy | Consumer Scripts |
| :--- | :--- | :--- | :--- |
| `language` | Auto-detected (`en` fallback) | `CLI --lang` > `generation_metadata.language` > auto | [audit_aioseo_sentences.py](../scripts/audit_aioseo_sentences.py), [build_product_pack.py](../scripts/build_product_pack.py) |
| `default_theme` | `editorial-slate` | `CLI --theme` > `generation_metadata.theme` > `theme_config.json` | [theme_registry.py](../scripts/theme_registry.py), [build_product_pack.py](../scripts/build_product_pack.py) |
| `default_accent_color` | `""` *(theme default)* | `CLI --accent-color` > `generation_metadata.accent_color` > `theme_config.json` | [theme_registry.py](../scripts/theme_registry.py) |
| `default_with_cta` | `false` (`OFF`) | `CLI --with-cta/--no-cta` > `generation_metadata.include_cta` > `theme_config.json` | [build_product_pack.py](../scripts/build_product_pack.py), [validate_html_template.py](../scripts/validate_html_template.py) |
| `default_stock` | `"10"` | `pv.stock` *(if explicitly set, including `0`)* > `CLI --default-stock` > `woo.Stock` > `generation_metadata.default_stock` > `theme_config.json` > `"10"` | [compile_woocommerce_csv.py](../scripts/compile_woocommerce_csv.py), [audit_json_structure.py](../scripts/audit_json_structure.py) |
| `sku_nomenclature` | `[BRAND]-[MODEL]-[SKU] / [PARENT]-[STORAGE]-[RAM]-[COLOR]` | User prompt > `generation_metadata.sku_nomenclature` > `theme_config.json` | [audit_json_structure.py](../scripts/audit_json_structure.py), [theme_registry.py](../scripts/theme_registry.py) |
| `enable_extra_attributes` | `false` (`OFF`) | `CLI --enable-extra-attributes` > `generation_metadata.enable_extra_attributes` > `theme_config.json` > `false` | [compile_woocommerce_csv.py](../scripts/compile_woocommerce_csv.py), [run_pipeline.py](../scripts/run_pipeline.py) |

> **Before distributing the skill**: run `python scripts/theme_registry.py --reset` to reset `confirmed_by_user` to `false` and restore neutral defaults in [theme_config.json](./theme_config.json).

---

<a id="catalog-files"></a>
## 4. Attached Catalog / Inventory Files

During single or batch production, the user may provide a **CSV, XLSX, or JSON file** listing:
- Models actually available in inventory;
- Exact sellable variants (colors, storage, RAM);
- Real per-variant stock quantities, unit prices, internal SKUs, or storefront categories.

**Agent Best Practices:**
1. **A cleaned input file accelerates processing**: use its columns directly as the source of truth for `paired_variants[]`, `Stock`, `Regular price`, `SKU`, and `Categories`, while still running Steps 1–3 in full (live technical verification, unit-by-unit 3-persona copywriting, and all 6 mandatory QA gates).
2. If a variant row leaves stock blank, automatically fall back to `default_stock` (`"10"` by default).
3. If the user also provides an export of existing WooCommerce categories, pass it via `--taxonomy-csv` in [run_pipeline.py](../scripts/run_pipeline.py) to catch nonexistent category paths before import.

---

<a id="schemas-categories"></a>
## 5. JSON Schemas, Categories & Weight / Source Policy

<a id="schema-table"></a>
### The 9 Category JSON Schemas (`reference/schemas/`)

| Product Category | JSON Schema | `template_group` | Required `key_specifications` Fields ([category_specs_map.json](./schemas/category_specs_map.json)) |
| :--- | :--- | :---: | :--- |
| Smartphone / Tablet | [Template_Pack_smartphone.json](./schemas/Template_Pack_smartphone.json) | `TECH` | `processor`, `ram_options`, `storage_options`, `screen_size`, `screen_technology`, `battery_capacity`, `os` *(+ `camera_main` for smartphones)* |
| Laptop | [Template_Pack_pc_portable.json](./schemas/Template_Pack_pc_portable.json) | `TECH` | `processor`, `ram_options`, `storage_options`, `screen_size`, `screen_technology`, `screen_resolution`, `os`, `battery_capacity` |
| Desktop / Mini PC / AIO | [Template_Pack_pc_bureau.json](./schemas/Template_Pack_pc_bureau.json) | `TECH` | `processor`, `ram_options`, `storage_options`, `os` |
| Peripheral / Accessory | [Template_Pack_peripherique.json](./schemas/Template_Pack_peripherique.json) | `TECH` | *(no rigid required fields — flexible profiles)* |
| Storage (SSD / Drive) | [Template_Pack_stockage.json](./schemas/Template_Pack_stockage.json) | `TECH` | `storage_options` |
| Printer / Scanner | [Template_Pack_imprimante.json](./schemas/Template_Pack_imprimante.json) | `TECH` | `print_technology`, `print_speed`, `print_resolution` |
| Audio (Earbuds, Headphones, Speakers) | [Template_Pack_audio.json](./schemas/Template_Pack_audio.json) | `TECH` | `battery_capacity`, `connectivity_bluetooth` |
| Wearable (Smartwatch / Band) | [Template_Pack_wearable.json](./schemas/Template_Pack_wearable.json) | `TECH` | `screen_size`, `battery_capacity`, `os`, `connectivity_bluetooth` |
| Home Appliance / Cooling / HVAC | [Template_Pack_appliance.json](./schemas/Template_Pack_appliance.json) | `APPLIANCE` | `appliance_type`, `capacity`, `dimensions_hxwxd` *(+ `energy_class`, `cooling_system` / `programs_count` / `power_watts` by subtype)* |

### Optional Weight Policy
- **No arbitrary min/max weight bounds per category** are enforced.
- **Never estimate or fabricate** a weight. If the manufacturer does not publish a verified weight, omit `key_specifications.weight` / `weight_kg` (0 errors, 0 warnings).
- When a verified **net weight** is available, display it for customer reference inside `full_specs` (including multi-unit notation such as `"11 kg (indoor) / 28 kg (outdoor)"`), without confusing it with WooCommerce's packaged gross shipping weight.

### Strict 3 Neutral Source Links Rule
Zero outbound links to third-party review or comparison sites (`gsmarena.com`, `kimovil.com`, `versus.com`, `frandroid.com`, `lesnumeriques.com`, `nanoreview.net`). Always provide exactly 3 safe `http(s)` URLs:
1. **`[Brand] Official Store`** → official manufacturer product page.
2. **`Generic Web Search`** *(FR: `Recherche Générique`)* → `https://www.google.com/search?q=[Brand]+[Model]`.
3. **`Technical Specifications Search`** *(FR: `Recherche Spécialisée IA`)* → `https://www.google.com/search?q=[Brand]+[Model]+specifications`.

### Mandatory Specifications Disclaimer (`full_specs.footer.disclaimer`)
`long_description.full_specs.footer.disclaimer` must contain a standard informational notice (English: *"Specifications Disclaimer: ..."*, or French: *"Avis de non-responsabilité (Spécifications) : ..."*). The `--fix-disclaimer` flag in [audit_json_structure.py](../scripts/audit_json_structure.py) can auto-insert it if missing.

---

<a id="copywriting-aioseo"></a>
## 6. 3-Persona Copywriting & Adaptive AIOSEO Formulas

1. **Persona 1 — Factual Dynamic Copywriter**:
   - **0 hyperboles** (`revolutionary`, `unmatched`, `breathtaking`, `ultimate`, `flawless`, `incredible`, `game-changer`, `spectacular`, `extraordinary`, `magical`, `stunning`, and French equivalents).
   - Tier-calibrated tone (*Entry-level*, *Mid-range*, *Flagship / Premium*).
   - `intro_paragraph` 100% focused on real product capabilities and daily benefits (no store shipping/guarantee sales pitches).
2. **Persona 2 — AIOSEO TruSEO Expert**:
   - **0% of sentences over 20 words** (ideal target: 12 to 18 words per sentence).
   - **Transition word rate** strictly between **31% and 49%** (sweet spot: ~36.5% to 40%).
   - **0 sequences of 3 consecutive sentences** starting with the same word.
   - **Standard B titles** (no generic *"Technical Sheet / Full Specifications"* titles).
   - **10 to 14 enriched, deduplicated WooCommerce tags**.
3. **Persona 3 — V4 Structural Integrator**:
   - `full_specs` (or `full_specs_table`) always placed **inside `long_description`**, strictly before any optional `cta`.
   - Exactly **4 items** in `long_description.experience_box.items` and **3–4 items** in `short_description.features`.

### Editorial Formula Presets (`generation_metadata.editorial_formula`)

| Preset | Editorial Word Count *(excl. specs table)* | H2 Layout | Indicative Formula (`T/N`) | Recommended Use |
| :--- | :---: | :---: | :---: | :--- |
| **`compact`** | `300 – 450` words | `2 H2 × 2 §` *(or `3 H2 × 1 §`)* | ~`10/27` (`37.0%`) | Accessories, entry-level items, concise listings |
| **`standard`** *(default)* | `450 – 650` words | `3 H2 × 2 §` | `15/41` (`36.6%`) | Smartphones, tablets, home appliances |
| **`longform`** | `700 – 1000` words | `4–5 H2 × 2 §` | ~`22/60` (`36.7%`) | Flagships, laptops, high-ticket / deep SEO pages |
| **`custom`** | User-defined `[min..max]` | `2–6 H2 × 1–3 §` | `N = round(W_mid / 14)`, `T = round(0.365 * N)` | Any explicit merchant editorial brief |

> [audit_json_structure.py](../scripts/audit_json_structure.py), [audit_aioseo_sentences.py](../scripts/audit_aioseo_sentences.py), and [validate_html_template.py](../scripts/validate_html_template.py) automatically inherit the bounds declared in `generation_metadata.editorial_formula`.

---

<a id="attributes-stock-nomenclature"></a>
## 7. WooCommerce Attributes, Default Stock & SKU Nomenclature

### Strict WooCommerce Attribute Policy
- **Active Default Attributes (1 to 3 only)**:
  1. `Attribute 1 name`: `Color` *(FR: `Couleur`)* — required.
  2. `Attribute 2 name`: `Storage` *(FR: `Stockage`)* — optional for audio, wearables, accessories, appliances.
  3. `Attribute 3 name`: `RAM` — optional for audio, wearables, accessories, appliances.
- **Attribute 4 disabled by default**: left empty (`visible: "0"`, `global: "0"`) and omitted from default CSV exports.
- **Attribute 5 removed from defaults**: no longer auto-generated.
- **Opt-In Extra Attributes (`Attribute 4+`)**: when explicitly requested by the user (e.g., `Processor`, `Weight`, `Energy Class`, `Warranty`, `Connectivity`), populate `Attribute 4 name/value(s)` (and subsequent columns) in `woocommerce_csv` and pass `--enable-extra-attributes` (or set `generation_metadata.enable_extra_attributes: true`). [compile_woocommerce_csv.py](../scripts/compile_woocommerce_csv.py) dynamically appends the corresponding `Attribute N ...` columns to the CSV.

### Exact Manufacturer Variants (`paired_variants[]`)
- Blind Cartesian cross-products (`Colors × Storage × RAM`) are strictly forbidden.
- Each entry in `paired_variants[]` generates exactly 1 `Type=variation` row linked to the parent `SKU` via the `Parent` column.
- `Attribute 1/2/3 value(s)` in `woocommerce_csv` and `ram_options`/`storage_options` in `key_specifications` must stay strictly synchronized with `paired_variants[]`.

### Default Stock & SKU Nomenclature
- **Default Stock**: **`10`** whenever unspecified by the user or an attached inventory file.
- **Default Nomenclature**:
  - Parent SKU: `[BRAND]-[MODEL]-[SKU]` (e.g., `APL-IP17-A3520`)
  - Variation SKU: `[PARENT_SKU]-[STORAGE]-[RAM]-[COLOR]` (e.g., `APL-IP17-A3520-256GB-8GB-BLK`)
  - Fully customizable at Step 0 via `sku_nomenclature`.
- **Guaranteed Uniqueness**: [compile_woocommerce_csv.py](../scripts/compile_woocommerce_csv.py) blocks export (`exit 1`) if even a single duplicate SKU is detected across the catalog.

---

<a id="visual-themes"></a>
## 8. Visual Theme Studio, `#RRGGBB` Brand Color & CTA

Centrally defined in [theme_registry.py](../scripts/theme_registry.py) and previewable 100% offline via [theme-preview.html](./html/theme-preview.html):

| Theme | Default Accent | Visual Style |
| :--- | :---: | :--- |
| **`editorial-slate`** *(default)* | `#2563eb` | Minimalist slate, clean 2-column grid, crisp thin H2 accent border |
| **`nordic-emerald`** | `#059669` | Pastel-tinted hero card derived from accent color, underlined H2s, pill buttons |
| **`obsidian-amber`** | `#d97706` | Dark charcoal hero card, numbered H2s `01`/`02`/`03`, high-contrast specs table |
| **`classic-orange`** | `#ff4800` | Bold accent header, dark highlights block in list layout |

- **Custom Brand Accent Color (`--accent-color "#RRGGBB"`)**: strict 6-character hex validation + automatic W3C WCAG 2.1 relative luminance calculation (automatically selects `#111827` or `#ffffff` text for legibility and darkens overly bright accents on light backgrounds).
- **CTA Buttons**: disabled by default (`OFF`). Opt-in per run (`--with-cta --store-url "..." --cta-label "..."`) or persistently via `theme_registry.py --set-default ... --with-cta`.
- **Source HTML Templates**: [TEMPLATE_LONG.html](./html/TEMPLATE_LONG.html), [TEMPLATE_SHORT.html](./html/TEMPLATE_SHORT.html), [TEMPLATE_APPLIANCE_LONG.html](./html/TEMPLATE_APPLIANCE_LONG.html), [TEMPLATE_APPLIANCE_SHORT.html](./html/TEMPLATE_APPLIANCE_SHORT.html).

---

<a id="pipeline-cli"></a>
## 9. 6-Gate Pipeline & CLI Reference for All 10 Scripts

All scripts run on **Python 3.9+ standard library only** (see [requirements.txt](../scripts/requirements.txt): zero third-party `pip` dependencies).

### Recommended Unified Command ([run_pipeline.py](../scripts/run_pipeline.py))
```bash
python scripts/run_pipeline.py \
  --input "product-data/<brand>" \
  --outdir "output/<brand>/compiled" \
  --output-csv "output/<brand>/woocommerce-import.csv" \
  --lang auto \
  --store-name "<Store Name>" \
  --theme editorial-slate \
  --accent-color "#C41E3A" \
  --default-stock "10"
```
Key optional flags: `--with-cta`, `--no-cta`, `--store-url`, `--cta-label`, `--enable-extra-attributes`, `--taxonomy-csv`, `--required-tags`, `--strict-data`, `--max-long-pct`.

### Full Catalog of All 10 Scripts (`scripts/`)

| Script | Role in Pipeline | Key CLI Options |
| :--- | :--- | :--- |
| [run_pipeline.py](../scripts/run_pipeline.py) | Unified 6-Gate orchestrator (stops on first failure) | `--input`, `--outdir`, `--output-csv`, `--lang`, `--theme`, `--accent-color`, `--default-stock`, `--enable-extra-attributes`, `--with-cta`/`--no-cta`, `--taxonomy-csv`, `--strict-data` |
| [theme_registry.py](../scripts/theme_registry.py) | Theme registry, WCAG contrast helper & atomic [theme_config.json](./theme_config.json) CLI | `--show`, `--set-default`, `--accent-color`, `--with-cta`/`--no-cta`, `--default-stock`, `--nomenclature`, `--enable-extra-attributes`/`--disable-extra-attributes`, `--reset` |
| [audit_json_structure.py](../scripts/audit_json_structure.py) | **Gate 1/6** — V4 schema, `editorial_formula`, `paired_variants`, disclaimer, metadata keys | `--dir` / `--files`, `--required-tags`, `--min-sections`, `--max-sections`, `--min-paras`, `--max-paras`, `--require-cta`, `--fix-disclaimer` |
| [validate_product_data.py](../scripts/validate_product_data.py) | **Gate 2/6** — Required specs by category, Attribute 1–3 sync, strict `http(s)` URLs | `--input`, `--batch`, `--category`, `--strict`, `--json-report` |
| [audit_aioseo_sentences.py](../scripts/audit_aioseo_sentences.py) | **Gate 3/6 (unit)** — Sentences ≤ 20 words, 31–49% transitions, word count, hyperboles, H1 | `<target>`, `--lang auto\|en\|fr`, `--max-long-pct`, `--min-words`, `--max-words` |
| [audit_batch_aioseo.py](../scripts/audit_batch_aioseo.py) | **Gate 3/6 (batch)** — Runs `audit_aioseo_sentences.py` across a directory | `--dir` / `--files`, `--lang`, `--max-long-pct`, `--min-words`, `--max-words` |
| [copywriting_remediation.py](../scripts/copywriting_remediation.py) | **Gate 4/6** — EN/FR hyperbole detector & atomic neutral rewriter | `detect --products-dir ... [--output ...] [--fail-on-detect]` / `rewrite --products-dir ...` |
| [build_product_pack.py](../scripts/build_product_pack.py) | Unit HTML compiler (`short-*.html` + `long-*.html` only) | `--data`, `--outdir`, `--modele`, `--store-name`, `--store-url`, `--cta-label`, `--theme`, `--accent-color`, `--with-cta`/`--no-cta` |
| [compile_woocommerce_csv.py](../scripts/compile_woocommerce_csv.py) | **Step 5/6** — Themed HTML + Parent-Child WooCommerce CSV compiler + taxonomy check | `--input`, `--outdir`, `--output-csv`, `--store-name`, `--theme`, `--accent-color`, `--default-stock`, `--enable-extra-attributes`, `--with-cta`/`--no-cta`, `--taxonomy-csv` |
| [validate_html_template.py](../scripts/validate_html_template.py) | **Gate 6/6** — HTML structural check, exact editorial word count & XSS safety check | `--product-path`, `--data`, `--preset compact\|standard\|longform`, `--min-words`, `--max-words`, `--min-sections`, `--with-cta` |

---

<a id="security-troubleshooting"></a>
## 10. Built-in Security & Quick Troubleshooting

### Defense-in-Depth Protections (Active by Default)
- **HTML Anti-XSS**: automatic escaping of all injected fields + rejection of dangerous tags/vectors (`<script>`, `<iframe>`, `<object>`, `<embed>`, `<applet>`, `<svg>`, `<form>`, `<meta>`, `<link>`, `<base>`, `<style>`, `javascript:`, `vbscript:`, `data:text/html`, `url(javascript:...)`, `expression(...)`, `on*=` event handlers, HTML5 comment closing `--!>`) in [build_product_pack.py](../scripts/build_product_pack.py) and [validate_html_template.py](../scripts/validate_html_template.py).
- **CSV Formula Injection Neutralization (CWE-1236)**: neutralizes non-HTML cells starting with `=`, `+`, `-`, `@`, `\t`, or `\r` in [compile_woocommerce_csv.py](../scripts/compile_woocommerce_csv.py).
- **Strict URL Validation & Anti-Competitor Filter**: requires `http://` or `https://` with a valid host, rejects control characters, quotes, backslashes (`\`), and embedded credentials (`user:pass@`), and blocks third-party review/competitor domains across Gates 1, 2, 5, and 6.
- **Anti-Path Traversal & Collision Guard**: strict output slug sanitization, `--outdir` confinement check, automatic disambiguation for identical filenames in different folders, and case-insensitive `sku_suffix` duplicate detection.
- **DoS Protection, Fail-Closed & Atomic Writes**: **10 MB** read cap on JSON, HTML, `--data`, and `--taxonomy-csv` (**1 MB** on `theme_config.json`), *fail-closed* behavior in Gate 4 on unreadable files, and atomic writes (`tempfile` + `os.replace`) for all generated outputs (HTML, CSV, reports, and configs).

<a id="quick-troubleshooting"></a>
### Quick Troubleshooting Table (Common Errors → Action)

| Symptom / Error Message | Gate | Cause & Immediate Fix |
| :--- | :---: | :--- |
| `Disclaimer text in 'full_specs.footer' does not include a standard specification notice` | Gate 1 | Start the disclaimer with `Specifications Disclaimer:` (EN) or `Avis de non-responsabilité (Spécifications) :` (FR), or run `audit_json_structure.py --fix-disclaimer`. |
| `Sentence length: N sentence(s) > 20 words` | Gate 3 | Split the reported sentences in `intro_paragraph` or `sections[].paragraphs` so every sentence stays ≤ 20 words. |
| `Transitions below 31%` or `above 49%` | Gate 3 | Adjust natural transition words (`however`, `moreover`, `therefore`, `consequently`, `additionally`, `meanwhile`, `thus`, `finally`…) to target ~36–42%. |
| `Editorial Words out of range` | Gate 3 / 6 | Adjust prose to stay within `[target_words_min..target_words_max]`, or update `generation_metadata.editorial_formula` (`compact` / `standard` / `longform` / `custom`). |
| `Hyperbole detected` | Gate 3 / 4 | Replace subjective adjectives with measurable facts (or run `copywriting_remediation.py rewrite --products-dir "..."` then review manually). |
| `Duplicate SKUs detected in export` | Step 5 | Check `woocommerce_csv.SKU` and `paired_variants[].sku_suffix` so every parent and variation has a globally unique SKU. |
| `Attribute 4` missing from CSV | Step 5 | Expected behavior (`Attribute 4` is disabled by default). Pass `--enable-extra-attributes` (or enable it in `theme_config.json` / `generation_metadata`) when requested. |
