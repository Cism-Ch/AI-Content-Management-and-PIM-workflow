---
name: aioseo-verification
description: Guide technique de vérification AIOSEO TruSEO (V4.4 EN/FR). Définit la formule éditoriale adaptative (compact/standard/longform/custom), la limite stricte de 0% de phrases >20 mots, le taux de transitions 31–49% et les méta-titres Standard B.
---

# Guide de Vérification AIOSEO & Formule Éditoriale Adaptative (V4.4 — EN/FR)

Ce guide définit les standards de rédaction TruSEO d'AIOSEO appliqués aux fiches produits JSON parents (en **français** ou en **anglais**, selon la langue détectée au démarrage).

---

## 🎯 Formule Éditoriale Adaptative & Ratios Invariants (V4.4)

Le décompte de mots éditoriaux porte **strictement sur `intro_paragraph` + `sections[].paragraphs`** (hors tableau `full_specs` et hors encadré `experience_box`), afin que `audit_aioseo_sentences.py` et `validate_html_template.py` retournent un score identique au mot près.

### 1. Ratios Invariants (Non Négociables)
- **Longueur des phrases (BLOQUANT)** : **0% de phrases > 20 mots** (viser 12–18 mots par phrase, moyenne ~14 mots). Scinder toute phrase technique complexe en deux phrases claires.
- **Mots de transition (par PHRASE, BLOQUANT)** : strictement **> 30% et < 50%** (zone optimale **35%–40%**, formule cible `target_transitions = round(0.365 * target_sentences)`). Varier la position des connecteurs (début, milieu ou fin de proposition) pour éviter un style mécanique.
- **Débuts consécutifs** : Ne jamais démarrer 3 phrases consécutives par le même mot.
- **Zéro Hyperbole** : Proscription totale des superlatifs promotionnels FR et EN.

### 2. Presets Pré-Calibrés & Formule Personnalisée (`generation_metadata.editorial_formula`)

| Preset | Mots éditoriaux (hors tableau) | Structure H2 | Formule indicative (`T/N`) | Usage recommandé |
| :--- | :---: | :---: | :---: | :--- |
| **`compact`** | `300 – 450` mots | `2 H2 × 2 §` *(ou `3 H2 × 1 §`)* | ~`10/27` (`37.0%`) | Accessoires, entrée de gamme, fiches concises |
| **`standard`** *(défaut)* | `450 – 650` mots | `3 H2 × 2 §` | `15/41` (`36.6%`) | Smartphones, tablettes, électroménager |
| **`longform`** | `700 – 1000` mots | `4–5 H2 × 2 §` | ~`22/60` (`36.7%`) | Flagships, laptops, pages SEO approfondies |
| **`custom`** | `[min..max]` demandé | `2–6 H2 × 1–3 §` | `N = round(W_mid / 14)`, `T = round(0.365 * N)` | Tout cahier des charges marchand spécifique |

Déclarer la formule choisie dans `generation_metadata.editorial_formula` : les scripts `audit_json_structure.py`, `audit_aioseo_sentences.py` et `validate_html_template.py --data <parent.json>` héritent automatiquement de ces bornes exactes.

---

## 📋 Checklist TruSEO & Standard B

- [ ] **Langue (`generation_metadata.language`)** : `"fr"` ou `"en"`, détectée dès le début et utilisée partout.
- [ ] **Titres Standard B (zéro titre générique « Fiche Technique »)** :
  - `short_description.seo.meta_title` (50–60 car.) : intention d'achat locale (`Acheter [MARQUE] [MODÈLE] ([RAM]/[ROM]) à Abidjan | My-eStore` ou équivalent EN).
  - `long_description.seo.meta_title` (50–60 car.) : `[MARQUE] [MODÈLE] [ROM] : [Top Spec 1] & [Top Spec 2] | [Boutique]`.
  - `long_description.h1` : `[MARQUE] [MODÈLE] : [Top Spec 1], [Top Spec 2] et [Top Spec 3]`.
- [ ] **Meta Description** : 155–160 caractères, bénéfices mesurables et appel à l'action sobre.
- [ ] **Introduction (`intro_paragraph`)** : 60–100 mots max, 100% produit (zéro mention commerciale boutique).
- [ ] **Paragraphes H2** : 60–95 mots chacun (4–6 phrases courtes).
- [ ] **Short Description** : `<p><strong>...</strong></p>`, teaser `<p>`, liste `<ul>` de 3–4 `<li><strong>...</strong> ...</li>`, conclusion `<p><em>...</em></p>`, aucun `<div>` ni CSS inline.
- [ ] **Mots-clés** : `focus_keyword` + 5–10 `lsi_keywords` en commentaires HTML SEO.

---

## 🔝 Mots de Transition Reconnus

- **FR** : *de plus, en outre, par ailleurs, également, ainsi que, cependant, toutefois, néanmoins, en revanche, pourtant, alors que, bien que, malgré, en effet, car, puisque, parce que, grâce à, c'est pourquoi, de ce fait, par conséquent, ainsi, dès lors, donc, d'abord, ensuite, enfin, puis, parallèlement, par exemple, notamment, en particulier, autrement dit, d'ailleurs, en complément.*
- **EN** : *furthermore, moreover, in addition, additionally, besides, also, as well as, however, nevertheless, nonetheless, conversely, although, whereas, while, despite, yet, instead, therefore, consequently, thus, hence, as a result, because, since, due to, thanks to, first, second, next, then, finally, meanwhile, for example, for instance, specifically, notably, in particular, indeed, overall.*

---

## 🛠️ Scripts de Validation Officiels

```bash
# Audit unitaire EN/FR (lit generation_metadata.language & editorial_formula automatiquement)
python scripts/tools/data_processing/audit_aioseo_sentences.py "product-data/[marque]/[slug].json" --lang auto

# Audit batch d'un dossier complet
python scripts/tools/data_processing/audit_batch_aioseo.py --dir "product-data/[marque]" --lang auto
```
