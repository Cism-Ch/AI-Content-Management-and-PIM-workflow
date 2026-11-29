# Onboarding, Store Parameters & Studio Configuration (Step 0)

> **Parent workflow**: [SKILL.md](../SKILL.md)  
> **Offline theme studio**: [theme-preview.html](./html/theme-preview.html)  
> **Saved persistent defaults**: [theme_config.json](./theme_config.json)  
> **CLI manager**: [theme_registry.py](../scripts/theme_registry.py)

Load this guide during **Step 0** when `"confirmed_by_user": false`, when configuring custom storefront parameters, or when updating persistent defaults (`theme`, `#RRGGBB` accent color, CTA, default stock, SKU nomenclature, extra attributes).

---

## 1. Configurable Store Parameters (Defaults)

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

## 2. 4-Priority Non-Blocking Onboarding Policy

1. **Priority 1 — Explicit Request**: If the user already specified theme, `#RRGGBB` accent color, CTA, default stock, nomenclature, extra attributes, or attached a catalog/inventory file (CSV, XLSX, JSON, etc.), apply those values directly.
2. **Priority 2 — Saved Persistent Default**: Inspect `reference/theme_config.json` (or run `python <SKILL_DIR>/scripts/theme_registry.py --show`). If `"confirmed_by_user": true`, apply the saved defaults silently without asking again.
3. **Priority 3 — First-Time Interactive Onboarding**: If `"confirmed_by_user": false` AND the session is interactive (the user did not request an unattended/default-only run), share `<SKILL_DIR>/reference/html/theme-preview.html` (100% offline studio) and send **one concise onboarding message** covering:
   - **Visual Theme, Accent Color & CTA**: preferred theme (`editorial-slate`, `nordic-emerald`, `obsidian-amber`, `classic-orange`), optional `#RRGGBB` brand accent color, and CTA `OFF` (default) or `ON`.
   - **Default Stock**: stock quantity to assign per variant on first production (defaults to **`10`** if left unspecified).
   - **Workflow Nomenclature**: SKU and naming convention to follow (e.g., `[BRAND]-[MODEL]-[SKU]` / `[PARENT]-[STORAGE]-[RAM]-[COLOR]` or the merchant's own SKU/naming convention).
   - **Optional Attached Inventory / Catalog File**: invite the user to attach any CSV (or other structured file) specifying available models, variants, colors, prices, and stock levels — noting that a **cleaned input file significantly speeds up agent processing** while applying the full workflow.
   - **Optional Extra WooCommerce Attributes**: clarify that only Attributes 1–3 (`Color`/`Couleur`, `Storage`/`Stockage`, `RAM`) are active by default (`Attribute 4` is disabled by default; `Attribute 5` is removed) and ask if they need any additional attributes.
4. **Priority 4 — Autonomous / Non-Interactive Fallback**: If the user asks for an immediate batch/default run without questions, proceed directly with `reference/theme_config.json` (`editorial-slate`, CTA `OFF`, `default_stock="10"`, `Attribute 4` disabled).

---

## 3. Persisting or Resetting Studio Defaults (`theme_registry.py`)

After Priority 3 onboarding (or whenever the user updates their studio defaults), persist their choices:

```bash
python <SKILL_DIR>/scripts/theme_registry.py \
  --set-default "<theme>" \
  --accent-color "<#RRGGBB>" \
  --default-stock "<10>" \
  --nomenclature "<pattern>"
# Append --with-cta if the user opted into CTA buttons (or --no-cta to disable)
# Append --enable-extra-attributes if the user requested Attribute 4+ (or --disable-extra-attributes)
```

Useful inspection and reset commands:
- Inspect active defaults: `python <SKILL_DIR>/scripts/theme_registry.py --show`
- Reset to clean neutral defaults before packaging/distribution: `python <SKILL_DIR>/scripts/theme_registry.py --reset`
