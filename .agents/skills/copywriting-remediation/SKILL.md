---
name: copywriting-remediation
description: >-
  Audits and rewrites hyperbolic copywriting (superlatives/PR exaggerations) into neutral, factual French or English across any product JSON folder (V4.4).
---

# Copywriting Remediation (V4.4 — EN & FR)

## Overview
Ce skill audite et assainit les textes rédactionnels des **JSON parents** (`product-data/`) pour garantir la stricte factualité (0 hyperbole / 0 superlatif publicitaire) en **français** comme en **anglais**.

## Script Utilitaire
[`scripts/tools/data_processing/copywriting_remediation.py`](../../../scripts/tools/data_processing/copywriting_remediation.py) (V4.4 : parcours sûr `Path.rglob`, garde mémoire `10 Mo`, écriture atomique `os.replace`, support `--fail-on-detect`).

## Commandes

1. **Détection bloquante (Gate QA 4)** :
   ```bash
   python scripts/tools/data_processing/copywriting_remediation.py detect \
     --products-dir "product-data/[marque]" \
     --output "hyperboles-[marque].md" \
     --fail-on-detect
   ```
2. **Assainissement atomique des JSON parents** (puis relecture unitaire par le Maker) :
   ```bash
   python scripts/tools/data_processing/copywriting_remediation.py rewrite \
     --products-dir "product-data/[marque]"
   ```
3. **Re-validation & Recompilation complète** :
   Relancer systématiquement [`scripts/run_pipeline.py`](../../../scripts/run_pipeline.py) après toute modification pour propager les corrections dans les fichiers HTML et le CSV WooCommerce consolidé.
