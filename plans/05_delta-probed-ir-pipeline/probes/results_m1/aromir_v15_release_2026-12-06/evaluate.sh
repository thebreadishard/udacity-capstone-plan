#!/bin/bash
# v1.5's errors with aromir's own code (decision 66): the capstone form of the record, the hold-outs in aromir's layout,
# `aromir evaluate` on the measurement networks (the two hold-outs, and set 'a' on all ten), then the record aromir ships,
# checked against the capstone form and product_error.py. aromir is main's code in the worktree named below.
# Run from this folder in WSL: bash evaluate.sh <plan folder in WSL> <aromir src folder> <aromir's v1.4 evaluation.json>
set -euo pipefail
PLAN=$1
SRC=$2
V14=$3
PY=~/aromir_dev/bin/python
AROMIR=~/aromir_dev/bin/aromir
export PYTHONPATH=$SRC OMP_NUM_THREADS=2 PYTHONUNBUFFERED=1
"$PY" check_aromir_path.py "$SRC"
echo "start $(date -Is)"
"$PY" make_evaluation_record.py capstone "$PLAN" "$V14" measurement/evaluation.json
cp measurement/evaluation.json evaluation_capstone.json
rm -rf holdouts holdouts_a10
"$PY" ../aromir_audit_fixes_2026-11-16/holdouts_for_aromir.py "$PLAN" v14/eval_winner_seed0.json holdouts a8=a b=b
"$PY" ../aromir_audit_fixes_2026-11-16/holdouts_for_aromir.py "$PLAN" v14/eval_winner_seed0.json holdouts_a10 a=a
nice -n 10 "$AROMIR" evaluate holdouts --release measurement --out measured.json
nice -n 10 "$AROMIR" evaluate holdouts_a10 --release measurement --out a10_measured.json
nice -n 10 "$PY" product_error.py "$PLAN" product_error.json measurement > product_error.txt
"$PY" make_evaluation_record.py aromir measured.json evaluation_capstone.json product_error.json a10_measured.json evaluation.json
cp evaluation.json measurement/evaluation.json
cp evaluation.json release/evaluation.json
cp measured.json release/measured.json
cp measured.json measurement/measured.json
echo "end $(date -Is)"
