#!/usr/bin/env bash
# split_aromir_wsl.sh <networks|molecules|read> [validation|tests] — the aromir side of the frozen split's chain (TASKS 455), run in
# WSL, where aromir is installed:
#   networks            the seeds' checkpoints and records -> the folder aromir loads as unmeasured networks (probes/split_networks.py)
#   molecules <mode>    the mode's sets in aromir's layout (probes/split_molecules.py); DROP_OUTS names the drop-outs' tsv, if any.
#                       The tests are written twice (the registration, amendment 6): molecules_tests with the labels measured
#                       again below 100 cm-1, from the patch folder MEASURED names (required), and molecules_tests_as_made.
#                       The validation set is written twice as well when MEASURED_VALIDATION names its patch folder (the
#                       registration, amendment 9): molecules_validation measured, molecules_validation_as_made
#   read <mode>         the read (probes/split_read.py); `read tests` is the registered read and claims the split: once. It is
#                       judged on molecules_tests and prints the read of molecules_tests_as_made beside it. `read validation`
#                       does the same when MEASURED_VALIDATION is set, and claims nothing
# Every tool refuses a folder or record that exists, so a step is not repeated by accident. aromir is the checkout AROMIR_SRC
# points at (a git checkout: the read names its commit), under the Python of AROMIR_PYTHON. The plan folder is the one this
# script lies in, so a chain in a worktree reads that worktree's checkpoints. The variables below are read inside WSL: one
# set in a Windows shell does not cross `wsl -e` (unless WSLENV names it), and the default is used without a word.
set -euo pipefail
[ $# -ge 1 ] || { echo "usage: split_aromir_wsl.sh <networks|molecules|read> [validation|tests]"; exit 2; }
WHAT=$1
MODE=${2:-}
PW=$(cd "$(dirname "$0")/.." && pwd)
SRC=${AROMIR_SRC:-/mnt/c/Users/thebr/Documents/aromir-anharm/src}
PY=${AROMIR_PYTHON:-$HOME/aromir_dev/bin/python}
M05=$PW/modules/05_support_predictor
SPLIT=${SPLIT_DIR:-$M05/corpus/split_2026-12-20}
OUT=${SPLIT_OUT:-$M05/out/split_2026-12-20}
STEM=${SPLIT_STEM:-E7_rungC_split1220}
VERSION=${NETWORK_VERSION:-1.9}
SEEDS=${SPLIT_SEEDS:-0 1 2}
export PYTHONPATH=$SRC PYTHONUNBUFFERED=1 PYTHONUTF8=1 OMP_NUM_THREADS=${THREADS:-2}
say() { echo "=== (SPLIT) $* $(date '+%F %T')"; }
trap 'say "STOPPED: $WHAT ${MODE:-} ended with exit $?"' ERR      # a refusal of a step is one line a watch can match

case "$WHAT" in
  networks)
    PAIRS=()
    for s in $SEEDS; do
      # one checkpoint per seed: the trainer names it with the size of the pool it trained on
      mapfile -t FOUND < <(ls "$OUT/${STEM}_seed${s}"_model_n*_seed"${s}".pt 2> /dev/null)
      [ "${#FOUND[@]}" -eq 1 ] || { say "STOPPED: ${#FOUND[@]} checkpoints of seed $s under $OUT, expected one"; exit 1; }
      PAIRS+=("${FOUND[0]}" "$OUT/${STEM}_seed${s}.json")
    done
    "$PY" "$PW/probes/split_networks.py" "$SRC" "$SPLIT" "$M05/corpus/molecules" "$OUT/networks" "$VERSION" "${PAIRS[@]}"
    ;;
  molecules)
    case "$MODE" in validation|tests) ;; *) echo "split_aromir_wsl.sh molecules: '$MODE' is not validation or tests"; exit 2 ;; esac
    if [ "$MODE" = tests ]; then
      [ -n "${MEASURED:-}" ] || { say "STOPPED: MEASURED names no patch folder; the tests are read against the measured labels"; exit 1; }
      # the folder with the measured labels first, here and for the validation set: it is the one that can be refused (a half-fetched measurement, other
      # settings), and then nothing is left behind that a second call would stop on
      "$PY" "$PW/probes/split_molecules.py" tests "$SRC" "$SPLIT" "$M05/corpus/molecules" "$OUT/molecules_tests" ${DROP_OUTS:+"$DROP_OUTS"} \
        --measured "$MEASURED"
      "$PY" "$PW/probes/split_molecules.py" tests "$SRC" "$SPLIT" "$M05/corpus/molecules" "$OUT/molecules_tests_as_made" ${DROP_OUTS:+"$DROP_OUTS"}
    elif [ -n "${MEASURED_VALIDATION:-}" ]; then
      "$PY" "$PW/probes/split_molecules.py" validation "$SRC" "$SPLIT" "$M05/corpus/molecules" "$OUT/molecules_validation" \
        ${DROP_OUTS:+"$DROP_OUTS"} --measured "$MEASURED_VALIDATION"
      "$PY" "$PW/probes/split_molecules.py" validation "$SRC" "$SPLIT" "$M05/corpus/molecules" "$OUT/molecules_validation_as_made" \
        ${DROP_OUTS:+"$DROP_OUTS"}
    else
      "$PY" "$PW/probes/split_molecules.py" "$MODE" "$SRC" "$SPLIT" "$M05/corpus/molecules" "$OUT/molecules_$MODE" ${DROP_OUTS:+"$DROP_OUTS"}
    fi
    ;;
  read)
    case "$MODE" in validation|tests) ;; *) echo "split_aromir_wsl.sh read: '$MODE' is not validation or tests"; exit 2 ;; esac
    RECORDS=()
    for s in $SEEDS; do RECORDS+=("$OUT/${STEM}_seed${s}.json"); done
    say "start: the $MODE read on $OUT/networks"
    AS_MADE=()
    # two folders for the tests, and for the validation set when MEASURED_VALIDATION is set, as at its molecules step: asked
    # for by the setting and not by what lies on disk, so a validation set written without measured labels is refused by the
    # read and not read as made under this name
    if [ "$MODE" = tests ] || [ -n "${MEASURED_VALIDATION:-}" ]; then AS_MADE=(--as-made "$OUT/molecules_${MODE}_as_made"); fi
    nice -n 10 "$PY" "$PW/probes/split_read.py" "$MODE" "$SRC" "$SPLIT" "$OUT/molecules_$MODE" "$OUT/networks" "${RECORDS[@]}" \
      ${AS_MADE[@]+"${AS_MADE[@]}"}
    say "done: $OUT/networks/split_read_$MODE.json"
    ;;
  *)
    echo "split_aromir_wsl.sh: '$WHAT' is not networks, molecules or read"; exit 2 ;;
esac
