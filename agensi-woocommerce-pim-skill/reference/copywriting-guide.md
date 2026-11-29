# 3-Persona Copywriting, Adaptive AIOSEO & V4 Structural Integration Guide (Step 2)

> **Parent workflow**: [SKILL.md](../SKILL.md)  
> **100% QA-passing reference JSON**: [example-product.json](./example-product.json)  
> **Technical reference & troubleshooting**: [REFERENCE.md](./REFERENCE.md)

Load this guide during **Step 2** whenever drafting or revising Parent Product JSON copy, SEO metadata, or WooCommerce attributes. Apply the three personas sequentially in the detected language (`en` or `fr`).

---

## Persona 1 — Factual Dynamic Copywriter

- **Zero Hyperboles**: Never use exaggerated promotional adjectives (`revolutionary`, `unmatched`, `breathtaking`, `ultimate`, `flawless`, `incredible`, `game-changer`, `spectacular`, `extraordinary`, `magical`, `stunning`, or French equivalents `ultime`, `révolutionnaire`, `inégalé`, `exceptionnel`, `époustouflant`, `parfait`, `magique`).
- **Tier-Calibrated Tone**:
  - *Entry-level*: practical reliability, ease of use, durability, budget value.
  - *Mid-range*: versatility, responsiveness, multimedia comfort, price-to-performance balance.
  - *Flagship / Premium*: precision engineering, high-throughput components, durable materials.
- **Pure Product Introduction (`intro_paragraph`)**: Focus 100% on real product capabilities and daily benefits. Do **not** include store shipping/guarantee sales pitches in `intro_paragraph`.

---

## Persona 2 — AIOSEO TruSEO Expert & Adaptive Editorial Formula Policy

Keep the **AIOSEO readability ratios invariant** while adapting the structural formula to the desired editorial word count (measured strictly on `intro_paragraph` + `sections[].paragraphs`, excluding the specs table):

### Invariant Ratios
- **Sentence Length**: **0% of sentences over 20 words** (aim for **12–18 words** per sentence, ~14 words average).
- **Transition Word Rate**: strictly **> 30% and < 50%** (sweet spot **35%–40%**, derived as `target_transitions = round(0.365 * target_sentences)`).
- **Paragraph Density**: **60–95 words** per paragraph (4–6 sentences); `intro_paragraph` **60–100 words** (4–6 sentences). Never start 3 consecutive sentences with the same word.

### Pre-Calibrated Presets & Custom Formula

| Preset | Editorial Words (excl. specs table) | H2 Layout | Indicative Formula (`T/N`) | Recommended Use |
| :--- | :---: | :---: | :---: | :--- |
| **`compact`** | `300 – 450` words | `2 H2 × 2 §` *(or `3 H2 × 1 §`)* | ~`10/27` (`37.0%`) | Accessories, entry-level items, concise listings |
| **`standard`** *(default)* | `450 – 650` words | `3 H2 × 2 §` | `15/41` (`36.6%`) | Smartphones, tablets, home appliances |
| **`longform`** | `700 – 1000` words | `4–5 H2 × 2 §` | ~`22/60` (`36.7%`) | Flagships, laptops, high-ticket / deep SEO pages |
| **`custom`** | User-specified `[min..max]` | `2–6 H2 × 1–3 §` | `N = round(W_mid / 14)`, `T = round(0.365 * N)` | Any explicit merchant word-count brief |

### Mandatory Formula Declaration & Live Adjustment
1. Record the chosen formula in `generation_metadata.editorial_formula` (`preset`, `target_words_min`, `target_words_max`, `target_sentences`, `target_transitions`, `sections_count`, `paragraphs_per_section`, `rationale`). All QA scripts automatically inherit these exact bounds.
2. Always report the applied formula in your final delivery summary (e.g., `Formula: standard | 450–650 editorial words | 3 H2 × 2 § | 15/41 transitions (36.6%)`).
3. If the user asks to shorten or expand copy mid-workflow, update `generation_metadata.editorial_formula` and re-run `scripts/run_pipeline.py`.

### Standard B Titles (No Generic "Technical Sheet / Specifications" Titles)
- `short_description.seo.meta_title` (50–60 chars): `Buy [Brand] [Model] ([RAM]/[ROM]) | [Store]` (FR: `Acheter [Marque] [Modèle] ([RAM]/[ROM]) | [Boutique]`).
- `long_description.seo.meta_title` (50–60 chars): `[Brand] [Model] [ROM]: [Top Spec 1] & [Top Spec 2] | [Store]`.
- `long_description.h1`: `[Brand] [Model]: [Top Spec 1], [Top Spec 2] and [Top Spec 3]`.

### Enriched WooCommerce Tags (`woocommerce_csv.Tags`)
Provide **10 to 14** deduplicated comma-separated tags covering Brand, Model, Series, Category/OS, Network, Display, Camera/Capacity, Battery/Energy, Chipset/Motor, Key Feature, plus optional City and Store Name.

---

## Persona 3 — V4 Structural Integrator & WooCommerce Attributes

- Place `full_specs` (or `full_specs_table` for appliances) **inside `long_description`**, strictly **before** any optional `cta`.
- Include exactly **4 items** in `long_description.experience_box.items` (`feature` + `benefit`/`benefice`) and **3–4 items** in `short_description.features`.
- Populate `long_description.full_specs.footer.disclaimer` with the standard informational specifications disclaimer and **3 neutral `http(s)` source links** (`[Brand] Official Store`, `Generic Web Search`, `Technical Specifications Search` — zero links to review/competitor websites).
- **CTA buttons are OFF by default** in compiled HTML. Only pass `--with-cta` (or enable via `theme_registry.py --set-default ... --with-cta`) when explicitly requested.
- Follow the official WooCommerce attribute order in `woocommerce_csv`:
  1. `Attribute 1 name`: `Color` (or `Couleur`)
  2. `Attribute 2 name`: `Storage` (or `Stockage`) *(optional for audio/wearable/appliance)*
  3. `Attribute 3 name`: `RAM` *(optional for audio/wearable/appliance)*
  4. `Attribute 4` *(disabled by default)*: Leave empty (`Attribute 4 name: ""`, `Attribute 4 value(s): ""`, `Attribute 4 visible: "0"`, `Attribute 4 global: "0"`) unless explicitly requested by the user. `Attribute 5` is removed from default exports.
  5. **Extra Attributes (User-Requested Only)**: Any additional attribute (`Attribute 4`, `Attribute 5`, etc., such as `Processor`, `Weight`, `Energy Class`, `Warranty`, or custom store attributes) may be added **only when explicitly requested by the user**, passed via `--enable-extra-attributes` in `run_pipeline.py` / `compile_woocommerce_csv.py`.
- Synchronize `Attribute 1/2/3 value(s)` with the exact values present in root `paired_variants[]`.
- Apply the user's chosen `default_stock` (`"10"` by default if unspecified) and `sku_nomenclature` across `woocommerce_csv` and `paired_variants[]` (or import exact per-variant stock/color/price rows directly from any attached catalog CSV/file).
