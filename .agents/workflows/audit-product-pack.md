---
description: "Workflow Agent QA (Checker V4.4). Réalise un audit qualité et sécurité strict des fiches JSON parents et des rendus HTML compilés."
---

# 🕵️ Workflow Assurance Qualité (V4.4 — `/audit-product-pack`)

Ce workflow définit le rôle d'inspecteur intransigeant (**Checker**) chargé de valider les **JSON Parents** (`product-data/`) avant toute compilation HTML ou export CSV, puis de contrôler la conformité et la sécurité du HTML compilé.

---

## 🚀 Invocation
```
/audit-product-pack [Chemin_du_fichier_JSON_ou_Dossier]
```

---

## 🎯 Processus d'Audit (4 Étapes V4.4)

### Étape 1 : Contrôle Éditorial, Structurel & Sécurité (JSON Parent)
Vérifier sur le JSON parent en cohérence avec [`content-quality-validator`](../skills/content-quality-validator/SKILL.md) :
- **Langue (`generation_metadata.language`)** : `"fr"` ou `"en"`, cohérente dans tout le document.
- **Formule Éditoriale Adaptative (`generation_metadata.editorial_formula`)** : `preset` (`compact` | `standard` | `longform` | `custom`), nombre de sections H2 (`2–6`) et paragraphes (`1–3`) alignés, **0% de phrases > 20 mots**, taux de transitions strictement **> 30% et < 50%**.
- **Titres Standard B** : Aucune formule générique (*« Fiche Technique »*, *« Technical Sheet »*).
- **Zéro Hyperbole** : Aucun superlatif/exagération FR ou EN.
- **Déclinaisons `paired_variants` [GATE BLOQUANT]** : Présentes pour tout modèle multi-configurations, `sku_suffix` 100% uniques, synchronisées avec `Attribute 1, 2, 3`.
- **Poids Strictement Optionnel** : Ne jamais exiger de poids ni rejeter sur fourchette arbitraire ; rejeter uniquement une valeur numérique `<= 0` ou un placeholder (`N/A`, `TBD`).
- **CTA Optionnel & Sources Sûres** : Le bloc `cta` est optionnel (CTA `OFF` par défaut) ; toutes les URLs (`sources`, `specs_sources`, `footer.sources`, `cta`) doivent être des URLs `http(s)` sûres sans lien tiers/comparateur.
- **Tags Enrichis** : 10 à 14 tags pertinents et dédoublonnés dans `woocommerce_csv.Tags`.

### Étape 2 : Exécution des Scripts QA Python (Batch ou Unitaire)
```bash
# 1. Audit Structure JSON V4.4 (editorial_formula, paired_variants, URLs, CTA optionnel)
python scripts/tools/product_data/audit_json_structure.py --dir "product-data/[marque]"

# 2. Validation Specs Factuelles, Poids Optionnel & Sources http(s)
python scripts/tools/product_data/validate_product_data.py --input "product-data/[marque]" --batch

# 3. Audit AIOSEO EN/FR (0% >20 mots, 31-49% transitions, word count adaptatif, H1)
python scripts/tools/data_processing/audit_batch_aioseo.py --dir "product-data/[marque]" --lang auto

# 4. Détection Hyperboles EN/FR (bloquant)
python scripts/tools/data_processing/copywriting_remediation.py detect --products-dir "product-data/[marque]" --fail-on-detect
```
*(Ou exécuter directement l'ensemble des 6 gates — incluant compilation + validation HTML/XSS — via `python scripts/run_pipeline.py`.)*

### Étape 3 : Contrôle HTML & Sécurité Post-Compilation (Gate 6)
```bash
python scripts/validate_html_template.py \
  --product-path "products/[marque]/compiled/[slug]" \
  --data "product-data/[marque]/[slug].json"
```
Vérifie : agnostique des 4 thèmes, exactitude du word count éditorial JSON=HTML, absence de `specs-*.html`, conformité CTA opt-in (`--with-cta` uniquement si activé), et **0 faille XSS** (`<script>`, `<iframe>`, `javascript:`, `on*=`).

### Étape 4 : Routage des Erreurs (Maker/Checker)
- **Erreur Éditoriale / Structure / QA** → Émettre **FAIL**, lister les champs exacts en erreur et renvoyer au Maker pour correction sur le JSON parent.
- **Bug de Script Python** → Diagnostiquer le JSON d'entrée d'abord ; si le bug vient du script, le signaler, appliquer une correction chirurgicale, retester (`exit 0`), puis reprendre l'audit.
- **100% PASS** → Autoriser l'export CSV WooCommerce final.
