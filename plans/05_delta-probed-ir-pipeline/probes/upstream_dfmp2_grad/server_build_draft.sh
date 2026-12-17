#!/usr/bin/env bash
set -euo pipefail
# probes/upstream_dfmp2_grad/server_build_draft.sh <bundle of base..draft> <base commit> <draft commit> (29 Nov 2026; TASKS 340) — runs
# ON a rented server, sent there by deploy_draft.sh: our pyscf draft (the DF-MP2 gradient, not in a release) as a git checkout at
# exactly the draft's commit, compiled on the server, in a conda env of its own. Upstream's history comes from
# github.com/pyscf/pyscf and only the draft's own commits from the bundle, so the commit hash is the laptop's and
# draft_env.require_draft names the same commit on both machines; the base must be an ancestor of upstream's master as the
# server fetched it, so the bundle brings the draft and nothing that only looks like upstream. The psi4 and qc05 envs and the
# running lanes stay as they are (conda's shared package cache gains files). cmake and make run with 4 threads under nice, for
# the jobs beside them; the one-time conda solve does not.
# A second run is quick: the env, the clone and the built libraries are found; the checkout and the build are verified again.
# Places: ROOT /root/pyscf_draft (the clone is ROOT/pyscf), DRAFT_ENV /root/miniforge3/envs/pyscfdraft (deploy_draft.sh passes
# both), CONDA /root/miniforge3/bin/conda.
# Markers '=== (SETUP) …', a failure as '=== (SETUP) FAILED: …', the end line '=== (SETUP) all done'.
BUNDLE=${1:?bundle}; BASE=${2:?base commit}; DRAFT=${3:?draft commit}
ROOT=${ROOT:-/root/pyscf_draft}
DRAFT_ENV=${DRAFT_ENV:-/root/miniforge3/envs/pyscfdraft}
CONDA=${CONDA:-/root/miniforge3/bin/conda}
mark() { echo "=== (SETUP) $* $(date -u '+%F %T')"; }
fail() { mark "FAILED: $*"; exit 1; }
mark "start"
[ -f "$BUNDLE" ] || fail "no bundle $BUNDLE"
if [ ! -x "$DRAFT_ENV/bin/python" ]; then
  "$CONDA" create -y -q -p "$DRAFT_ENV" -c conda-forge python=3.12 cmake make c-compiler cxx-compiler openblas "numpy>=2" scipy h5py \
    || fail "the conda env could not be made"
fi
mark "env ready: $("$DRAFT_ENV/bin/python" --version)"
mkdir -p "$ROOT"
if [ ! -d "$ROOT/pyscf/.git" ]; then
  git clone -q https://github.com/pyscf/pyscf.git "$ROOT/pyscf" || fail "upstream could not be cloned"
fi
cd "$ROOT/pyscf"
git merge-base --is-ancestor "$BASE" origin/master 2> /dev/null || git fetch -q origin || fail "upstream could not be fetched"
git merge-base --is-ancestor "$BASE" origin/master 2> /dev/null || fail "the base commit $BASE is not on upstream's master"
git cat-file -e "$DRAFT^{commit}" 2> /dev/null || git fetch -q "$BUNDLE" || fail "the bundle could not be read"
git checkout -q --detach "$DRAFT" || fail "the draft's commit could not be checked out"
[ "$(git rev-parse HEAD)" = "$DRAFT" ] || fail "the checkout is at $(git rev-parse HEAD), not at the draft's full commit $DRAFT"
mark "checkout at $(git rev-parse --short HEAD)"
export PATH="$DRAFT_ENV/bin:$PATH" CMAKE_PREFIX_PATH="$DRAFT_ENV"
mkdir -p pyscf/lib/build
cd pyscf/lib/build
nice -n 10 cmake .. -DCMAKE_BUILD_TYPE=Release -DBLA_VENDOR=OpenBLAS > cmake.log 2>&1 || { tail -n 30 cmake.log; fail "cmake (see pyscf/lib/build/cmake.log)"; }
nice -n 10 make -j4 > make.log 2>&1 || { tail -n 40 make.log; fail "make (see pyscf/lib/build/make.log)"; }
cd "$ROOT/pyscf"
[ -z "$(git status --porcelain -- pyscf)" ] || { git status --short -- pyscf | head; fail "the build left tracked or unignored files under pyscf/"; }
LIBS=$(find pyscf/lib -maxdepth 1 -name '*.so' | wc -l)
[ "$LIBS" -gt 0 ] || fail "no compiled library in pyscf/lib"
mark "built: $LIBS libraries"
mark "all done"
