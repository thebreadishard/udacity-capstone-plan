"""Peak memory of one frozen-core CCSD(T)/cc-pVDZ gradient through the fast (T) density and lambda (TASKS 346).

usage: memory_probe.py <folder holding t_density_fast.py> <out.json> [molecule] [--max-memory MB]
Prints and writes the process's peak resident memory (ru_maxrss) and the gradient, so that two versions of t_density_fast can be
compared on the same molecule: the peak is the whole process's, pyscf's own arrays included. pyscf sizes several of its blocks
to max_memory minus the memory in use, so the peak is compared at a stated max_memory. pyscf's scratch (PYSCF_TMPDIR, else the system
temp folder) is on record, and refused on a tmpfs: there the o·v³ file the fast density writes stays in memory, counts against a
cgroup cap and is not in ru_maxrss, so the peak would read low.
"""
import argparse
import json
import os
import resource
import sys
import time

MOLECULES = {
    "benzene": ("C 0 1.3915 0; C 1.2051 0.6958 0; C 1.2051 -0.6958 0; C 0 -1.3915 0; C -1.2051 -0.6958 0; C -1.2051 0.6958 0; "
                "H 0 2.4715 0; H 2.1404 1.2358 0; H 2.1404 -1.2358 0; H 0 -2.4715 0; H -2.1404 -1.2358 0; H -2.1404 1.2358 0", 6),
    "naphthalene": ("C 0 0.7155 0; C 0 -0.7155 0; C 1.2393 1.4022 0; C -1.2393 1.4022 0; C 1.2393 -1.4022 0; "
                    "C -1.2393 -1.4022 0; C 2.4263 0.7065 0; C -2.4263 0.7065 0; C 2.4263 -0.7065 0; C -2.4263 -0.7065 0; "
                    "H 1.2372 2.4892 0; H -1.2372 2.4892 0; H 1.2372 -2.4892 0; H -1.2372 -2.4892 0; H 3.3728 1.2434 0; "
                    "H -3.3728 1.2434 0; H 3.3728 -1.2434 0; H -3.3728 -1.2434 0", 10),
}


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", help="folder holding the t_density_fast.py to measure")
    parser.add_argument("out", help="JSON record to write")
    parser.add_argument("molecule", nargs="?", default="benzene", choices=sorted(MOLECULES))
    parser.add_argument("--max-memory", type=int, default=4000, help="pyscf's max_memory in MB")
    args = parser.parse_args()
    if args.max_memory < 1:
        parser.error(f"--max-memory must be positive, not {args.max_memory}")
    return args


def filesystem_of(path: str, mounts: str = "/proc/mounts") -> str:
    """The type of the filesystem `path` lies on: the mount point in `mounts` that is its longest prefix."""
    real = os.path.realpath(path)
    best, kind = "", ""
    with open(mounts, encoding="utf-8") as handle:
        for line in handle:
            point, fs_type = line.split()[1:3]
            point = point.replace("\\040", " ")      # /proc/mounts writes a space in a mount point as \040
            inside = real == point or real.startswith(point.rstrip("/") + "/")
            if inside and len(point) > len(best):
                best, kind = point, fs_type
    if not kind:
        raise RuntimeError(f"no mount of {real} in {mounts}")
    return kind


def main() -> int:
    args = _arguments()
    folder, out, name = args.folder, args.out, args.molecule
    sys.path.insert(0, folder)
    import t_density_fast as F
    from pyscf import cc, gto, lib, scf
    if not F.available():
        raise SystemExit(f"{F.SO} is not built: run bash {os.path.join(folder, 'build.sh')} before measuring")
    scratch = lib.param.TMPDIR
    scratch_fs = filesystem_of(scratch)
    if scratch_fs == "tmpfs":
        raise SystemExit(f"pyscf's scratch {scratch} is a tmpfs: set PYSCF_TMPDIR to a folder on disk")
    from pyscf.cc import ccsd_t_lambda
    from pyscf.grad import ccsd_t as ccsd_t_grad

    atom, frozen = MOLECULES[name]
    start = time.perf_counter()
    mol = gto.M(atom=atom, basis="cc-pvdz", symmetry=False, verbose=4, max_memory=args.max_memory)
    mf = scf.RHF(mol).run(conv_tol=1e-11)
    mycc = cc.CCSD(mf, frozen=frozen)
    mycc.conv_tol, mycc.conv_tol_normt = 1e-9, 1e-7
    eris = mycc.ao2mo()
    mycc.kernel(eris=eris)
    F.install()
    F.install_lambda()
    conv, l1, l2 = ccsd_t_lambda.kernel(mycc, eris, mycc.t1, mycc.t2, max_cycle=200, tol=1e-8)
    if not conv:
        raise RuntimeError("the (T) lambda did not converge")
    gradient = ccsd_t_grad.Gradients(mycc).kernel(mycc.t1, mycc.t2, l1, l2, eris)
    peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    # pyscf returns numpy integers for a frozen CCSD's sizes, which json cannot write
    record = {"module": F.__file__, "molecule": name, "nao": int(mol.nao), "nocc_active": int(mycc.nocc),
              "nvir": int(mycc.nmo - mycc.nocc), "max_memory_mb": args.max_memory, "peak_mb": float(peak_mb),
              "seconds": time.perf_counter() - start,
              "threads": int(lib.num_threads()), "scratch": scratch, "scratch_filesystem": scratch_fs,
              "gradient": gradient.tolist()}
    print(f"=== (TMEM) {name} via {F.__file__} at max_memory {args.max_memory} MB: peak {peak_mb:.0f} MB in "
          f"{record['seconds']:.0f} s", flush=True)
    partial = out + ".partial"
    with open(partial, "w", encoding="utf-8") as handle:
        json.dump(record, handle, indent=1)
    os.replace(partial, out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
