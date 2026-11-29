# Reference Prompt Library — `ai-content-management-and-pim-skill` (V4.4)

> **Workflow entry point**: [SKILL.md](../SKILL.md)  
> **Complete technical reference**: [REFERENCE.md](./REFERENCE.md)  
> **100% QA-passing reference example**: [example-product.json](./example-product.json)  
> **Offline visual theme studio**: [theme-preview.html](./html/theme-preview.html)

This library provides **ready-to-use prompts** tailored to every V4.4 capability of **`ai-content-management-and-pim-skill`**: automatic EN/FR language detection, offline visual theme studio + `#RRGGBB` custom brand accent, optional weight policy, adaptive editorial formulas (`compact`/`standard`/`longform`/`custom`), exact manufacturer `paired_variants`, opt-in extra WooCommerce attributes, store taxonomy verification, and the 6-gate QA + HTML + CSV pipeline.

---

## Table of Contents & Quick Navigation

1. [Quick Selection Matrix](#quick-selection-matrix)
2. [Quick Customization Guide](#quick-customization-guide)
3. [Single-Product Production (High-Tech, Audio, Laptops, Wearables)](#single-product-production)
   - [1. Single "Flagship" Product Sheet (Full Config + Local SEO + CTA)](#prompt-1)
   - [2. Accessory / Audio in `compact` Format with Interactive Theme Studio](#prompt-2)
   - [3. Business Laptop with Extra Attribute (`Processor`) and `longform` Format](#prompt-3)
   - [4. Smartwatch / Wearable (`Color` Attribute Only)](#prompt-4)
4. [Home Appliances, Cooling & HVAC (`APPLIANCE`)](#home-appliances)
   - [5. Home Appliances / Air Conditioner with `extra_attributes` & Multi-Unit Net Weight](#prompt-5)
5. [Batch Production & Inventory Files](#batch-production)
   - [6. Autonomous Batch Production from an Inventory File + Taxonomy Verification](#prompt-6)
   - [7. Multi-Category Catalog Run with Real Stock & Custom SKU Nomenclature](#prompt-7)
6. [Editorial Revision, Strict QA & Bilingual Output (EN / FR)](#editorial-revision-qa)
   - [8. Editorial Revision (`custom`) + Strict Audit (`--strict-data`) + Bilingual Output (EN & FR)](#prompt-8)
   - [9. QA Audit & Anti-Hyperbole Cleanup on an Existing JSON Folder](#prompt-9)
   - [10. Ready-to-Use French Storefront Prompt (Bilingual Capability Showcase)](#prompt-10)
7. [Studio Administration & Fast Rebranding](#studio-rebranding)
   - [11. Save or Reset Persistent Default Studio Settings](#prompt-11)
   - [12. Recompile Existing HTML/CSV with a New Theme or `#HEX` Brand Color](#prompt-12)
8. [Universal Copy-Paste Prompt Template](#universal-template)

---

<a id="quick-selection-matrix"></a>
## 1. Quick Selection Matrix

| Your Goal | Recommended Prompt | Key V4.4 Features Used |
| :--- | :--- | :--- |
| Produce 1 flagship sheet ready to publish in one pass | [Prompt #1](#prompt-1) | `longform`, `obsidian-amber`, `#HEX`, `--with-cta`, local SEO, `paired_variants` |
| Configure your visual studio first, then create a concise listing | [Prompt #2](#prompt-2) | Interactive onboarding (`theme-preview.html`), `compact`, Audio (`Color` only) |
| Produce a laptop with `Processor` exposed as Attribute 4 | [Prompt #3](#prompt-3) | `Template_Pack_pc_portable.json`, `--enable-extra-attributes`, `longform` |
| Produce a smartwatch or fitness tracker | [Prompt #4](#prompt-4) | `Template_Pack_wearable.json`, `standard`, `Color` only |
| Produce an air conditioner, refrigerator, or washing machine | [Prompt #5](#prompt-5) | `APPLIANCE` schema, multi-unit net weight (no invented weight), `extra_attributes` |
| Industrialize a CSV/XLSX inventory with zero onboarding questions | [Prompt #6](#prompt-6) | Autonomous mode (Priority 4), inventory file, `--taxonomy-csv`, consolidated CSV |
| Adjust word count, remove hyperboles, and generate a bilingual edition | [Prompt #8](#prompt-8) | `custom`, `--strict-data`, `copywriting_remediation.py`, EN + FR |
| Produce directly for a French-speaking storefront | [Prompt #10](#prompt-10) | Auto `fr` detection, `EUR`/`XOF`, `editorial-slate`, CTA `OFF` |
| Change theme or brand color across an already-validated catalog | [Prompt #12](#prompt-12) | Fast recompilation without touching editorial prose via `run_pipeline.py` |

---

<a id="quick-customization-guide"></a>
## 2. Quick Customization Guide

Swap the bracketed values or example names in any prompt below:

- **Available Themes**: `editorial-slate` *(default)*, `nordic-emerald`, `obsidian-amber`, `classic-orange`.
- **Brand Accent Color**: 6-character hex code `#RRGGBB` (automatic W3C WCAG 2.1 contrast calculation).
- **Editorial Formulas (`editorial_formula`)**:
  - `compact`: **300–450 words** (`2 H2 × 2 §`) — accessories, audio, entry-level items.
  - `standard` *(default)*: **450–650 words** (`3 H2 × 2 §`) — smartphones, tablets, home appliances.
  - `longform`: **700–1000 words** (`4–5 H2 × 2 §`) — flagships, laptops, deep SEO pages.
  - `custom`: **user-defined `[min..max]`** + custom H2 and paragraph count.
- **CTA Buttons**: disabled by default (`OFF`). Include `--with-cta` (or specify your target URL and button label) to enable them.
- **WooCommerce Attributes**: only Attributes 1–3 (`Color`, `Storage`, `RAM`) are active by default. Pass `--enable-extra-attributes` to enable `Attribute 4+` (e.g., `Processor`, `Energy Class`, `Warranty`).
- **Interactive vs. Autonomous Mode**:
  - Specify all settings upfront (Priority 1) or ask for an *autonomous run with no upfront questions* (Priority 4) for one-shot execution.
  - Ask to open the *theme preview studio* to trigger interactive onboarding (Priority 3).

---

<a id="single-product-production"></a>
## 3. Single-Product Production (High-Tech, Audio, Laptops, Wearables)

<a id="prompt-1"></a>
### 1. Single "Flagship" Product Sheet (Full Config + Local SEO + CTA)
*Ideal for producing a high-end tech product sheet in a single pass with zero onboarding questions.*

> Produce the complete WooCommerce product pack (Parent JSON + LONG/SHORT HTML + Parent-Child CSV) for the **Samsung Galaxy S25 Ultra**.
> - **Store**: TechZone (London) — Currency: `GBP`
> - **Editorial Formula**: `longform` (700 to 1000 editorial words)
> - **Design**: `obsidian-amber` theme, accent color `#D97706`, CTA buttons enabled (`--with-cta`) linking to `https://techzone.example.com/samsung` ("Visit TechZone Store")
> - **Stock & SKU**: default stock set to `15`, SKU nomenclature `[BRAND]-[MODEL]-[STORAGE]-[COLOR]`
> - Include only official standard colors paired with exact manufacturer RAM/Storage configurations in `paired_variants[]`.

---

<a id="prompt-2"></a>
### 2. Accessory / Audio in `compact` Format with Interactive Theme Studio
*Triggers interactive onboarding (`theme-preview.html`) so you can pick your visual identity and save it as your permanent default.*

> I want to configure my production studio first, then create the product sheet for the **Sony WF-1000XM5** wireless earbuds.
> - Before compiling HTML, show me the offline theme preview studio so I can pick my theme, `#HEX` brand color, default stock, and SKU nomenclature (and save them as my permanent defaults).
> - **Editorial Formula**: `compact` (300–450 editorial words)
> - Include only the `Color` attribute (omit `Storage` and `RAM` for audio products).

---

<a id="prompt-3"></a>
### 3. Business Laptop with Extra Attribute (`Processor`) and `longform` Format
*Uses `Template_Pack_pc_portable.json`, opt-in Attribute 4 (`Processor`), and strict manufacturer configuration pairings.*

> Produce the complete product pack for the **Lenovo ThinkPad X1 Carbon Gen 12** for our storefront **ProWork Store** (currency `USD`, global store with no city suffix).
> - **Editorial Formula**: `longform` (700 to 950 words, factual technical tone focused on daily productivity)
> - **Design**: `editorial-slate` theme, brand accent `#1E3A8A`, CTA disabled (`OFF`)
> - **WooCommerce Attributes**: enable `--enable-extra-attributes` to expose `Processor` as Attribute 4 alongside `Color`, `Storage`, and `RAM`
> - **Variants**: list only official commercial RAM / SSD / Processor pairings in `paired_variants[]` (default stock `8`).

---

<a id="prompt-4"></a>
### 4. Smartwatch / Wearable (`Color` Attribute Only)
*Ideal for smartwatches and fitness bands using `Template_Pack_wearable.json`.*

> Create the complete WooCommerce product pack for the **Garmin Fenix 8 AMOLED 47mm**.
> - **Store**: ChronoTech (New York) — Currency: `USD`
> - **Editorial Formula**: `standard` (450 to 650 editorial words)
> - **Design**: `classic-orange` theme, accent color `#EA580C`, CTA disabled (`OFF`)
> - **Attributes**: use only `Color` (omit `Storage` and `RAM`), display the verified net weight strictly inside `full_specs`, and validate through all 6 QA gates.

---

<a id="home-appliances"></a>
## 4. Home Appliances, Cooling & HVAC (`APPLIANCE`)

<a id="prompt-5"></a>
### 5. Home Appliances / Air Conditioner with `extra_attributes` & Multi-Unit Net Weight
*Uses the `APPLIANCE` schema, multi-unit net weight policy (never inventing parcel shipping weight), and opt-in Attributes 4 & 5.*

> Create the product packs for the **LG DualCool 12000 BTU Split Inverter Air Conditioner** and the **Samsung RT38 Twin Cooling Refrigerator** for my store **HomePlus** (currency `EUR`).
> - **Design**: `nordic-emerald` theme, brand color `#0F766E`, CTA disabled (`OFF`)
> - **WooCommerce Attributes**: enable extra attributes (`--enable-extra-attributes`) to add `Energy Class` as Attribute 4 and `Warranty` as Attribute 5
> - **Weight Policy**: never fabricate shipping weight; display only verified net weights (indoor / outdoor unit) inside the technical specifications table.

---

<a id="batch-production"></a>
## 5. Batch Production & Inventory Files

<a id="prompt-6"></a>
### 6. Autonomous Batch Production from an Inventory File + Taxonomy Verification
*Ideal for industrializing multiple SKUs autonomously while validating existing WooCommerce category paths.*

> Run an autonomous batch production (no upfront questions) from `./inventory-smartphones.csv` containing our models, variants, prices, and real stock levels.
> - **Language**: English (`en`)
> - **Editorial Formula**: `standard` (450–650 words)
> - **Design**: use the saved default configuration (CTA disabled)
> - **Taxonomy**: verify every category path (`Parent > Child`) against `./woocommerce-categories-export.csv` to prevent duplicate category creation on import
> - Export a single consolidated Parent-Child WooCommerce CSV (`variable` + `variation`) once all 6 QA gates pass.

---

<a id="prompt-7"></a>
### 7. Multi-Category Catalog Run with Real Stock & Custom SKU Nomenclature
*Useful for processing a mixed shipment (smartphones, audio, accessories, storage) in one consistent batch.*

> Process the catalog file `./catalogs/q4-shipment.xlsx` in batch while authoring each product's copy unit-by-unit (no scripted copy generation).
> - **Store**: ElectroHub — Currency: `USD`
> - **Category-Specific Formulas**: `standard` (450–650 words) for smartphones/tablets and `compact` (300–450 words) for accessories, SSDs, and earbuds
> - **Stock & SKU**: use exact stock quantities from the file (fallback `10` if blank) and enforce the SKU pattern `[BRAND]-[CAT]-[MODEL]-[STORAGE]-[COLOR]`
> - **Outputs**: save all Parent JSONs in `./product-data/q4-shipment/`, compiled HTML in `./output/q4-shipment/compiled/`, and the final CSV in `./output/q4-shipment/woocommerce-import.csv`.

---

<a id="editorial-revision-qa"></a>
## 6. Editorial Revision, Strict QA & Bilingual Output (EN / FR)

<a id="prompt-8"></a>
### 8. Editorial Revision (`custom`) + Strict Audit (`--strict-data`) + Bilingual Output (EN & FR)
*Great for resizing existing product copy, removing promotional hyperbole, and producing a localized second-language edition.*

> Revisit the Parent JSON files in `./product-data/laptops/`:
> 1. Switch their editorial formula to `custom` (**550 to 650 words**, 3 H2 × 2 paragraphs) and eliminate all promotional hyperbole.
> 2. Re-run the full pipeline with `--strict-data` until `ALL 6 GATES PASSED`.
> 3. Also generate the French (`fr`) edition of the **MacBook Air M3 13"** for our European storefront **GlobalTech Europe** (currency `EUR`, `editorial-slate` theme, CTA OFF).

---

<a id="prompt-9"></a>
### 9. QA Audit & Anti-Hyperbole Cleanup on an Existing JSON Folder
*Ideal for auditing pre-written JSONs, splitting sentences > 20 words, balancing AIOSEO transitions, and enforcing the 3 neutral source links.*

> Audit all Parent JSON files in `./product-data/samsung/` using the V4.4 pipeline (`run_pipeline.py --strict-data`):
> - Detect and replace all promotional hyperboles with factual, measurable phrasing.
> - Split any sentence exceeding 20 words and balance transition words between **35% and 40%**.
> - Verify zero outbound links to competitor/review websites and auto-insert the specifications disclaimer if missing.
> - Recompile HTML and the WooCommerce CSV only once every product achieves `ALL 6 GATES PASSED`.

---

<a id="prompt-10"></a>
### 10. Ready-to-Use French Storefront Prompt (Bilingual Capability Showcase)
*Automatically triggers `fr` language detection for French-speaking storefronts.*

> Produis la fiche produit WooCommerce complète (JSON Parent + HTML long/court + CSV Parent-Enfant) pour le **Google Pixel 9 Pro**.
> - **Boutique** : NovaTech Store (Paris) — Devise : `EUR`
> - **Langue** : Français (`fr`)
> - **Formule éditoriale** : `standard` (450 à 650 mots, 3 H2 × 2 paragraphes, 0 % de phrases > 20 mots, 35–40 % de mots de transition)
> - **Design** : thème `editorial-slate`, couleur d'accent `#2563EB`, CTA désactivé (`OFF`)
> - **Variantes & Stock** : couleurs standards officielles et paires RAM/Stockage constructeur exactes dans `paired_variants[]`, stock par défaut `12`
> - Lance `run_pipeline.py --strict-data` jusqu'à `ALL 6 GATES PASSED`.

---

<a id="studio-rebranding"></a>
## 7. Studio Administration & Fast Rebranding

<a id="prompt-11"></a>
### 11. Save or Reset Persistent Default Studio Settings
*Updates `reference/theme_config.json` via `theme_registry.py` for future runs.*

> Display my current studio configuration (`theme_registry.py --show`), then save these new permanent defaults:
> - **Theme**: `nordic-emerald`
> - **Accent Color**: `#047857`
> - **CTA**: disabled (`--no-cta`)
> - **Default Stock**: `20`
> - **SKU Nomenclature**: `[BRAND]-[MODEL]-[STORAGE]-[RAM]-[COLOR]`
> - **Extra Attributes**: disabled (`--disable-extra-attributes`)

*(To reset the skill before packaging or distribution, simply ask: "Reset `theme_config.json` to clean neutral defaults using `theme_registry.py --reset`.")*

---

<a id="prompt-12"></a>
### 12. Recompile Existing HTML/CSV with a New Theme or `#HEX` Brand Color
*Rebrands an entire validated catalog in seconds without altering approved copy.*

> Without modifying the approved editorial copy in `./product-data/smartphones/`, recompile only the HTML descriptions and WooCommerce CSV into `./output/rebrand-2026/` using:
> - **Theme**: `obsidian-amber`
> - **Brand Color**: `#B45309`
> - **CTA**: enabled (`--with-cta`) pointing to `https://mystore.example.com/deals` ("Explore Our Store")
> - Confirm all 6 gates still return `ALL 6 GATES PASSED` with 0 XSS warnings and 0 duplicate SKUs.

---

<a id="universal-template"></a>
## 8. Universal Copy-Paste Prompt Template

Copy this block and fill in only the lines relevant to your run:

```markdown
Produce the complete WooCommerce product pack(s) (Parent JSON + LONG/SHORT HTML + Parent-Child CSV) for: **[PRODUCT NAME or INVENTORY FILE PATH]**.

- **Language**: `en` / `fr`
- **Store**: `[Store Name]` (`[Optional City]`) — Currency: `[USD / EUR / GBP / XOF]`
- **Editorial Formula**: `compact` (300–450) | `standard` (450–650) | `longform` (700–1000) | `custom` (`[min–max]`, `[X] H2 × [Y] §`)
- **Design**: `editorial-slate` | `nordic-emerald` | `obsidian-amber` | `classic-orange`, accent color `#RRGGBB`
- **CTA Buttons**: `OFF` *(default)* | `ON` (`--with-cta`, URL: `https://...`, label: `...`)
- **Stock & SKU Nomenclature**: default stock `[10]`, pattern `[BRAND]-[MODEL]-[STORAGE]-[RAM]-[COLOR]`
- **WooCommerce Attributes**: Attributes 1–3 default | `--enable-extra-attributes` (`Attribute 4` = `[...]`, `Attribute 5` = `[...]`)
- **Taxonomy Check**: *(optional)* `--taxonomy-csv ./woocommerce-categories-export.csv`
- **Validation**: run `run_pipeline.py` (with `--strict-data` if desired) until `ALL 6 GATES PASSED`.
```
