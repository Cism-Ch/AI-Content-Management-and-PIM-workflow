---
description: '[V4.4 - Master Router] Point d''entrée du workflow de production industrielle PIM WooCommerce (Tech & Appliance) : Détection EN/FR, Formule adaptative, 4 Thèmes + #HEX WCAG, CTA optionnels, Poids optionnel, Pipeline sécurisé 6 Gates.'
---

# 🚀 Workflow de Production Industrielle V4.4 (Master Router)

Ce document est le **point d'entrée et de routage** de la chaîne de production. Il garantit un **Gate d'Audit Qualité Parent-First** strict avant toute compilation HTML ou export CSV WooCommerce.

> **RÈGLE D'OR** : L'IA ne rédige JAMAIS de HTML à la main. Elle remplit un moule JSON Parent (référence certifiée : [`Templates/example-product.json`](../../Templates/example-product.json)) puis exécute [`scripts/run_pipeline.py`](../../scripts/run_pipeline.py) qui valide, compile `long-*.html` + `short-*.html` (tableau technique embarqué, zéro `specs-*.html`) et génère le CSV Parent-Enfant sécurisé.

---

## 📋 Séquence de Production en 4 Phases (V4.4)

### 🌐 Phase 0 : Langue (EN/FR), Onboarding Complet & Extraction Données (Modèles Parents)
1. **Détection Langue (`en` ou `fr`)** : Verrouiller `generation_metadata.language` selon la langue de l'utilisateur avant toute rédaction.
2. **Onboarding (Thème, Stock, Nomenclature, Attributs 1–3 & Fichier Inventaire)** : Résoudre via `config/theme_config.json` (`python scripts/theme_registry.py --show` — manuel complet : [`Docs/REFERENCE.md`](../../Docs/REFERENCE.md)). Au premier lancement interactif, partager [`Templates/theme-preview.html`](../../Templates/theme-preview.html) puis sauvegarder les choix (`editorial-slate` / `nordic-emerald` / `obsidian-amber` / `classic-orange`, `#RRGGBB` optionnel, CTA `OFF`, stock `10`, attributs 1–3 par défaut).
3. **Sourcing Vérifié en Temps Réel** : Appliquer [`VERIFICATION_IMPERATIVE.md`](../directives/VERIFICATION_IMPERATIVE.md). Ne jamais inventer de SKU, poids, dimensions ou coloris. Si un fichier inventaire (`CSV`/`XLSX`/`JSON`) est fourni, l'utiliser comme référence de variantes/stock/prix.
4. **Cadrage `paired_variants` (OBLIGATOIRE AVANT RÉDACTION)** : Formaliser les couples exacts RAM/ROM/Couleur à la racine du JSON parent et synchroniser de manière bidirectionnelle `Attribute 1, 2, 3 value(s)`.
5. **Poids Strictement Optionnel** : Aucune fourchette min/max par catégorie n'est imposée. Omettre `weight` / `weight_kg` si non publié ; `Attribute 4` est désactivé par défaut (`Attribute 5` retiré des defaults).

### ✍️ Phase A : Rédaction Unitaire 3 Personas & Formule Éditoriale Adaptative
Rédiger le JSON parent **modèle par modèle (unitairement)** avec `"template_version": "4.4"` :
1. **Persona 1 (Copywriter Factualité Dynamique)** : Zéro hyperbole (FR/EN), ton calibré par gamme, `intro_paragraph` 100% produit (sans argumentaire commercial boutique).
2. **Persona 2 (Expert SEO AIOSEO — Formule Adaptative)** :
   - Ratios invariants : **0% de phrases > 20 mots** (viser 12–18 mots) et **31%–49% de mots de transition** (`target_transitions = round(0.365 * target_sentences)`).
   - Presets pré-calibrés (mots éditoriaux hors tableau technique) :
     - `compact` : `300–450` mots (`2 H2 × 2 §` ou `3 H2 × 1 §`, ~`10/27`)
     - `standard` *(défaut)* : `450–650` mots (`3 H2 × 2 §`, `15/41`)
     - `longform` : `700–1000` mots (`4–5 H2 × 2 §`, ~`22/60`)
     - `custom` : `[min..max]` demandé (`2–6 H2 × 1–3 §`)
   - Enregistrer impérativement la formule choisie dans `generation_metadata.editorial_formula`.
   - Titres Standard B (aucun titre générique *« Fiche Technique »*) + **10 à 14 tags enrichis** dans `woocommerce_csv.Tags`.
3. **Persona 3 (Intégrateur V4.4)** :
   - `full_specs` (ou `full_specs_table`) **dans `long_description`** avant tout `cta` optionnel.
   - `experience_box.items` : exactement 4 items ; `short_description.features` : 3–4 items.
   - 3 liens sources neutres `http(s)` uniquement (zéro domaine tiers/comparateur).
   - Attributs WooCommerce simplifiés : Attr 1 = Couleur/Color, Attr 2 = Stockage/Storage *(opt.)*, Attr 3 = RAM *(opt.)*. `Attribute 4` est désactivé par défaut (`--enable-extra-attributes` sur demande explicite) ; `Attribute 5` est retiré des defaults.

### 🔍 Phase B & C : Pipeline Unifié 6 Gates (QA Parent → HTML Thématisé → CSV Parent-Enfant → QA HTML Sécurité)
Exécuter la commande unique :
```bash
python scripts/run_pipeline.py \
  --input "product-data/[marque]" \
  --outdir "products/[marque]/compiled" \
  --output-csv "products/[marque]/woocommerce-import-[marque].csv" \
  --lang auto \
  --store-name "My-eStore" \
  --taxonomy-csv "Categories_produits_du_store.csv"
```
Options : `--theme <theme>`, `--accent-color "#RRGGBB"`, `--default-stock "10"`, `--enable-extra-attributes` / `--disable-extra-attributes`, `--with-cta --store-url "https://my-estore.com/boutiques-officielles/" --cta-label "Nos Boutiques Officielles"`, `--strict-data`.

*(Appels individuels disponibles si besoin de déboguer un gate précis : `audit_json_structure.py`, `validate_product_data.py`, `audit_batch_aioseo.py`, `copywriting_remediation.py`, `compile_woocommerce_csv.py`, `build_product_pack.py`, `validate_html_template.py`.)*

---

## 📁 Gabarits JSON & Ressources (`Templates/`)

| Typologie de Produit | Fichier Gabarit JSON V4.4 |
| :--- | :--- |
| **Exemple Certifié 100% PASS** | [example-product.json](../../Templates/example-product.json) |
| **Studio Aperçu Thèmes (Hors-Ligne)** | [theme-preview.html](../../Templates/theme-preview.html) |
| **Smartphone / Tablette** | [Template_Pack_v3_smartphone.json](../../Templates/Template_Pack_v3_smartphone.json) |
| **PC Portable (Laptop)** | [Template_Pack_v3_pc_portable.json](../../Templates/Template_Pack_v3_pc_portable.json) |
| **PC Bureau / Mini PC / AIO** | [Template_Pack_v3_pc_bureau.json](../../Templates/Template_Pack_v3_pc_bureau.json) |
| **Périphérique & Accessoire** | [Template_Pack_v3_peripherique.json](../../Templates/Template_Pack_v3_peripherique.json) |
| **Stockage Amovible / SSD** | [Template_Pack_v3_stockage.json](../../Templates/Template_Pack_v3_stockage.json) |
| **Imprimante & Scanner** | [Template_Pack_v3_imprimante.json](../../Templates/Template_Pack_v3_imprimante.json) |
| **Audio (Écouteurs, Casques, Enceintes)** | [Template_Pack_v3_audio.json](../../Templates/Template_Pack_v3_audio.json) |
| **Wearable (Montres & Bracelets)** | [Template_Pack_v3_wearable.json](../../Templates/Template_Pack_v3_wearable.json) |
| **Électroménager & Froid** | [Template_Pack_v3_appliance.json](../../Templates/Template_Pack_v3_appliance.json) |

### Skills Associés
- 🚩 **Orchestrateur** : [master-orchestrator.md](master-orchestrator.md)
- 🔍 **Règles AIOSEO** : [aioseo-verification/SKILL.md](../skills/aioseo-verification/SKILL.md)
- ✍️ **Remédiation Copywriting** : [copywriting-remediation/SKILL.md](../skills/copywriting-remediation/SKILL.md)
- ✅ **Validation Qualité** : [content-quality-validator/SKILL.md](../skills/content-quality-validator/SKILL.md)
