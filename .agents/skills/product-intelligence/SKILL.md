---
name: product-intelligence
description: Moteur de recherche et d'extraction certifiée des spécifications techniques pour les fiches produits JSON parents (Tech & Appliance, EN/FR, poids strictement optionnel sans fourchette). Source de vérité pour /generate-product-data et /produce-appliance.
---

# SKILL: Product Intelligence — Recherche & Génération de Fiches Produits JSON (V4.4)

Ce skill définit la procédure opérationnelle pour **rechercher, structurer et valider** des données produits Tech et Appliance sous forme de JSON parents vérifiés pour [`/generate-product-data`](../../workflows/generate-product-data.md).

> [!CAUTION]
> **DIRECTIVE IMPÉRATIVE** : Soumis à [`VERIFICATION_IMPERATIVE.md`](../../directives/VERIFICATION_IMPERATIVE.md). **Aucune donnée technique ne doit provenir de la mémoire interne de l'IA.** Chaque SKU, spécification, coloris et prix doit provenir d'une recherche web en temps réel.

---

## Directives Fondamentales (V4.4)

1. **Précision Absolue des Model Numbers (SKU)** : Toujours confirmer le **SKU Global / International** sur le site constructeur officiel + 2e source fiable. Ne jamais extrapoler depuis un modèle voisin. Documenter tout risque d'homonymie dans `disambiguation_notes`.
2. **Détection de Langue (`en` / `fr`)** : Verrouiller `generation_metadata.language` selon la langue utilisateur avant de structurer le JSON.
3. **Coloris Standard vs Exclusifs & `paired_variants`** : Séparer strictement les coloris standard (vendables) des coloris exclusifs constructeur. Déclarer les couples matériels exacts dans `paired_variants[]` (RAM / Stockage / Couleur / Prix / `sku_suffix` unique) pour interdire tout produit cartésien aveugle.
4. **Gestion du Poids Strictement Optionnelle (Sans Fourchette)** :
   - Le poids (`weight` / `weight_kg`) est **strictement optionnel** et **aucune fourchette min/max par catégorie** n'est imposée (cf. [`category_specs_map.json`](../../../scripts/tools/product_data/category_specs_map.json)).
   - Raisons : écart entre poids net constructeur et poids brut emballé logistique, variations par finition/lot régional, produits multi-blocs (climatiseurs split unité intérieure + extérieure), données non publiées par les fabricants.
   - **Ne jamais estimer ni inventer un poids** : omettre le champ s'il n'est pas publié, ou consigner la notation multi-unités exacte telle que publiée par le constructeur.
5. **Sources Sûres `http(s)` Uniquement** : Minimum 2 sources web vérifiées (`http://` ou `https://`, rejet de toute URL malformée ou non sûre). Pour les JSON clients compilés en HTML, ne conserver que les 3 liens neutres (site officiel constructeur + 2 recherches Google).
6. **Zéro Placeholder** : Interdiction de `""`, `"N/A"`, `"TBD"`, `"TODO"` dans les champs obligatoires.

---

## Validation Automatique (Gate 2)

```bash
# Validation unitaire
python scripts/tools/product_data/validate_product_data.py --input "product-data/[brand]/[model].json"

# Validation batch stricte
python scripts/tools/product_data/validate_product_data.py --input "product-data/[brand]/" --batch --strict
```

## Ressources
- **Category Map (V4.4)** : [`scripts/tools/product_data/category_specs_map.json`](../../../scripts/tools/product_data/category_specs_map.json)
- **Validateur (V4.4)** : [`scripts/tools/product_data/validate_product_data.py`](../../../scripts/tools/product_data/validate_product_data.py)
- **Exemple Certifié 100% PASS** : [`Templates/example-product.json`](../../../Templates/example-product.json)
- **Orchestrateur Maître** : [`master-orchestrator.md`](../../workflows/master-orchestrator.md)
