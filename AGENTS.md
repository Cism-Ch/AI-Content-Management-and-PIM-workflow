# 🤖 Charte d'Excellence & Système Agentique PIM WooCommerce (V4.4)

Ce document constitue la **source de vérité opérationnelle et la charte d'excellence** pour l'ensemble des agents autonomes intervenant dans ce workspace e-commerce (My-eStore & catalogues génériques EN/FR).

Pour le manuel technique complet indexé (schémas, options CLI, règles attributs/stock/nomenclature, sécurité et dépannage), consulter [`Docs/REFERENCE.md`](Docs/REFERENCE.md). Pour un exemple JSON 100 % QA-PASS, consulter [`Templates/example-product.json`](Templates/example-product.json).

---

## 🗺️ 1. Architecture des Workflows Agentiques (V4.4 — Parent-First Audit Gate)

La production industrielle repose sur **5 Workflows Spécialisés** interconnectés via [/production-industrielle-v3](.agents/workflows/production-industrielle-v3.md), orchestrés par [/master-orchestrator](.agents/workflows/master-orchestrator.md) et exécutés en une commande par [`scripts/run_pipeline.py`](scripts/run_pipeline.py).

> **💡 INNOVATION ARCHITECTURALE V4.4** : Détection préalable **EN / FR**, formule éditoriale **adaptative** (`compact` / `standard` / `longform` / `custom`), moteur **4 thèmes + couleur de marque `#RRGGBB` WCAG** avec aperçu hors-ligne, **CTA désactivés par défaut**, **gestion du poids strictement optionnelle sans fourchette**, et **durcissement sécurité complet** (XSS, CSV Formula Injection, Path Traversal, URLs `http(s)`).

```
                    [VOUS] → /master-orchestrator
                                   ↓
        0. Détection Langue (EN/FR) & Choix Thème/Couleur (Templates/theme-preview.html)
                                   ↓
        1. /generate-product-data (Extraction JSON Technique Parent Certifié)
                                   ↓
        2. /production-industrielle-v3 (Rédaction 3 Personas V4.4 + Formule Adaptative)
                                   ↓
        3. scripts/run_pipeline.py (6 GATES EN UNE COMMANDE)
           ├─ Gate 1 : audit_json_structure.py     (Schéma V4.4, editorial_formula, paired_variants)
           ├─ Gate 2 : validate_product_data.py    (Specs requises, poids optionnel, URLs http(s))
           ├─ Gate 3 : audit_batch_aioseo.py       (0% >20 mots, 31-49% transitions, word count)
           ├─ Gate 4 : copywriting_remediation.py  (0 hyperbole EN/FR)
           ├─ Step 5 : compile_woocommerce_csv.py  (HTML thématisé LONG+SHORT + CSV Parent-Enfant)
           └─ Gate 6 : validate_html_template.py   (Validation HTML agnostique thème + sécurité XSS)
```

### 📚 Cartographie des Workflows Officiels

| Slash Command / Workflow          | Rôle & Persona                                                                      | Fichier Workflow Associé                                                                           |
| :-------------------------------- | :---------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------- |
| **`/master-orchestrator`**        | Chef d'Atelier V4.4 — Orchestre l'ensemble de la chaîne de production               | [.agents/workflows/master-orchestrator.md](.agents/workflows/master-orchestrator.md)               |
| **`/production-industrielle-v3`** | Master Router V4.4 — Point d'entrée de production industrielle (Tech & Appliance)   | [.agents/workflows/production-industrielle-v3.md](.agents/workflows/production-industrielle-v3.md) |
| **`/generate-product-data`**      | Agent Investigateur — Extraction & validation des données techniques certifiées     | [.agents/workflows/generate-product-data.md](.agents/workflows/generate-product-data.md)           |
| **`/audit-product-pack`**         | Agent QA Checker — Audit qualité strict des fiches JSON et exécution des tests      | [.agents/workflows/audit-product-pack.md](.agents/workflows/audit-product-pack.md)                 |
| **`/produce-appliance`**          | Maker Électroménager — Production industrielle de fiches produits Électroménager    | [.agents/workflows/produce-appliance.md](.agents/workflows/produce-appliance.md)                   |

---

## 🌐 2. Détection de Langue (EN/FR), Onboarding Complet, Thèmes & CTA Optionnels

1. **Détection Préalable EN / FR** : Avant toute rédaction, l'agent détecte automatiquement la langue de la demande (`fr` ou `en`), verrouille `generation_metadata.language` (`"fr"` ou `"en"`), et rédige 100% du pack (copywriting, H1/H2, tableau technique, SEO, attributs) dans cette langue.
2. **Onboarding Complet & Studio Hors-Ligne (`config/theme_config.json`)** :
   - 4 thèmes CSS inline WooCommerce-safe : `editorial-slate` *(défaut)*, `nordic-emerald`, `obsidian-amber`, `classic-orange`, avec couleur d'accent `#RRGGBB` WCAG via [`scripts/theme_registry.py`](scripts/theme_registry.py) et aperçu hors-ligne [`Templates/theme-preview.html`](Templates/theme-preview.html).
   - **Paramètres persistés à l'onboarding** : thème, couleur `#RRGGBB`, CTA (`OFF` par défaut), **stock par défaut** (`default_stock: "10"`), **nomenclature SKU** (`sku_nomenclature: "[BRAND]-[MODEL]-[SKU] / [PARENT]-[STORAGE]-[RAM]-[COLOR]"`), **attributs supplémentaires** (`enable_extra_attributes: false`), et détection d'un éventuel **fichier catalogue / inventaire joint** (`CSV`, `XLSX`, `JSON` — un fichier propre accélère le traitement).
   - **Politique d'onboarding 4 priorités (non bloquante)** : (1) choix explicite dans le prompt → (2) défaut confirmé dans `config/theme_config.json` → (3) premier lancement interactif : proposer `Templates/theme-preview.html` et demander en 1 message thème/couleur/CTA, stock par défaut, nomenclature, attributs supplémentaires et fichier catalogue éventuel, puis sauvegarder via `python scripts/theme_registry.py --set-default <theme> --accent-color "<#HEX>" --default-stock "<qty>"` → (4) fallback autonome silencieux (`editorial-slate`, CTA `OFF`, stock `10`, attributs 1–3).
3. **Boutons CTA désactivés par défaut** : Les boutons CTA en bas de `long-*.html` sont **désactivés par défaut** (`default_with_cta: false`). Ils s'activent uniquement à la demande via `--with-cta` (ou via `theme_registry.py --set-default ... --with-cta`).
4. **Aucun fichier `specs-*.html` séparé & Isolation stricte** : Le tableau technique est toujours embarqué dans `long-*.html`. Les fichiers générés (`product-data/`, `products/`, `output/`) doivent toujours être enregistrés dans l'espace projet actif et jamais dans `.agents/` ou `Templates/`.

---

## ⚖️ 3. Politique de Gestion du Poids (Strictement Optionnelle — Sans Fourchette)

Le poids produit est **strictement optionnel** dans l'ensemble des schémas et scripts (`category_specs_map.json`, `validate_product_data.py`, `audit_json_structure.py`, `compile_woocommerce_csv.py`), et **aucune fourchette arbitraire min/max par catégorie** n'est imposée.

**Pourquoi le poids est complexe à gérer en PIM / WooCommerce :**
1. **Poids net constructeur vs poids brut emballé** : Les fabricants publient le poids net de l'appareil seul, alors que le calcul des frais de port WooCommerce (`Weight (kg)` natif) requiert le poids brut colis (carton, chargeur, câbles, calage, palette).
2. **Variations par déclinaison et région** : Au sein d'un même modèle parent, le poids varie selon les matériaux (verre, titane, cuir végan), la batterie, le bracelet ou les accessoires inclus selon le marché.
3. **Produits multi-blocs / encombrants** : Les climatiseurs split (unité intérieure + unité extérieure), kits home-cinéma ou appareils modulaires possèdent plusieurs poids distincts non réductibles à une seule valeur scalaire.
4. **Absence de donnée officielle** : De nombreux accessoires et références locales ne publient aucun poids vérifié.

**Règle opérationnelle :**
- **Ne jamais inventer ni estimer de poids.** En l'absence de donnée vérifiée, omettre `key_specifications.weight` / `weight_kg` et laisser `Attribute 4` vide (`0` erreur, `0` warning).
- Si un poids net vérifié existe (simple ou composite, ex. `"11 kg (unité int.) / 28 kg (unité ext.)"`), l'afficher à titre informatif dans `full_specs`.
- Gérer les poids d'expédition et classes de livraison directement dans la logistique WooCommerce.

---

## 📐 4. Normes de Version & Structure JSON (Standard V4.4)

Exemple de référence certifié 100% PASS : [`Templates/example-product.json`](Templates/example-product.json).

- **Version** : `"template_version": "4.4"` (les scripts acceptent `"4.4"`, `"4.3"`, `"4.2"`, `"4.1"`, `"4.0"`, `"3.4"`).
- **Emplacement de `full_specs`** : Obligatoirement **à l'intérieur de `long_description`**, avant tout bloc `cta` optionnel.
- **Attributs WooCommerce (Simplifiés : Attributs 1–3 par défaut)** :
  - `Attribute 1 name` : `"Couleur"` (ou `"Color"`)
  - `Attribute 2 name` : `"Stockage"` (ou `"Storage"`) *(optionnel audio/wearable/appliance)*
  - `Attribute 3 name` : `"RAM"` *(optionnel audio/wearable/appliance)*
  - `Attribute 4+` : **désactivé par défaut** (`Attribute 5` retiré des exports par défaut ; tout attribut supplémentaire n'est exporté que sur demande explicite via `--enable-extra-attributes` ou `enable_extra_attributes: true` dans `config/theme_config.json` / `generation_metadata`).
- **Déclinaisons Exclusives (`paired_variants`)** : Interdiction absolue du produit cartésien aveugle. Déclarer les couples matériels exacts dans `paired_variants[]` à la racine (avec unicité `sku_suffix` insensible à la casse) et synchroniser de manière bidirectionnelle `Attribute 1, 2, 3 value(s)`.

---

## 🎭 5. Rôles des 3 Personas & Formule Éditoriale Adaptative

### ✍️ Persona 1 : Copywriter Factualité Dynamique & Usage Quotidien
1. **Zéro Hyperbole / Exagération** : Proscription stricte en FR et EN (*"ultime"*, *"révolutionnaire"*, *"inégalé"*, *"exceptionnel"*, *"revolutionary"*, *"unmatched"*, *"breathtaking"*, etc.).
2. **Ton Factuel Dynamique Calibré par Gamme** : Entrée de gamme (fiabilité, simplicité, budget), Milieu de gamme (polyvalence, équilibre), Flagship/Premium (précision, composants de pointe, durabilité).
3. **Pureté de l'Introduction (`intro_paragraph`)** : 100% centrée sur les atouts réels du produit ; aucune mention promotionnelle boutique.

### 🔍 Persona 2 : Expert SEO AIOSEO & Formule Éditoriale Adaptative

Les **ratios de lisibilité AIOSEO restent invariants**, tandis que le volume de mots s'adapte au besoin utilisateur (compté strictement sur `intro_paragraph` + `sections[].paragraphs`, hors tableau technique) :

- **Ratios Invariants** :
  - **Longueur des phrases** : **0% de phrases > 20 mots** (viser 12–18 mots, ~14 mots de moyenne).
  - **Taux de transitions** : strictement **> 30% et < 50%** (zone optimale **35%–40%**, formule `target_transitions = round(0.365 * target_sentences)`). Varier la position des connecteurs dans la phrase.
  - **Paragraphes** : `intro_paragraph` 60–100 mots ; paragraphes H2 de 60–95 mots ; jamais 3 phrases consécutives commençant par le même mot.

| Preset | Mots éditoriaux (hors tableau) | Structure H2 | Formule indicative (`T/N`) | Usage recommandé |
| :--- | :---: | :---: | :---: | :--- |
| **`compact`** | `300 – 450` mots | `2 H2 × 2 §` *(ou `3 H2 × 1 §`)* | ~`10/27` (`37.0%`) | Accessoires, entrée de gamme, fiches concises |
| **`standard`** *(défaut)* | `450 – 650` mots | `3 H2 × 2 §` | `15/41` (`36.6%`) | Smartphones, tablettes, électroménager |
| **`longform`** | `700 – 1000` mots | `4–5 H2 × 2 §` | ~`22/60` (`36.7%`) | Flagships, laptops, pages SEO approfondies |
| **`custom`** | `[min..max]` demandé | `2–6 H2 × 1–3 §` | `N = round(W_mid / 14)`, `T = round(0.365 * N)` | Tout cahier des charges marchand spécifique |

- **Déclaration Obligatoire & Ajustement à la Volée** : Déclarer la formule retenue dans `generation_metadata.editorial_formula` (héritée automatiquement par tous les scripts QA) et la mentionner dans le rapport final. En cas de demande de raccourcissement/allongement, mettre à jour `editorial_formula` et relancer `scripts/run_pipeline.py`.
- **Titres Standard B (zéro titre générique « Fiche Technique »)** :
  - `short_description.seo.meta_title` (50–60 car.) : `Acheter [MARQUE] [MODÈLE] ([RAM]/[ROM]) à Abidjan | My-eStore` *(ou équivalent EN)*
  - `long_description.seo.meta_title` (50–60 car.) : `[MARQUE] [MODÈLE] [ROM] : [Top Spec 1] & [Top Spec 2] | My-eStore`
  - `long_description.h1` : `[MARQUE] [MODÈLE] : [Top Spec 1], [Top Spec 2] et [Top Spec 3]`
- **Tags WooCommerce (`woocommerce_csv.Tags`)** : **10 à 14 tags** enrichis et dédoublonnés (Marque, Modèle, Série, Typologie/OS, Réseau, Écran, Photo, Batterie, Chipset, Points forts, ville/enseigne si applicable).

### ⚙️ Persona 3 : Intégrateur & Auditeur QA (Checker)
1. **Unicité stricte de 100% des SKUs** et synchronisation `paired_variants` ↔ `Attribute 1, 2, 3`.
2. **Validation complète par l'orchestrateur** (`scripts/run_pipeline.py`) incluant sécurité HTML (0 `<script>`, 0 `javascript:`, 0 `on*=`), neutralisation CSV Formula Injection, et 0 placeholder orphelin.

---

## 🛠️ 6. Exécution du Pipeline & Outils de Sécurité/QA (V4.4)

### Commande Unique Recommandée (6 Gates de Bout en Bout)
```bash
python scripts/run_pipeline.py \
  --input "product-data/[marque]" \
  --outdir "products/[marque]/compiled" \
  --output-csv "products/[marque]/woocommerce-import-[marque].csv" \
  --lang auto \
  --store-name "My-eStore"
```
Options utiles : `--theme editorial-slate|nordic-emerald|obsidian-amber|classic-orange`, `--accent-color "#RRGGBB"`, `--default-stock "10"`, `--enable-extra-attributes` / `--disable-extra-attributes`, `--with-cta --store-url "https://my-estore.com/boutiques-officielles/" --cta-label "Nos Boutiques Officielles"`, `--taxonomy-csv "Categories_produits_du_store.csv"`, `--strict-data`.

### Scripts Individuels (Appels Ciblés)
- **Structure JSON V4.4** : `python scripts/tools/product_data/audit_json_structure.py --dir "product-data/[marque]"`
- **Specs Factuelles & Sources sûres** : `python scripts/tools/product_data/validate_product_data.py --input "product-data/[marque]" --batch`
- **Audit AIOSEO Batch (EN/FR)** : `python scripts/tools/data_processing/audit_batch_aioseo.py --dir "product-data/[marque]"`
- **Détection / Remédiation Hyperboles** : `python scripts/tools/data_processing/copywriting_remediation.py detect --products-dir "product-data/[marque]" --fail-on-detect`
- **Compilation HTML + CSV Parent-Enfant** : `python scripts/compile_woocommerce_csv.py --input "product-data/[marque]" --outdir "products/[marque]/compiled" --output-csv "products/[marque]/woocommerce-import.csv"`
- **Validation HTML & Sécurité** : `python scripts/validate_html_template.py --product-path "products/[marque]/compiled/[slug]" --data "product-data/[marque]/[slug].json"`
- **Configuration Thème Persistante** : `python scripts/theme_registry.py --show` / `--set-default <theme> --accent-color "<#HEX>"`

### Garanties de Sécurité des Scripts Python (V4.4+)
- **Anti-XSS & HTML/CSS Injection (CWE-79)** : échappement `html.escape()` sur tous les textes/attributs, `esc_comment()` anti-évasion `-->` / `--!>`, validation regex des `column_widths`, contrôle de sécurité HTML dans `validate_html_template.py` rejetant `<script>`, `<iframe>`, `<object>`, `<embed>`, `<applet>`, `<svg>`, `<form>`, `<meta>/<link>/<base>/<style>`, `javascript:`/`vbscript:`/`data:text/html`, CSS `url()`/`expression()` et `on*=`.
- **Validation stricte des URLs (`http`/`https`)** : `urllib.parse.urlparse()` sur toutes les sources et CTA (rejet `javascript:`, `data:`, `vbscript:`, backslashes, credentials `user:pass@` et domaines comparateurs/concurrents).
- **Anti CSV Formula Injection (CWE-1236)** : neutralisation des cellules non-HTML débutant par `=`, `+`, `-`, `@`, `\t`, `\r`.
- **Anti Path Traversal & Collision de Slugs (CWE-22)** : regex stricte sur `--modele`, vérification de confinement `outdir`, désambiguïsation automatique multi-marques.
- **Zéro Command Injection (`shell=False`)** + garde `--` (CWE-78/88), limite de lecture `10 Mo` (anti-DoS), et écritures atomiques (`tempfile` + `os.replace`).

---

## 🔍 7. Règle Stricte des 3 Liens Sources Neutres & Rédaction Unitaire

1. **3 Liens Sources Neutres (`http(s)` uniquement)** : Aucun lien sortant vers des sites tiers/comparateurs (`gsmarena.com`, `kimovil.com`, `versus.com`, `frandroid.com`, `lesnumeriques.com`) dans les JSON/HTML clients. Conserver uniquement :
   - Source 1 : `"[MARQUE] Official Store"` (page constructeur officielle)
   - Source 2 : `"Recherche Générique"` / `"Generic Web Search"` (`https://www.google.com/search?q=[MARQUE]+[MODELE]`)
   - Source 3 : `"Recherche Spécialisée IA"` / `"Technical Specifications Search"` (`https://www.google.com/search?q=[MARQUE]+[MODELE]+specifications`)
2. **Interdiction du Procédural Scripté** : Rédiger les paragraphes marketing modèle par modèle (unitairement). Les scripts Python servent exclusivement à la validation QA, l'extraction technique et la compilation HTML/CSV.

---

Note opérationnelle :
- Toujours exécuter les scripts de validation du workflow V4.4 et signaler explicitement leur utilisation dans le rapport final.
- Si un script présente un bug, le signaler et le corriger avant de poursuivre le travail.
- Ne jamais compromettre la qualité pour gagner du temps et transmettre l'avancement clair entre agents.
