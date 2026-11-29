---
name: content-quality-validator
description: Détecte automatiquement les erreurs éditoriales, structurelles, SEO et sécurité dans les fiches JSON parents et HTML compilés (V4.4) pour le gate QA /audit-product-pack.
---

# Skill: Content Quality Validator (V4.4)

Ce skill définit la grille d'audit qualité et sécurité appliquée en priorité sur les **JSON Parents** (`product-data/`), puis sur les rendus compilés (`long-*.html` et `short-*.html`).

---

## 1. Erreurs Critiques Bloquantes (FAIL immédiat)

1. **Placeholders & Hallucinations** : Présence de `"N/A"`, `"TBD"`, `"TODO"`, `{{...}}` ou qualificatifs vagues non chiffrés dans les spécifications.
2. **Hyperboles & Superlatifs** : Tout mot interdit FR ou EN (*incroyable, révolutionnaire, ultime, inégalé, exceptionnel, revolutionary, unmatched, breathtaking, flawless...*) détecté par `audit_aioseo_sentences.py` et `copywriting_remediation.py`.
3. **Non-conformité AIOSEO** :
   - **Phrases > 20 mots** : `> 0.0%` (seuil strict V4.4 = **0%**).
   - **Taux de transitions** : hors de `]30%, 50%[` (cible 35–40%).
   - **Volume éditorial** : hors des bornes déclarées dans `generation_metadata.editorial_formula` (`compact` 300–450, `standard` 450–650, `longform` 700–1000, `custom`).
4. **Incohérence `paired_variants` & SKUs** : Doublon de `sku_suffix`, produit cartésien aveugle, ou désynchronisation avec `Attribute 1, 2, 3 value(s)`.
5. **Titres génériques & Tags squelettiques** : H1 contenant *« Fiche Technique »* / *« Technical Sheet »*, ou `< 8` tags dans `woocommerce_csv.Tags` (cible 10–14).
6. **Sécurité & Hygiène HTML/URL (V4.4)** :
   - Présence de `<script>`, `<iframe>`, `<object>`, `javascript:`, `vbscript:`, `data:text/html` ou d'attributs `on*=`.
   - URL source non `http(s)` ou présence de domaines tiers/comparateurs (`gsmarena.com`, `kimovil.com`, `versus.com`, `frandroid.com`, `lesnumeriques.com`).
   - Présence d'un fichier déprécié `specs-*.html` (les specs doivent être embarquées dans `long-*.html`).
7. **Erreurs grammaticales & confusion matérielle** : Doubles déterminants (*« Le cette »*), confusion RAM/Stockage (*« 256 Go de RAM »*), contradiction entre le texte et le tableau technique.

## 2. Règle Poids & CTA (Non Bloquants par Défaut)
- **Poids strictement optionnel** : Ne jamais émettre d'erreur si le poids est absent ou s'il sort d'une ancienne fourchette de catégorie. Signaler uniquement une valeur numérique `<= 0` ou un placeholder `"N/A"` dans `Attribute 4`.
- **CTA optionnels** : L'absence du bloc `cta` est conforme par défaut (`OFF`). Vérifier les 2 boutons CTA uniquement lorsque `--with-cta` est activé.

---

## 3. Exécution Automatisée du Gate QA (V4.4)

```bash
# Audit complet + compilation + validation sécurité HTML en 1 commande
python scripts/run_pipeline.py \
  --input "product-data/[marque]" \
  --outdir "products/[marque]/compiled" \
  --output-csv "products/[marque]/woocommerce-import.csv" \
  --lang auto --strict-data

# Ou validation HTML & sécurité ciblée sur un pack déjà compilé
python scripts/validate_html_template.py \
  --product-path "products/[marque]/compiled/[slug]" \
  --data "product-data/[marque]/[slug].json"
```
