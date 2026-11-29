---
name: produce-appliance
description: "Industrial production of an appliance product pack (LONG + SHORT) under V4.4 Parent-First standards (optional/multi-unit weight, 4 themes + #HEX accent, opt-in CTA, single-command pipeline)."
---

# ❄️ Workflow Appliance Production (Norme V4.4 — `/produce-appliance`)

Ce workflow automatise la création de fiches produits certifiées pour le gros et petit électroménager, le froid et la climatisation via `/produce-appliance [Product Name]`.

---

## 🎯 Étapes Opérationnelles V4.4

### 1. Analyse, Langue & Thème
- Détecter la langue (`fr` ou `en`) et initialiser le skill [appliance-factory](../skills/appliance-factory/SKILL.md).
- Vérifier la taxonomie dans [Categories_produits_du_store.csv](../../Categories_produits_du_store.csv).
- Résoudre le thème visuel (`config/theme_config.json`, studio hors-ligne [`Templates/theme-preview.html`](../../Templates/theme-preview.html)), la couleur `#RRGGBB` optionnelle et le mode CTA (**désactivé par défaut**, activable via `--with-cta`).

> [!CAUTION]
> **DIRECTIVE IMPÉRATIVE** : Soumis à [`VERIFICATION_IMPERATIVE.md`](../directives/VERIFICATION_IMPERATIVE.md). Toute donnée technique (SKU, dimensions HxLxP, puissance, classe énergétique, gaz réfrigérant, capacité) DOIT provenir d'une **recherche web vérifiée en temps réel**.

### 2. Data Sourcing & Politique Poids Électroménager
- Vérifier si un JSON certifié existe déjà dans `product-data/[marque]/[slug].json` ; sinon sourcer sur le site constructeur officiel (Midea, Hisense, Beko, Nasco, etc.) + distributeurs vérifiés.
- **Poids strictement optionnel (zéro fourchette arbitraire)** : De nombreux appareils (climatiseurs split unité intérieure + extérieure, congélateurs avec emballage palette, petit électroménager) ont des poids composites ou non publiés. Ne jamais estimer de poids : omettre le champ s'il n'est pas vérifié, ou indiquer le format multi-unités dans `full_specs_table` (`"11 kg (unité int.) / 28 kg (unité ext.)"`), et laisser `Attribute 4` vide si non pertinent.

### 3. Rédaction 3 Personas & Formule Adaptative (V4.4)
Utiliser le gabarit [`Templates/Template_Pack_v3_appliance.json`](../../Templates/Template_Pack_v3_appliance.json) (`"template_version": "4.4"`, `"template_group": "APPLIANCE"`) :
1. **Persona 1 (Copywriter Factualité Dynamique)** : Ton factuel axé confort domestique, efficacité énergétique et durabilité ; **0 hyperbole** (FR/EN) ; `intro_paragraph` 100% produit (max 100 mots).
2. **Persona 2 (Expert SEO AIOSEO — Formule Adaptative)** :
   - **0% de phrases > 20 mots** et **31%–49% de transitions**.
   - Déclarer `generation_metadata.editorial_formula` (`standard` 450–650 mots par défaut, ou `compact`/`longform`/`custom` selon le besoin).
   - 10 à 14 tags WooCommerce enrichis.
3. **Persona 3 (Intégrateur Technique V4.4)** :
   - `full_specs_table` (4–5 sections groupées, 14+ lignes) **dans `long_description`** ; compilation via [`Template-Appliance/TEMPLATE_APPLIANCE_LONG.html`](../../Template-Appliance/TEMPLATE_APPLIANCE_LONG.html).
   - 3 liens sources neutres `http(s)` (zéro lien concurrent).

### 4. Pipeline Unifié 6 Gates (QA + Compilation HTML Thématisée + CSV WooCommerce)
```bash
python scripts/run_pipeline.py \
  --input "product-data/[marque]/[slug].json" \
  --outdir "products-appliance/[marque]/compiled" \
  --output-csv "products-appliance/[marque]/woocommerce-import-[marque].csv" \
  --lang auto \
  --store-name "My-eStore" \
  --taxonomy-csv "Categories_produits_du_store.csv"
```
Corriger toute erreur directement sur le JSON parent jusqu'à `[ALL 6 GATES PASSED]` (`exit 0`).
