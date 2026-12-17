#!/usr/bin/env bash
set -Eeuo pipefail          # -E: the ERR trap below also names a failure inside a function (host_ssh, send)
# probes/upstream_dfmp2_grad/deploy_draft.sh <host in tools/hosts.tsv> (29 Nov 2026; TASKS 340) — from Git Bash on the laptop: puts
# our pyscf draft and the rows runner on a rented server and proves the server's build against the laptop's.
#   1. the draft's worktree in WSL (WT, default ~/pyscf-wt-dfmp2grad2) must have no uncommitted or untracked file under pyscf/
#      (draft_env.require_draft's own rule); its commits since upstream's master go into a git bundle — nothing is pushed anywhere;
#   2. refused when a process on the server works from <ROOT> (default /root/pyscf_draft): a deploy swaps the checkout and the
#      runner's files under it;
#   3. the bundle and server_build_draft.sh go to <ROOT> and the build runs there (its log: <ROOT>/setup.log; a first build takes
#      about four minutes, a second one seconds);
#   4. the runner and everything it imports go to <ROOT> under their paths in the plan, the ano-pVQZ basis file to <ROOT>/basis —
#      apart from any other copy on the server, so a lane that runs from /root/anor/probes is not touched;
#   5. the smoke: pyridine's Hessian row k=0 in cc-pVDZ by the server's checkout and by the laptop's worktree, compared by
#      compare_rows.py --one-program (the same commit's method text in both files, the rows equal to 1e-8 Eh/bohr²; two builds
#      of one commit agreed to 4.6e-12 and 1.0e-11 on 29 Nov 2026).
# Every file sent is compared by sha256 under a temp name and then moved over its target. The two smoke rows are seconds of two
# threads with 2 GB, on the server not under nice and on the laptop outside tools/runspec.py: a check of the build, not a run.
# Accepted limit: the server's conda env takes whatever versions conda-forge gives that day (the row files name the pyscf version
# and commit, not numpy's). A run then goes through tools/runspec.py with <ROOT>'s copies as its sources
# (probes/runspecs/anc2_pyscf_rows_*.json).
# Markers '=== (DD) …', a failure as '=== (DD) FAILED: …' (the work folder with the smoke's files is then kept and named), the end
# line '=== (DD) all done: draft <commit> on <host>'.
HOST=${1:?host name}
HERE=$(cd "$(dirname "$0")" && pwd)
PLAN=$(cd "$HERE/../.." && pwd)
ROOT=${ROOT:-/root/pyscf_draft}
DRAFT_ENV=${DRAFT_ENV:-/root/miniforge3/envs/pyscfdraft}
WT=${WT:-\$HOME/pyscf-wt-dfmp2grad2}                 # a WSL path; \$HOME is WSL's
WSL_PY=${WSL_PY:-\$HOME/qc215/bin/python}
BASIS_FILE=${BASIS_FILE:-probes/results_m1/ano_step_recipe_2026-11-27/basis/ano-pvqz.nwchem.txt}
SMOKE_GEOMETRY=${SMOKE_GEOMETRY:-modules/05_support_predictor/corpus/molecules/A_6e858b26e5/geometry.json}
FILES=(probes/upstream_dfmp2_grad/pyscf_rows.py probes/upstream_dfmp2_grad/draft_env.py probes/dfmp2_rows.py probes/library_log.py
       probes/wsl_capped.sh probes/e8_symmetry.py probes/cc_composite_full_check.py probes/dfmp2_swap_check.py probes/qc_common.py
       src/dpir/__init__.py src/dpir/symmetry.py modules/05_support_predictor/corpus/constants.py
       modules/05_support_predictor/corpus/vibrations.py)
WORK=
mark() { echo "=== (DD) $* $(date '+%F %T')"; }
fail() { trap - ERR; mark "FAILED: $*"; exit 1; }
finish() {   # the EXIT trap: the work folder goes after a success and stays, named, after a failure
  local rc=$?
  [ -n "$WORK" ] || return 0
  if [ "$rc" -eq 0 ]; then rm -rf "$WORK"; else echo "kept for reading: $WORK"; fi
}
trap 'fail "line $LINENO ended with status $? (the command above it; a server that does not answer shows here)"' ERR
trap finish EXIT
. "$PLAN/tools/hosts.sh"
wsl_run() { MSYS_NO_PATHCONV=1 wsl -e bash -lc "$1"; }
wsl_path() { wsl_run "wslpath -a '$1'"; }
send() {   # $1 = local file, $2 = remote path: sent under a temp name, compared by sha256, then moved over the target
  host_ssh "$HOST" "mkdir -p $(dirname "$2")"
  base64 -w0 "$1" | host_ssh "$HOST" "base64 -d > $2.incoming"
  [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$(host_ssh "$HOST" "sha256sum $2.incoming" | cut -d' ' -f1)" ] || fail "sha256 of $2 on $HOST differs from $1"
  host_ssh "$HOST" "mv $2.incoming $2"
}
for f in "${FILES[@]}" "$BASIS_FILE" "$SMOKE_GEOMETRY" probes/upstream_dfmp2_grad/server_build_draft.sh probes/upstream_dfmp2_grad/compare_rows.py; do
  [ -f "$PLAN/$f" ] || fail "missing in the plan: $f"
done
WORK=$(mktemp -d)
WORK_WSL=$(wsl_path "$(cygpath -w "$WORK")")
PLAN_WSL=$(wsl_path "$(cygpath -w "$PLAN")")

DRAFT=$(wsl_run "git -C $WT rev-parse HEAD") || fail "$WT (in WSL) is not a git worktree, or WSL does not answer"
CHANGED=$(wsl_run "git -C $WT status --porcelain -- pyscf") || fail "git status in the draft's worktree"
[ -z "$CHANGED" ] || fail "the draft's worktree has uncommitted or untracked files under pyscf/"
BASE=$(wsl_run "git -C $WT merge-base HEAD origin/master") || fail "no merge base of the draft with origin/master"
[ "$DRAFT" != "$BASE" ] || fail "no draft commit above upstream's master in the worktree"
wsl_run "git -C $WT bundle create $WORK_WSL/draft.bundle $BASE..HEAD" > /dev/null 2>&1 || fail "the bundle could not be made"
mark "draft ${DRAFT:0:12} on base ${BASE:0:12}; to $HOST:$ROOT"

# the first letter is bracketed so that this command's own line on the server does not match
BUSY=$(host_ssh "$HOST" "pgrep -f '[${ROOT:0:1}]${ROOT:1}/' > /dev/null && echo BUSY || echo IDLE")
[ "$BUSY" = IDLE ] || fail "a process on $HOST works from $ROOT — not deployed under it"

send "$WORK/draft.bundle" "$ROOT/draft.bundle"
send "$HERE/server_build_draft.sh" "$ROOT/server_build_draft.sh"
host_ssh "$HOST" "ROOT=$ROOT DRAFT_ENV=$DRAFT_ENV bash $ROOT/server_build_draft.sh $ROOT/draft.bundle $BASE $DRAFT > $ROOT/setup.log 2>&1; grep '^=== (SETUP)' $ROOT/setup.log" \
  | tee "$WORK/setup_marks.txt"
grep -q '^=== (SETUP) all done' "$WORK/setup_marks.txt" || fail "the build on $HOST did not end with its end line (see $ROOT/setup.log there)"

for f in "${FILES[@]}"; do send "$PLAN/$f" "$ROOT/$f"; done
send "$PLAN/$BASIS_FILE" "$ROOT/basis/$(basename "$BASIS_FILE")"
mark "runner and basis file on $HOST (${#FILES[@]} files, sha256 equal)"

ARGS="--basis cc-pvdz --only-row 0 --max-memory-mb 2000"
send "$PLAN/$SMOKE_GEOMETRY" "$ROOT/smoke/geometry.json"
host_ssh "$HOST" "mkdir -p $ROOT/tmp && cd $ROOT/smoke && rm -f rows.npz && PYTHONPATH=$ROOT/pyscf OMP_NUM_THREADS=2 PYSCF_TMPDIR=$ROOT/tmp $DRAFT_ENV/bin/python $ROOT/probes/upstream_dfmp2_grad/pyscf_rows.py --geometry $ROOT/smoke/geometry.json $ARGS --out $ROOT/smoke/rows.npz > smoke.log 2>&1" \
  || { host_ssh "$HOST" "tail -n 5 $ROOT/smoke/smoke.log" || true; fail "the smoke row on $HOST"; }
host_ssh "$HOST" "base64 -w0 $ROOT/smoke/rows.npz" | base64 -d > "$WORK/rows_server.npz"
[ "$(sha256sum "$WORK/rows_server.npz" | cut -d' ' -f1)" = "$(host_ssh "$HOST" "sha256sum $ROOT/smoke/rows.npz" | cut -d' ' -f1)" ] || fail "the smoke's row file came home changed"
wsl_run "PYTHONPATH=$WT OMP_NUM_THREADS=2 $WSL_PY $PLAN_WSL/probes/upstream_dfmp2_grad/pyscf_rows.py --geometry $PLAN_WSL/$SMOKE_GEOMETRY $ARGS --out $WORK_WSL/rows_laptop.npz > $WORK_WSL/laptop.log 2>&1" \
  || { tail -n 5 "$WORK/laptop.log" || true; fail "the smoke row on the laptop"; }
wsl_run "$WSL_PY $PLAN_WSL/probes/upstream_dfmp2_grad/compare_rows.py $WORK_WSL/rows_server.npz $WORK_WSL/rows_laptop.npz --one-program --out $WORK_WSL/compare.json" \
  || fail "the server's smoke row is not the laptop's"
mark "all done: draft ${DRAFT:0:12} on $HOST"
