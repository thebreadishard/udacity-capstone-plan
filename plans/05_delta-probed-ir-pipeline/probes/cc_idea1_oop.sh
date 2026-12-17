#!/usr/bin/env bash
# probes/cc_idea1_oop.sh <planeframe.json> <e8 positions> <cartesian ks> <basis file> <out dir> (TASKS 328; the registration is
# GoalGathering/notes/PreRegistration_2026-11-26_CC_Idea1_ANO_Double_Zeta.md) — runs in WSL. For a planar molecule's
# symmetry-unique out-of-plane coordinates, in the basis of an NWChem-format file given by its path:
#   (1) CCSD(T) gradients at +/- 0.005 bohr through e8_cc_hessian_fd.py into <out dir>/cc_anopvdz (the anchors' settings: frozen
#       core by the element rule, explicit (T) lambda, both (T) kernels, their two-route check inline). <e8 positions> are the
#       coordinates' positions in the runner's symmetry-unique list ('2,5' for benzene's Cartesian 2 and 20), not Cartesian
#       indices; they are checked against the plane frame's unique_ks before anything is computed;
#   (2) conventional MP2 rows through cc_composite_full_check.py compute into <out dir>/mp2_rows_anopvdz.npz (<cartesian ks>, '2,20').
# The basis file's sha256 must be the one its folder's SOURCE.md records; it is written to <out dir>/basis.sha256, and a folder
# made with another file is refused. Each piece whose output exists is skipped; e8 resumes per gradient file.
# THREADS (default 8), MAXMEM_MB (default 8000). Markers '=== (IDEA1) …', a failure as '=== (IDEA1) FAILED: …', the end line
# '=== (IDEA1) all done'.
set -euo pipefail
mark() { echo "=== (IDEA1) $* $(date '+%F %T')"; }
[ "$#" = 5 ] || { mark "refusing to start: five arguments, got $#"; exit 1; }
POSITIONS=$2
KS=$3
HERE=$(cd "$(dirname "$0")" && pwd)
PY=${PY:-$HOME/qc05/bin/python}
THREADS=${THREADS:-8}
MAXMEM_MB=${MAXMEM_MB:-8000}
for needed in "$1" "$4" "$PY" "$HERE/e8_cc_hessian_fd.py" "$HERE/cc_composite_full_check.py"; do
  [ -e "$needed" ] || { mark "refusing to start: $needed missing"; exit 1; }
done
PLANEFRAME=$(realpath "$1")
BASIS=$(realpath "$4")
mkdir -p "$5" "$HOME/qc_tmp"
OUT=$(realpath "$5")

UNIQUE=$(tr -d ' \n\r' < "$PLANEFRAME" | sed -n 's/.*"unique_ks":\[\([0-9,]*\)\].*/\1/p')
IFS=, read -r -a U <<< "$UNIQUE"
IFS=, read -r -a P <<< "$POSITIONS"
IFS=, read -r -a K <<< "$KS"
[ "${#U[@]}" -gt 0 ] || { mark "refusing to start: no unique_ks in $PLANEFRAME"; exit 1; }
[ "${#P[@]}" = "${#K[@]}" ] || { mark "refusing to start: ${#P[@]} positions for ${#K[@]} coordinates"; exit 1; }
for i in "${!P[@]}"; do
  [ "${U[${P[$i]}]:-none}" = "${K[$i]}" ] || { mark "refusing to start: position ${P[$i]} of the unique list ($UNIQUE) is ${U[${P[$i]}]:-none}, not coordinate ${K[$i]}"; exit 1; }
done

SHA=$(sha256sum < "$BASIS" | cut -d' ' -f1)
SOURCE=$(dirname "$BASIS")/SOURCE.md
grep -q "^$SHA \*$(basename "$BASIS")\$" "$SOURCE" 2>/dev/null || { mark "refusing to start: $BASIS (sha256 $SHA) is not the file recorded in $SOURCE"; exit 1; }
if [ -f "$OUT/basis.sha256" ]; then
  [ "$(cut -d' ' -f1 < "$OUT/basis.sha256")" = "$SHA" ] || { mark "refusing to start: $OUT was made with another basis file"; exit 1; }
else
  if [ -n "$(ls -A "$OUT")" ]; then mark "refusing to start: $OUT holds files but no basis.sha256"; exit 1; fi
  echo "$SHA  $(basename "$BASIS")" > "$OUT/basis.sha256"
fi

export OMP_NUM_THREADS=$THREADS PYSCF_TMPDIR=$HOME/qc_tmp TMPDIR=$HOME/qc_tmp PYTHONUNBUFFERED=1
cd "$(dirname "$HERE")"
mark "start: positions $POSITIONS = Cartesian $KS, basis $BASIS (sha256 ${SHA:0:16}), $THREADS threads, max_memory $MAXMEM_MB MB, pyscf $("$PY" -c 'import pyscf; print(pyscf.__version__)')"

missing=0
for k in "${K[@]}"; do for s in p m; do [ -f "$(printf '%s/cc_anopvdz/grad_%02d_%s.npy' "$OUT" "$k" "$s")" ] || missing=1; done; done
if [ "$missing" = 0 ]; then
  mark "CCSD(T): gradients exist, skipped"
else
  if ! "$PY" -u "$HERE/e8_cc_hessian_fd.py" "$PLANEFRAME" "$OUT/cc_anopvdz" --basis "$BASIS" --step 0.005 --threads "$THREADS" \
      --max-memory "$MAXMEM_MB" --symmetry --ks "$POSITIONS" --fast-t-density --fast-t-lambda --two-route-check inline < /dev/null; then
    mark "FAILED: CCSD(T) (see $OUT/cc_anopvdz/e8_fd.log)"
    exit 1
  fi
  for k in "${K[@]}"; do for s in p m; do
    [ -f "$(printf '%s/cc_anopvdz/grad_%02d_%s.npy' "$OUT" "$k" "$s")" ] || { mark "FAILED: CCSD(T) left no gradient $k $s"; exit 1; }
  done; done
  mark "CCSD(T) done"
fi

if [ -f "$OUT/mp2_rows_anopvdz.npz" ]; then
  mark "MP2: rows exist, skipped"
else
  if ! "$PY" -u "$HERE/cc_composite_full_check.py" compute "$PLANEFRAME" "$OUT/mp2_rows_anopvdz.npz" --basis "$BASIS" --threads "$THREADS" \
      --max-memory "$MAXMEM_MB" --ks "$KS" < /dev/null; then
    mark "FAILED: MP2"
    exit 1
  fi
  mark "MP2 done"
fi
mark "all done"
