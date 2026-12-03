"""Peak memory of one frozen-core CCSD(T)/cc-pVDZ gradient through the fast (T) density and lambda (TASKS 346).

usage: memory_probe.py <folder holding t_density_fast.py> <out.json> [molecule]
Prints and writes the process's peak resident memory (ru_maxrss) and the gradient, so that two versions of t_density_fast can be
compared on the same molecule: the peak is the whole process's, pyscf's own arrays included.
"""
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


def main() -> int:
    folder, out, name = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "benzene")
    sys.path.insert(0, folder)
    import t_density_fast as F
    from pyscf import cc, gto, lib, scf
    from pyscf.cc import ccsd_t_lambda
    from pyscf.grad import ccsd_t as ccsd_t_grad

    atom, frozen = MOLECULES[name]
    start = time.perf_counter()
    mol = gto.M(atom=atom, basis="cc-pvdz", symmetry=False, verbose=4, max_memory=4000)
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
              "nvir": int(mycc.nmo - mycc.nocc), "peak_mb": float(peak_mb), "seconds": time.perf_counter() - start,
              "threads": int(lib.num_threads()), "gradient": gradient.tolist()}
    print(f"=== (TMEM) {name} via {F.__file__}: peak {peak_mb:.0f} MB in {record['seconds']:.0f} s", flush=True)
    partial = out + ".partial"
    with open(partial, "w", encoding="utf-8") as handle:
        json.dump(record, handle, indent=1)
    os.replace(partial, out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
