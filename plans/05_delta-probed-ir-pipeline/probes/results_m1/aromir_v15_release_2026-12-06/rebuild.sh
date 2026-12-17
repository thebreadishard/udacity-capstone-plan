#!/bin/bash
# v1.5's aromir folders from scratch, after the review of bundle-v1.5: the training records (cation test with its recipe
# version), the errors (evaluate.sh), release.json bound in format 1 so the folder loads, invariance.json measured on this
# folder with aromir's script at the branch's clean commit, then release.json bound in format 2 (invariance.json included).
# Run from this folder in WSL: bash rebuild.sh <plan folder in WSL> <aromir checkout>
set -euo pipefail
PLAN=$1
AROMIR_TREE=$2
SRC=$AROMIR_TREE/src
PY=~/aromir_dev/bin/python
export PYTHONPATH=$SRC OMP_NUM_THREADS=2 PYTHONUNBUFFERED=1
"$PY" check_aromir_path.py "$SRC"
echo "rebuild start $(date -Is)"
rm -rf measurement release named holdouts holdouts_a10 holdouts.json measured.json a10_measured.json evaluation.json evaluation_capstone.json product_error.json product_error.txt invariance.json
"$PY" make_folders.py "$PLAN" . > make_folders.log 2>&1
tail -3 make_folders.log
"$PY" check_canonical.py release | tee check_canonical.log
bash evaluate.sh "$PLAN" "$SRC" "$SRC/aromir/releases/v1.4/evaluation.json"
"$PY" bind_records.py release 1
CORPUS=$PLAN/modules/05_support_predictor/corpus
# measured on a copy named as the package names the folder: the record's source names the folder
mkdir named && cp -r release named/v1.5
(cd "$AROMIR_TREE" && "$PY" scripts/measure_invariance.py "$CORPUS/molecules" "$CORPUS/manifest.csv" \
  "$OLDPWD/invariance.json" --release "$OLDPWD/named/v1.5") | tee measure_invariance.log
rm -rf named
cp invariance.json release/invariance.json
"$PY" bind_records.py release 2 | tee bind_records.log
echo "rebuild end $(date -Is)"
