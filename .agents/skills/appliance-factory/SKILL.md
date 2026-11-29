---
name: appliance-factory
description: Procédures industrielles V4.4 (HTML LONG + SHORT thématisés, poids optionnel/multi-blocs, CTA opt-in) pour le Gros et Petit Électroménager, le Froid et la Climatisation. Moteur exclusif pour /produce-appliance.
---

# SKILL: Appliance Production Factory (V4.4)

Ce skill définit la procédure opérationnelle pour produire des fiches produits certifiées (LONG + SHORT avec tableau technique embarqué) pour l'électroménager, le froid et la climatisation via [`/produce-appliance`](../../workflows/produce-appliance.md).

---

## Directives Fondamentales (V4.4)

1. **Rédaction via JSON Parent Uniquement** : Ne jamais coder le HTML manuellement. Remplir [`Templates/Template_Pack_v3_appliance.json`](../../../Templates/Template_Pack_v3_appliance.json) (`"template_version": "4.4"`, `"template_group": "APPLIANCE"`) et compiler via [`scripts/run_pipeline.py`](../../../scripts/run_pipeline.py) (qui appelle `build_product_pack.py` avec [`Template-Appliance/TEMPLATE_APPLIANCE_LONG.html`](../../../Template-Appliance/TEMPLATE_APPLIANCE_LONG.html)).
2. **Thèmes Visuels & CTA Optionnels** : Utiliser le thème configuré dans [`config/theme_config.json`](../../../config/theme_config.json) (4 thèmes disponibles : `editorial-slate`, `nordic-emerald`, `obsidian-amber`, `classic-orange`, couleur `#RRGGBB` WCAG, aperçu [`Templates/theme-preview.html`](../../../Templates/theme-preview.html)). Les boutons CTA sont **désactivés par défaut** (`--with-cta` en option explicite).
3. **Recherche Web Vérifiée** : Soumis à [`VERIFICATION_IMPERATIVE.md`](../../directives/VERIFICATION_IMPERATIVE.md). Minimum 2 sources web distinctes ; aucune valeur `"N/A"` ou inventée dans `full_specs_table`. Si une spec est introuvable, supprimer la ligne.
4. **Gestion du Poids Électroménager (Strictement Optionnelle — Sans Fourchette)** :
   - Aucune fourchette min/max par catégorie n'est imposée.
   - Pour les climatiseurs split (unité intérieure + extérieure) ou équipements multi-blocs, indiquer les deux valeurs nettes publiées dans `full_specs_table` (ex. `"11 kg (unité int.) / 28 kg (unité ext.)"`) et laisser `Attribute 4` vide si non pertinent.
   - Ne jamais estimer de poids si absent de la documentation constructeur ; le poids brut emballé/palette se gère dans la logistique WooCommerce.
5. **Formule Éditoriale Adaptative & AIOSEO (EN/FR)** :
   - Détecter la langue (`fr` ou `en`) dès le démarrage (`generation_metadata.language`).
   - **0% de phrases > 20 mots**, **31%–49% de transitions**, **0 hyperbole**.
   - Presets : `standard` (`450–650` mots éditoriaux hors tableau, `3 H2 × 2 §`) par défaut, ou `compact` / `longform` / `custom` déclarés dans `generation_metadata.editorial_formula`.
6. **Taxonomie & Sources Neutres** : Vérifier les chemins de catégories contre [`Categories_produits_du_store.csv`](../../../Categories_produits_du_store.csv) (`--taxonomy-csv`). Conserver exactement 3 liens sources neutres `http(s)` (site constructeur + 2 recherches Google, zéro site concurrent).

---

## Mapping des Sections de Tableau (`full_specs_table` — 4 à 5 sections, 14+ lignes)

| Famille d'appareil | Sections recommandées (4–5 groupes) |
| :--- | :--- |
| **Froid** (Réfrigérateur, Congélateur) | Général, Énergie, Capacité, Technologie |
| **Cuisson** (Gazinière, Plaque, Four) | Général, Cuisson, Structure, Options & Sécurité |
| **Soin du Linge** (Lave-linge, Sèche-linge) | Général, Performance, Dimensions, Programmes |
| **Climatisation** (Split, Mobile) | Général (BTU/Type), Énergie (Classe/Gaz R32/R410A), Dimensions (Int/Ext), Fonctions |
| **Petit Électroménager / Eau / Ventilation** | Général, Performance (Watts/Capacité), Construction, Fonctions & Sécurité |
| **Audio-Visuel** (Smart TV) | Affichage, Smart & Audio, Réception & Protection, Connectique, Général & Montage |

---

## Exécution & Validation (Pipeline 6 Gates)

```bash
python scripts/run_pipeline.py \
  --input "product-data/[marque]/[slug].json" \
  --outdir "products-appliance/[marque]/compiled" \
  --output-csv "products-appliance/[marque]/woocommerce-import-[marque].csv" \
  --lang auto \
  --store-name "My-eStore" \
  --taxonomy-csv "Categories_produits_du_store.csv"
```
En cas d'enrichissement post-export spécifique (prix/couleurs/tags), le toolkit [`scripts/tools/data_processing/wc_csv_toolkit.py`](../../../scripts/tools/data_processing/wc_csv_toolkit.py) reste disponible.
