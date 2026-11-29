---
description: "Workflow agentique V4.4 de génération de fiches produits JSON vérifiées (Tech & Appliance, EN/FR). Poids strictement optionnel sans fourchette, paired_variants et anti-hallucination."
---

# 🔍 Workflow Product Intelligence (V4.4 — `/generate-product-data`)

Ce workflow génère des **fichiers JSON parents de référence** contenant des données produits vérifiées et structurées en temps réel.

> [!CAUTION]
> **DIRECTIVE IMPÉRATIVE** : Soumis à [`VERIFICATION_IMPERATIVE.md`](../directives/VERIFICATION_IMPERATIVE.md). Ne JAMAIS remplir un champ technique (SKU, specs, coloris, prix) depuis la mémoire IA. Toute donnée provient d'une **recherche web vérifiée en temps réel** (site constructeur officiel + base specs réputée).

> **⚠️ RÈGLE D'OR** : Ce workflow ne génère ni HTML ni CSV. Il produit les JSON parents certifiés stockés dans `product-data/`.

---

## 📋 Prérequis
1. Initialiser le skill [`product-intelligence`](../skills/product-intelligence/SKILL.md).
2. Détecter la langue utilisateur (`fr` ou `en`) et la consigner dans `generation_metadata.language`.
3. Gabarits disponibles dans [`Templates/`](../../Templates/) (`Template_Pack_v3_*.json`, `Template_ProductData_tech.json`, `Template_ProductData_appliance.json`, exemple certifié [`Templates/example-product.json`](../../Templates/example-product.json)).

---

## 🎯 Pipeline (5 Stages)

### Stage 1 : Identification & Énumération
1. Analyser la demande et vérifier l'existence en ligne :
   ```bash
   python scripts/tools/product_data/check_product_existence.py --product "[Nom du produit]" --color "[Coloris]" --category "[Catégorie]"
   ```
2. Identifier toutes les variantes de la série et confirmer leur **SKU officiel Global / International** (jamais un SKU opérateur US ou Chine sauf demande explicite).

### Stage 2 : Recherche Web & Sourcing Vérifié
Pour chaque modèle, indépendamment (interdiction d'extrapoler d'un modèle voisin) :
1. Vérifier les spécifications matérielles auprès d'au moins **2 sources web distinctes** (site constructeur officiel + base technique reconnue).
2. **Coloris Standard vs Exclusifs & `paired_variants`** : Ne placer que les coloris standard vendables dans `woocommerce_csv` et formaliser la matrice exacte des couples RAM/ROM/Couleur dans `paired_variants[]` dès ce stade.
3. **Gestion du Poids (Strictement Optionnelle — Zéro Fourchette)** :
   - Le poids est **optionnel** et aucune fourchette min/max par catégorie n'est imposée (voir [`category_specs_map.json`](../../scripts/tools/product_data/category_specs_map.json)).
   - Si le constructeur ne publie pas de poids certifié, **laisser le champ vide/omis** (ne jamais estimer ni inventer).
   - Pour les produits multi-blocs (ex. climatiseurs split), noter les deux poids tels que publiés (`"11 kg (unité int.) / 28 kg (unité ext.)"`) ; le poids d'expédition colis reste géré côté logistique WooCommerce.
4. **3 Liens Sources Neutres `http(s)`** : Pour l'export client, ne conserver dans `sources` que le lien constructeur officiel + les 2 recherches Google neutres (zéro lien comparateur/concurrent, zéro URL `javascript:`/`data:`).

### Stage 3 : Assemblage JSON Parent
Sauvegarder le JSON parent dans `product-data/[brand-slug]/[model-slug].json` avec `"template_version": "4.4"` / `"schema_version": "4.4"`, `product_identity`, `model_numbers`, `paired_variants[]`, `colors`, `key_specifications`, `woocommerce_csv` (`Tags`: 10 à 14 tags enrichis) et `sources[]`.

### Stage 4 : Validation Automatique
```bash
# Unitaire
python scripts/tools/product_data/validate_product_data.py --input "product-data/[brand]/[model].json"

# Batch (toute la série)
python scripts/tools/product_data/validate_product_data.py --input "product-data/[brand]/" --batch --strict
```
Corriger toute erreur `FATAL` jusqu'à `exit 0`.

### Stage 5 : Rapport de Production
Produire un tableau récapitulatif : Produit | SKU | Fichier | Statut | Confiance | Avertissements éventuels, puis transmettre au workflow [`/production-industrielle-v3`](production-industrielle-v3.md) ou [`/produce-appliance`](produce-appliance.md).
