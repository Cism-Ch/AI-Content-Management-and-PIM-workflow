---
description: "Le Chef d'Atelier. Workflow maître (V4.4) qui orchestre toute la chaîne de production : Langue & Thème -> Data -> Rédaction Parents (formule adaptative) -> Pipeline 6 Gates (QA + HTML thématisé + CSV Parent-Enfant)."
---

# 👑 Workflow Master Orchestrator (V4.4 — `/master-orchestrator`)

Ce workflow est le **point d'entrée unique** de l'usine de production PIM WooCommerce. L'Orchestrateur pilote les agents spécialisés et garantit le passage à **100% PASS** du **Gate d'Audit Qualité sur les Modèles Parents (Parent-First)** avant toute compilation HTML ou export CSV.

---

## 🚀 Invocation
```
/master-orchestrator [Nom de la série ou du produit]
```
*(Ex : `/master-orchestrator Samsung Galaxy S26 Series`)*

---

## 🎯 Séquence d'Orchestration V4.4 (Parent-First)

### Étape 0 : Détection Langue (EN/FR) & Onboarding Complet (Thème, Stock, Nomenclature & Inventaire)
1. **Détecter la langue** (`fr` ou `en`) dès la demande utilisateur et verrouiller `generation_metadata.language`.
2. **Résoudre les paramètres persistants** (politique 4 priorités non bloquante — voir [`Docs/REFERENCE.md`](../../Docs/REFERENCE.md)) :
   - Vérifier `config/theme_config.json` via `python scripts/theme_registry.py --show`.
   - Si `"confirmed_by_user": false` en session interactive, partager [`Templates/theme-preview.html`](../../Templates/theme-preview.html) (studio hors-ligne) et demander en **un seul message concis** : thème (`editorial-slate`, `nordic-emerald`, `obsidian-amber`, `classic-orange`), couleur `#RRGGBB` optionnelle, CTA (`OFF` par défaut ou `ON`), **stock par défaut** (`10`), **nomenclature SKU**, **attributs supplémentaires au-delà de 1–3** (`OFF` par défaut), et éventuel **fichier catalogue/inventaire joint** (`CSV`/`XLSX`/`JSON`). Enregistrer le choix avec :
     ```bash
     python scripts/theme_registry.py --set-default "<theme>" --accent-color "<#RRGGBB>" --default-stock "<qty>"
     ```

### Étape 1 : Collecte des Données Brutes & Cadrage des Déclinaisons (L'Investigateur)
- Vérifier l'existence et les spécifications officielles en temps réel via [`/generate-product-data`](generate-product-data.md).
- **Règle d'Or `paired_variants`** : Identifier si les configurations RAM/ROM/Couleurs sont couplées de façon exclusive ; formaliser la matrice exacte dans `paired_variants[]` et synchroniser `Attribute 1, 2, 3`.
- **Poids strictement optionnel** : Ne jamais inventer ni estimer le poids ; aucune fourchette arbitraire par catégorie n'est imposée.

### Étape 2 : Rédaction 3 Personas & Formule Éditoriale Adaptative (Les Makers)
- Appliquer les 3 personas séquentiels dans la langue détectée (`en` ou `fr`) via [`/production-industrielle-v3`](production-industrielle-v3.md) ou [`/produce-appliance`](produce-appliance.md).
- Choisir et déclarer `generation_metadata.editorial_formula` (`compact` 300–450 mots, `standard` 450–650 mots, `longform` 700–1000 mots, ou `custom`), en maintenant les ratios invariants (`0%` >20 mots, `31%–49%` transitions).
- Positionner `full_specs` (ou `full_specs_table`) **dans `long_description`** ; laisser `cta` omis sauf demande explicite.

### Étape 3 : Exécution du Pipeline Unifié 6 Gates (QA + HTML + CSV Parent-Enfant)
Exécuter l'orchestrateur unifié sur le fichier ou dossier JSON parent :
```bash
python scripts/run_pipeline.py \
  --input "product-data/[marque]" \
  --outdir "products/[marque]/compiled" \
  --output-csv "products/[marque]/woocommerce-import-[marque].csv" \
  --lang auto \
  --store-name "My-eStore" \
  --taxonomy-csv "Categories_produits_du_store.csv"
```
Ce script exécute dans l'ordre et bloque immédiatement au premier échec (`exit 1`) :
1. **Gate 1** : `audit_json_structure.py` (Schéma V4.4, `editorial_formula`, `paired_variants`, URLs sûres).
2. **Gate 2** : `validate_product_data.py` (Specs requises, poids optionnel, synchro Attributs 1–3, ≥2 sources `http(s)`).
3. **Gate 3** : `audit_batch_aioseo.py` (`0%` >20 mots, `31–49%` transitions, bornes `editorial_formula`, `0` hyperbole, H1 Standard B).
4. **Gate 4** : `copywriting_remediation.py detect --fail-on-detect` (Zéro hyperbole EN/FR).
5. **Step 5** : `compile_woocommerce_csv.py` (HTML thématisé `long-*.html` + `short-*.html`, aucun `specs-*.html`, CSV Parent-Enfant `variable` + `variation`, 100% SKUs uniques, protection CSV Formula Injection).
6. **Gate 6** : `validate_html_template.py --data <parent.json>` (Validation structurelle agnostique thème, exactitude word count éditorial JSON=HTML, contrôle sécurité anti-XSS).

- **Boucle Maker/Checker** : En cas d'échec, corriger uniquement le JSON parent concerné et relancer `scripts/run_pipeline.py` jusqu'à `[ALL 6 GATES PASSED]` (`exit 0`).
- **Rapport final** : Toujours préciser la langue, le thème/couleur d'accent, le mode CTA (`OFF`/`ON`), la formule éditoriale appliquée (`preset`, plage de mots, H2, ratio `T/N`) et les scripts de validation exécutés.
