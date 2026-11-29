# Documentation Technique de Référence — `AI content Management and PIM skill` (V4.4)

> **Point d'entrée du workflow** : [SKILL.md](../AGENTS.md)  
> **Exemple 100 % valide (QA PASS)** : [example-product.json](../Templates/example-product.json)  
> **Studio visuel hors-ligne** : [theme-preview.html](../Templates/theme-preview.html)  
> **Configuration persistante active** : [theme_config.json](../config/theme_config.json)

Ce manuel de référence détaille l'ensemble des capacités, règles métiers, schémas, options CLI et garanties qualité du skill **`AI content Management and PIM skill`** (`workflow-v4` (PIM WooCommerce)). Il est organisé avec des **ancres explicites** et des **liens relatifs directs** pour permettre aux agents autonomes et aux opérateurs d'accéder instantanément à n'importe quelle spécification.

---

## Sommaire & Navigation Rapide

1. [Vue d'ensemble & Livrables concrets](#vue-densemble)
2. [Index rapide par besoin agent (Carte des fichiers)](#index-rapide)
3. [Étape 0 — Onboarding, Configuration & Ordre de priorité des clés](#onboarding-configuration)
4. [Fichiers catalogue / inventaire en pièce jointe](#fichiers-catalogue)
5. [Schémas JSON, Catégories & Politique Poids / Sources](#schemas-categories)
6. [Rédaction 3 Personas & Formules AIOSEO adaptatives](#redaction-aioseo)
7. [Attributs WooCommerce, Stock par défaut & Nomenclature SKU](#attributs-stock-nomenclature)
8. [Studio de Thèmes visuels, Couleur `#RRGGBB` & CTA](#themes-visuels)
9. [Pipeline 6 Gates & Référence CLI des 10 scripts](#pipeline-cli)
10. [Sécurité intégrée & Dépannage rapide](#securite-depannage)

---

<a id="vue-densemble"></a>
## 1. Vue d'ensemble & Livrables concrets

`AI content Management and PIM skill` est un moteur autonome de production catalogue **PIM → WooCommerce** basé sur le principe **Parent-First Audit Gate** : chaque fiche produit parente (JSON) doit passer **100 % des contrôles structurels, factuels, AIOSEO et anti-hyperbole** avant toute compilation HTML ou expansion des déclinaisons dans le CSV final.

```text
Demande produit / Fichier catalogue (CSV, XLSX, JSON)
        │
        ▼
[Step 0] Détection langue (FR/EN) + Onboarding (Thème, Couleur, Stock, Nomenclature, Attributs)
        │
        ▼
[Step 1] Extraction specs vérifiées + Choix du schéma (Templates/) + paired_variants[]
        │
        ▼
[Step 2] Rédaction unitaire 3 Personas (Factuel → AIOSEO adaptatif → Intégrateur V4)
        │
        ▼
[Step 3] run_pipeline.py (6 Gates bloquantes, Python 3.9+ stdlib uniquement)
   ├─ Gate 1 : audit_json_structure.py     (Structure V4, paired_variants, clés metadata)
   ├─ Gate 2 : validate_product_data.py    (Specs obligatoires, poids optionnel, URLs sûres)
   ├─ Gate 3 : audit_batch_aioseo.py       (0 % > 20 mots, 31–49 % transitions, volume, H1)
   ├─ Gate 4 : copywriting_remediation.py  (0 hyperbole EN/FR)
   ├─ Step 5 : compile_woocommerce_csv.py  (HTML LONG + SHORT + CSV WooCommerce Parent-Enfant)
   └─ Gate 6 : validate_html_template.py   (Validation HTML, mots éditoriaux, sécurité XSS)
```

### Ce que le skill produit
- **JSON Parents certifiés** (`<WORKSPACE_DIR>/product-data/<marque>/<slug>.json`) : source de vérité structurée.
- **Descriptions HTML responsive** (`<WORKSPACE_DIR>/output/<lot>/compiled/<slug>/long-<slug>.html` + `short-<slug>.html`) : CSS inline compatible WooCommerce, tableau complet `full_specs` intégré dans le HTML long (aucun fichier `specs-*.html` séparé).
- **CSV d'import WooCommerce Parent-Enfant** (`<WORKSPACE_DIR>/output/<lot>/woocommerce-import.csv`) : 1 ligne `variable` (parent) + N lignes `variation` (enfants strictement issus de `paired_variants`), ou `simple`, avec **0 doublon de SKU**.

> **Isolation stricte `<SKILL_DIR>` vs `<WORKSPACE_DIR>`** : Ne jamais écrire `product-data/` ni `output/` à l'intérieur du dossier d'installation du skill (`<SKILL_DIR>`). Conserver également un nom de dossier technique en kebab-case sans espace (`workflow-v4` (PIM WooCommerce)) pour éviter toute erreur de guillemets en ligne de commande.

---

<a id="index-rapide"></a>
## 2. Index rapide par besoin agent (Carte des fichiers)

| Besoin / Question | Section | Fichier de référence direct |
| :--- | :--- | :--- |
| Suivre la procédure opérationnelle pas à pas | — | [SKILL.md](../AGENTS.md) |
| Voir un JSON parent complet qui passe les 6 gates | [§ 5](#schemas-categories) | [example-product.json](../Templates/example-product.json) |
| Lire ou modifier les réglages par défaut (thème, stock, nomenclature) | [§ 3](#onboarding-configuration) | [theme_config.json](../config/theme_config.json) / [theme_registry.py](../scripts/theme_registry.py) |
| Prévisualiser les 4 thèmes et tester une couleur `#RRGGBB` | [§ 8](#themes-visuels) | [theme-preview.html](../Templates/theme-preview.html) |
| Vérifier les champs obligatoires d'une catégorie produit | [§ 5](#schemas-categories) | [category_specs_map.json](./schemas/category_specs_map.json) |
| Cloner le bon squelette JSON par catégorie | [§ 5](#schemas-categories) | `Templates/Template_Pack_*.json` ([voir tableau](#tableau-schemas)) |
| Vérifier les colonnes attendues d'un CSV WooCommerce | [§ 7](#attributs-stock-nomenclature) | [Template-woocommerce-import.csv](./html/Template-woocommerce-import.csv) |
| Lancer tout le pipeline QA + HTML + CSV en 1 commande | [§ 9](#pipeline-cli) | [run_pipeline.py](../scripts/run_pipeline.py) |
| Déboguer une erreur QA spécifique | [§ 10](#securite-depannage) | [Table de dépannage](#depannage-rapide) |

---

<a id="onboarding-configuration"></a>
## 3. Étape 0 — Onboarding, Configuration & Ordre de priorité des clés

### Politique non bloquante à 4 priorités
1. **Priorité 1 — Demande explicite** : appliquer immédiatement les paramètres fournis dans le prompt ou le fichier joint.
2. **Priorité 2 — Défaut persistant confirmé** : lire [theme_config.json](../config/theme_config.json) (ou `python scripts/theme_registry.py --show`). Si `"confirmed_by_user": true`, appliquer sans redemander.
3. **Priorité 3 — Premier onboarding interactif** : si `"confirmed_by_user": false` et session interactive, partager [theme-preview.html](../Templates/theme-preview.html) et poser **un seul message concis** couvrant :
   - Thème (`editorial-slate`, `nordic-emerald`, `obsidian-amber`, `classic-orange`), couleur `#RRGGBB` optionnelle, CTA `OFF`/`ON`.
   - Stock par défaut pour la première production (**`10`** si non précisé).
   - Nomenclature SKU / nommage à suivre.
   - Fichier catalogue / inventaire optionnel en pièce jointe (CSV, XLSX, JSON…).
   - Besoin éventuel d'attributs WooCommerce supplémentaires au-delà des Attributs 1–3.
4. **Priorité 4 — Mode autonome** : si l'utilisateur demande un lot immédiat sans question, utiliser directement [theme_config.json](../config/theme_config.json).

### Clés persistantes et hiérarchie de résolution

| Clé | Valeur par défaut neutre | Hiérarchie de résolution effective | Fichiers consommateurs |
| :--- | :--- | :--- | :--- |
| `language` | Détectée (`en` fallback) | `CLI --lang` > `generation_metadata.language` > auto | [audit_aioseo_sentences.py](../scripts/tools/data_processing/audit_aioseo_sentences.py), [build_product_pack.py](../scripts/build_product_pack.py) |
| `default_theme` | `editorial-slate` | `CLI --theme` > `generation_metadata.theme` > `theme_config.json` | [theme_registry.py](../scripts/theme_registry.py), [build_product_pack.py](../scripts/build_product_pack.py) |
| `default_accent_color` | `""` *(défaut du thème)* | `CLI --accent-color` > `generation_metadata.accent_color` > `theme_config.json` | [theme_registry.py](../scripts/theme_registry.py) |
| `default_with_cta` | `false` (`OFF`) | `CLI --with-cta/--no-cta` > `generation_metadata.include_cta` > `theme_config.json` | [build_product_pack.py](../scripts/build_product_pack.py), [validate_html_template.py](../scripts/validate_html_template.py) |
| `default_stock` | `"10"` | `pv.stock` *(si explicitement renseigné, `0` inclus)* > `CLI --default-stock` > `woo.Stock` > `generation_metadata.default_stock` > `theme_config.json` > `"10"` | [compile_woocommerce_csv.py](../scripts/compile_woocommerce_csv.py), [audit_json_structure.py](../scripts/tools/product_data/audit_json_structure.py) |
| `sku_nomenclature` | `[BRAND]-[MODEL]-[SKU] / [PARENT]-[STORAGE]-[RAM]-[COLOR]` | Prompt utilisateur > `generation_metadata.sku_nomenclature` > `theme_config.json` | [audit_json_structure.py](../scripts/tools/product_data/audit_json_structure.py), [theme_registry.py](../scripts/theme_registry.py) |
| `enable_extra_attributes` | `false` (`OFF`) | `CLI --enable-extra-attributes` > `generation_metadata.enable_extra_attributes` > `theme_config.json` > `false` | [compile_woocommerce_csv.py](../scripts/compile_woocommerce_csv.py), [run_pipeline.py](../scripts/run_pipeline.py) |

> **Avant distribution du skill** : exécuter `python scripts/theme_registry.py --reset` pour remettre `confirmed_by_user` à `false` et restaurer les valeurs neutres dans [theme_config.json](../config/theme_config.json).

---

<a id="fichiers-catalogue"></a>
## 4. Fichiers catalogue / inventaire en pièce jointe

Lors d'une production (unitaire ou en lot), l'utilisateur peut fournir un **fichier CSV, XLSX ou JSON** précisant :
- Les modèles réellement disponibles en stock ;
- Les déclinaisons exactes (coloris, stockage, RAM) ;
- Les quantités en stock réelles par variante, prix unitaires, SKUs internes ou catégories boutique.

**Bonnes pratiques pour l'agent :**
1. **Un fichier nettoyé accélère fortement le traitement** : exploiter directement ses colonnes comme source de vérité pour `paired_variants[]`, `Stock`, `Regular price`, `SKU` et `Categories`, tout en appliquant intégralement les étapes 1 à 3 du workflow (vérification technique en ligne, rédaction unitaire 3 personas et passage obligatoire des 6 gates QA).
2. Si une variante du fichier ne précise pas de stock, retomber automatiquement sur `default_stock` (`"10"` par défaut).
3. Si l'utilisateur fournit également un export de ses catégories WooCommerce existantes, le passer via `--taxonomy-csv` dans [run_pipeline.py](../scripts/run_pipeline.py) pour détecter toute catégorie inexistante avant import.

---

<a id="schemas-categories"></a>
## 5. Schémas JSON, Catégories & Politique Poids / Sources

<a id="tableau-schemas"></a>
### Les 9 schémas métiers (`Templates/`)

| Catégorie produit | Schéma JSON | `template_group` | Champs `key_specifications` requis ([category_specs_map.json](./schemas/category_specs_map.json)) |
| :--- | :--- | :---: | :--- |
| Smartphone / Tablette | [Template_Pack_smartphone.json](./schemas/Template_Pack_smartphone.json) | `TECH` | `processor`, `ram_options`, `storage_options`, `screen_size`, `screen_technology`, `battery_capacity`, `os` *(+ `camera_main` pour smartphone)* |
| PC Portable | [Template_Pack_pc_portable.json](./schemas/Template_Pack_pc_portable.json) | `TECH` | `processor`, `ram_options`, `storage_options`, `screen_size`, `screen_technology`, `screen_resolution`, `os`, `battery_capacity` |
| PC Bureau / Mini PC / AIO | [Template_Pack_pc_bureau.json](./schemas/Template_Pack_pc_bureau.json) | `TECH` | `processor`, `ram_options`, `storage_options`, `os` |
| Périphérique / Accessoire | [Template_Pack_peripherique.json](./schemas/Template_Pack_peripherique.json) | `TECH` | *(aucun champ rigide — profils libres)* |
| Stockage (SSD / Disque) | [Template_Pack_stockage.json](./schemas/Template_Pack_stockage.json) | `TECH` | `storage_options` |
| Imprimante / Scanner | [Template_Pack_imprimante.json](./schemas/Template_Pack_imprimante.json) | `TECH` | `print_technology`, `print_speed`, `print_resolution` |
| Audio (Écouteurs, Casques, Enceintes) | [Template_Pack_audio.json](./schemas/Template_Pack_audio.json) | `TECH` | `battery_capacity`, `connectivity_bluetooth` |
| Wearable (Montre / Bracelet) | [Template_Pack_wearable.json](./schemas/Template_Pack_wearable.json) | `TECH` | `screen_size`, `battery_capacity`, `os`, `connectivity_bluetooth` |
| Électroménager / Froid / Clim | [Template_Pack_appliance.json](./schemas/Template_Pack_appliance.json) | `APPLIANCE` | `appliance_type`, `capacity`, `dimensions_hxwxd` *(+ `energy_class`, `cooling_system` / `programs_count` / `power_watts` selon sous-type)* |

### Politique Poids (strictement optionnel)
- **Aucune borne min/max arbitraire par catégorie** n'est imposée.
- Ne **jamais estimer ou inventer** un poids. S'il n'est pas publié par le constructeur, omettre `key_specifications.weight` / `weight_kg` (0 erreur, 0 avertissement).
- Lorsqu'un poids **net** est vérifié, l'afficher à titre informatif dans `full_specs` (y compris en multi-unités : `"11 kg (intérieur) / 28 kg (extérieur)"`), sans le confondre avec le poids colis d'expédition WooCommerce.

### Règle stricte des 3 liens sources neutres
Aucun lien sortant vers des médias/comparateurs tiers (`gsmarena.com`, `kimovil.com`, `versus.com`, `frandroid.com`, `lesnumeriques.com`, `nanoreview.net`). Toujours fournir exactement 3 URLs `http(s)` sûres :
1. **`[Marque] Official Store`** → page produit officielle du constructeur.
2. **`Recherche Générique`** *(EN : `Generic Web Search`)* → `https://www.google.com/search?q=[Marque]+[Modèle]`.
3. **`Recherche Spécialisée IA`** *(EN : `Technical Specifications Search`)* → `https://www.google.com/search?q=[Marque]+[Modèle]+specifications`.

### Mention obligatoire (`full_specs.footer.disclaimer`)
Le texte de `long_description.full_specs.footer.disclaimer` doit contenir une mention standard sur les spécifications (en français : *"Avis de non-responsabilité (Spécifications) : ..."*, ou en anglais : *"Specifications Disclaimer: ..."*). L'option `--fix-disclaimer` de [audit_json_structure.py](../scripts/tools/product_data/audit_json_structure.py) peut l'insérer automatiquement si absente.

---

<a id="redaction-aioseo"></a>
## 6. Rédaction 3 Personas & Formules AIOSEO adaptatives

1. **Persona 1 — Copywriter factuel** :
   - **0 hyperbole** (`ultime`, `révolutionnaire`, `inégalé`, `exceptionnel`, `époustouflant`, `parfait`, `magique`, `incroyable`, `extraordinaire`, `spectaculaire` et leurs équivalents anglais).
   - Ton calibré selon la gamme (*Entrée de gamme*, *Milieu de gamme*, *Flagship / Premium*).
   - `intro_paragraph` 100 % dédié aux bénéfices réels du produit (aucun argument commercial de boutique/livraison).
2. **Persona 2 — Expert AIOSEO TruSEO** :
   - **0 % de phrases > 20 mots** (cible idéale : 12 à 18 mots par phrase).
   - **Taux de mots de transition** strictement entre **31 % et 49 %** (cible idéale : ~36,5 % à 40 %).
   - **0 séquence de 3 phrases consécutives** commençant par le même mot.
   - **Titres Standard B** (interdiction des titres génériques *"Fiche Technique et Spécifications"*).
   - **10 à 14 tags WooCommerce** enrichis et dédoublonnés.
3. **Persona 3 — Intégrateur V4** :
   - `full_specs` (ou `full_specs_table`) toujours **à l'intérieur de `long_description`**, avant un éventuel bloc `cta`.
   - Exactement **4 éléments** dans `long_description.experience_box.items` et **3 à 4 éléments** dans `short_description.features`.

### Presets de formule éditoriale (`generation_metadata.editorial_formula`)

| Preset | Volume éditorial *(hors tableau specs)* | Structure H2 | Formule indicative (`T/N`) | Usage recommandé |
| :--- | :---: | :---: | :---: | :--- |
| **`compact`** | `300 – 450` mots | `2 H2 × 2 §` *(ou `3 H2 × 1 §`)* | ~`10/27` (`37,0 %`) | Accessoires, entrée de gamme, fiches courtes |
| **`standard`** *(défaut)* | `450 – 650` mots | `3 H2 × 2 §` | `15/41` (`36,6 %`) | Smartphones, tablettes, électroménager |
| **`longform`** | `700 – 1000` mots | `4–5 H2 × 2 §` | ~`22/60` (`36,7 %`) | Flagships, PC portables, produits techniques à fort SEO |
| **`custom`** | `[min..max]` défini par l'utilisateur | `2–6 H2 × 1–3 §` | `N = round(W_mid / 14)`, `T = round(0.365 * N)` | Tout cahier des charges éditorial spécifique |

> Les scripts [audit_json_structure.py](../scripts/tools/product_data/audit_json_structure.py), [audit_aioseo_sentences.py](../scripts/tools/data_processing/audit_aioseo_sentences.py) et [validate_html_template.py](../scripts/validate_html_template.py) héritent automatiquement des bornes déclarées dans `generation_metadata.editorial_formula`.

---

<a id="attributs-stock-nomenclature"></a>
## 7. Attributs WooCommerce, Stock par défaut & Nomenclature SKU

### Politique stricte des Attributs WooCommerce
- **Attributs actifs par défaut (1 à 3 uniquement)** :
  1. `Attribute 1 name` : `Couleur` *(EN : `Color`)* — obligatoire.
  2. `Attribute 2 name` : `Stockage` *(EN : `Storage`)* — optionnel pour audio, wearables, accessoires, électroménager.
  3. `Attribute 3 name` : `RAM` — optionnel pour audio, wearables, accessoires, électroménager.
- **Attribut 4 désactivé par défaut** : laissé vide (`visible: "0"`, `global: "0"`) et exclu du CSV exporté par défaut.
- **Attribut 5 supprimé des défauts** : plus généré automatiquement.
- **Attributs supplémentaires à la demande (`Attribute 4+`)** : si l'utilisateur demande explicitement des attributs additionnels (ex. `Processeur`, `Poids`, `Garantie`, `Connectivité`), renseigner `Attribute 4 name/value(s)` (et suivants) dans `woocommerce_csv` et activer `--enable-extra-attributes` (ou `generation_metadata.enable_extra_attributes: true`). Le compilateur [compile_woocommerce_csv.py](../scripts/compile_woocommerce_csv.py) ajoute alors dynamiquement les colonnes `Attribute N ...` correspondantes au CSV.

### Déclinaisons exactes (`paired_variants[]`)
- Interdiction absolue du produit cartésien aveugle (`Couleurs × Stockages × RAM`).
- Chaque entrée de `paired_variants[]` génère exactement 1 ligne `Type=variation` liée au `SKU` parent via la colonne `Parent`.
- `Attribute 1/2/3 value(s)` dans `woocommerce_csv` et `ram_options`/`storage_options` dans `key_specifications` doivent être strictement synchronisés avec `paired_variants[]`.

### Stock par défaut & Nomenclature SKU
- **Stock par défaut** : **`10`** si non précisé par l'utilisateur ni dans un fichier inventaire joint.
- **Nomenclature par défaut** :
  - SKU Parent : `[BRAND]-[MODEL]-[SKU]` (ex. `APL-IP17-A3520`)
  - SKU Variation : `[PARENT_SKU]-[STORAGE]-[RAM]-[COLOR]` (ex. `APL-IP17-A3520-256GO-8GO-NOIR`)
  - Entièrement personnalisable lors de l'étape 0 via `sku_nomenclature`.
- **Unicité garantie** : [compile_woocommerce_csv.py](../scripts/compile_woocommerce_csv.py) bloque l'export (`exit 1`) si un seul SKU en doublon est détecté sur l'ensemble du catalogue.

---

<a id="themes-visuels"></a>
## 8. Studio de Thèmes visuels, Couleur `#RRGGBB` & CTA

Définis de manière centralisée dans [theme_registry.py](../scripts/theme_registry.py) et prévisualisables sans connexion internet via [theme-preview.html](../Templates/theme-preview.html) :

| Thème | Accent par défaut | Style visuel |
| :--- | :---: | :--- |
| **`editorial-slate`** *(défaut)* | `#2563eb` | Minimaliste ardoise, grille claire 2 colonnes, bordure fine sur H2 |
| **`nordic-emerald`** | `#059669` | Carte teintée pastel dérivée de l'accent, H2 soulignés, boutons pill |
| **`obsidian-amber`** | `#d97706` | Carte sombre anthracite, H2 numérotés `01`/`02`/`03`, tableau fort contraste |
| **`classic-orange`** | `#ff4800` | En-tête vif accentué, bloc highlights sombre en liste |

- **Couleur de marque personnalisée (`--accent-color "#RRGGBB"`)** : validation stricte hex 6 caractères + calcul automatique de luminance relative W3C WCAG 2.1 (texte `#111827` ou `#ffffff` selon le contraste, assombrissement automatique sur fond clair si couleur trop vive).
- **Boutons CTA** : désactivés par défaut (`OFF`). Activables par exécution (`--with-cta --store-url "..." --cta-label "..."`) ou de manière persistante via `theme_registry.py --set-default ... --with-cta`.
- **Templates HTML sources** : [TEMPLATE_LONG.html](./html/TEMPLATE_LONG.html), [TEMPLATE_SHORT.html](./html/TEMPLATE_SHORT.html), [TEMPLATE_APPLIANCE_LONG.html](./html/TEMPLATE_APPLIANCE_LONG.html), [TEMPLATE_APPLIANCE_SHORT.html](./html/TEMPLATE_APPLIANCE_SHORT.html).

---

<a id="pipeline-cli"></a>
## 9. Pipeline 6 Gates & Référence CLI des 10 scripts

Tous les scripts fonctionnent en **Python 3.9+ standard library uniquement** (voir [requirements.txt](../scripts/requirements.txt) : zéro dépendance `pip`).

### Commande unifiée recommandée ([run_pipeline.py](../scripts/run_pipeline.py))
```bash
python scripts/run_pipeline.py \
  --input "product-data/<brand>" \
  --outdir "output/<brand>/compiled" \
  --output-csv "output/<brand>/woocommerce-import.csv" \
  --lang auto \
  --store-name "<Store Name>" \
  --theme editorial-slate \
  --accent-color "#C41E3A" \
  --default-stock "10"
```
Options facultatives clés : `--with-cta`, `--no-cta`, `--store-url`, `--cta-label`, `--enable-extra-attributes`, `--taxonomy-csv`, `--required-tags`, `--strict-data`, `--max-long-pct`.

### Catalogue complet des 10 scripts (`scripts/`)

| Script | Rôle dans le pipeline | Options principales |
| :--- | :--- | :--- |
| [run_pipeline.py](../scripts/run_pipeline.py) | Orchestrateur unique 6 Gates (s'arrête au premier échec) | `--input`, `--outdir`, `--output-csv`, `--lang`, `--theme`, `--accent-color`, `--default-stock`, `--enable-extra-attributes`, `--with-cta`/`--no-cta`, `--taxonomy-csv`, `--strict-data` |
| [theme_registry.py](../scripts/theme_registry.py) | Gestion des thèmes, contraste WCAG et persistance [theme_config.json](../config/theme_config.json) | `--show`, `--set-default`, `--accent-color`, `--with-cta`/`--no-cta`, `--default-stock`, `--nomenclature`, `--enable-extra-attributes`/`--disable-extra-attributes`, `--reset` |
| [audit_json_structure.py](../scripts/tools/product_data/audit_json_structure.py) | **Gate 1/6** — Schéma V4, `editorial_formula`, `paired_variants`, disclaimer, clés metadata | `--dir` / `--files`, `--required-tags`, `--min-sections`, `--max-sections`, `--min-paras`, `--max-paras`, `--require-cta`, `--fix-disclaimer` |
| [validate_product_data.py](../scripts/tools/product_data/validate_product_data.py) | **Gate 2/6** — Specs obligatoires par catégorie, synchro Attributs 1–3, URLs `http(s)` | `--input`, `--batch`, `--category`, `--strict`, `--json-report` |
| [audit_aioseo_sentences.py](../scripts/tools/data_processing/audit_aioseo_sentences.py) | **Gate 3/6 (unitaire)** — Phrases ≤ 20 mots, transitions 31–49 %, volume mots, hyperboles, H1 | `<target>`, `--lang auto\|en\|fr`, `--max-long-pct`, `--min-words`, `--max-words` |
| [audit_batch_aioseo.py](../scripts/tools/data_processing/audit_batch_aioseo.py) | **Gate 3/6 (lot)** — Exécute `audit_aioseo_sentences.py` sur tout un dossier | `--dir` / `--files`, `--lang`, `--max-long-pct`, `--min-words`, `--max-words` |
| [copywriting_remediation.py](../scripts/tools/data_processing/copywriting_remediation.py) | **Gate 4/6** — Détection & réécriture atomique neutre des hyperboles EN/FR | `detect --products-dir ... [--output ...] [--fail-on-detect]` / `rewrite --products-dir ...` |
| [build_product_pack.py](../scripts/build_product_pack.py) | Compilateur HTML unitaire (`short-*.html` + `long-*.html` uniquement) | `--data`, `--outdir`, `--modele`, `--store-name`, `--store-url`, `--cta-label`, `--theme`, `--accent-color`, `--with-cta`/`--no-cta` |
| [compile_woocommerce_csv.py](../scripts/compile_woocommerce_csv.py) | **Step 5/6** — Compilation HTML + CSV Parent-Enfant WooCommerce + vérif taxonomie | `--input`, `--outdir`, `--output-csv`, `--store-name`, `--theme`, `--accent-color`, `--default-stock`, `--enable-extra-attributes`, `--with-cta`/`--no-cta`, `--taxonomy-csv` |
| [validate_html_template.py](../scripts/validate_html_template.py) | **Gate 6/6** — Validation structurelle HTML, volume éditorial exact et sécurité XSS | `--product-path`, `--data`, `--preset compact\|standard\|longform`, `--min-words`, `--max-words`, `--min-sections`, `--with-cta` |

---

<a id="securite-depannage"></a>
## 10. Sécurité intégrée & Dépannage rapide

### Protections actives par défaut (Defense-in-Depth)
- **Anti-XSS HTML** : échappement systématique de tout contenu injecté + rejet des balises/vecteurs dangereux (`<script>`, `<iframe>`, `<object>`, `<embed>`, `<applet>`, `<svg>`, `<form>`, `<meta>`, `<link>`, `<base>`, `<style>`, `javascript:`, `vbscript:`, `data:text/html`, `url(javascript:...)`, `expression(...)`, handlers `on*=`, fermeture de commentaire HTML5 `--!>`) dans [build_product_pack.py](../scripts/build_product_pack.py) et [validate_html_template.py](../scripts/validate_html_template.py).
- **Anti-Injection CSV (CWE-1236)** : neutralisation des cellules non-HTML débutant par `=`, `+`, `-`, `@`, `\t`, `\r` dans [compile_woocommerce_csv.py](../scripts/compile_woocommerce_csv.py).
- **Validation stricte des URLs & Anti-concurrents** : schéma `http://` ou `https://` obligatoire avec domaine valide, sans caractères de contrôle, guillemets, backslashes (`\`) ni identifiants embarqués (`user:pass@`), et blocage des domaines tiers interdits dans Gates 1, 2, 5 et 6.
- **Anti-Path Traversal & Collisions** : assainissement strict des slugs de sortie, vérification de confinement dans `--outdir`, désambiguïsation automatique des fichiers portant le même nom dans des dossiers différents et détection insensible à la casse des doublons `sku_suffix`.
- **Protection DoS, Fail-Closed & Écritures atomiques** : plafond de lecture à **10 Mo** sur les JSON, HTML, `--data` et `--taxonomy-csv` (**1 Mo** sur `theme_config.json`), comportement *fail-closed* en Gate 4 sur fichier illisible, et écriture atomique (`tempfile` + `os.replace`) sur l'ensemble des fichiers générés (HTML, CSV, rapports et configs).

<a id="depannage-rapide"></a>
### Table de dépannage rapide (Erreurs fréquentes → Action)

| Symptôme / Message d'erreur | Gate | Cause & Correction immédiate |
| :--- | :---: | :--- |
| `Disclaimer text in 'full_specs.footer' does not include a standard specification notice` | Gate 1 | Utiliser une phrase débutant par `Avis de non-responsabilité (Spécifications) :` (FR) ou `Specifications Disclaimer:` (EN), ou lancer `audit_json_structure.py --fix-disclaimer`. |
| `Sentence length: N sentence(s) > 20 words` | Gate 3 | Scinder les phrases signalées par numéro dans `intro_paragraph` ou `sections[].paragraphs` pour rester strictement ≤ 20 mots. |
| `Transitions below 31%` ou `above 49%` | Gate 3 | Ajuster les connecteurs logiques naturels (`ainsi`, `par ailleurs`, `en outre`, `notamment`, `en revanche`, `cependant`, `donc`, `enfin`...) pour viser ~36–42 %. |
| `Editorial Words out of range` | Gate 3 / 6 | Ajuster le texte pour rester dans `[target_words_min..target_words_max]`, ou mettre à jour `generation_metadata.editorial_formula` (`compact` / `standard` / `longform` / `custom`). |
| `Hyperbole detected` | Gate 3 / 4 | Remplacer l'adjectif subjectif par un fait mesurable (ou exécuter `copywriting_remediation.py rewrite --products-dir "..."` puis relire). |
| `Duplicate SKUs detected in export` | Step 5 | Vérifier `woocommerce_csv.SKU` et `paired_variants[].sku_suffix` pour garantir un SKU unique sur chaque parent et chaque variation. |
| `Attribute 4` n'apparaît pas dans le CSV | Step 5 | Comportement normal (`Attribute 4` est désactivé par défaut). Passer `--enable-extra-attributes` (ou activer dans `theme_config.json` / `generation_metadata`) si demandé par l'utilisateur. |
