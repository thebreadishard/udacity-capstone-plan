"""Write the pin of tests/test_t_density_fast_memory.py: the CCSD(T) gradient of water and of formaldehyde through the installed
fast (T) density and lambda, from the code as it stood before TASKS 346's memory change. Run once, in WSL, with the qc05 env:
    python tests/data/make_t_density_fast_pin.py tests/data/t_density_fast_gradient_pin.json
"""
import json
import os
import sys

PLAN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(PLAN, "probes", "t_density_kernel"))
import t_density_fast as F  # noqa: E402

MOLECULES = {
    "water": "O 0 0 0.1173; H 0 0.7572 -0.4692; H 0 -0.7572 -0.4692",
    "formaldehyde": "C 0 0 -0.53; O 0 0 0.68; H 0 0.94 -1.11; H 0 -0.94 -1.11",
}


def gradient(atom: str) -> list[list[float]]:
    """The frozen-core CCSD(T)/cc-pVDZ gradient through the installed fast density and lambda, as the anchor runner computes it."""
    from pyscf import cc, gto, scf
    from pyscf.cc import ccsd_t_lambda
    from pyscf.grad import ccsd_t as ccsd_t_grad

    mol = gto.M(atom=atom, basis="cc-pvdz", symmetry=False, verbose=0)
    mf = scf.RHF(mol).run(conv_tol=1e-12)
    mycc = cc.CCSD(mf, frozen=1 if mol.natm == 3 else 2)
    mycc.conv_tol, mycc.conv_tol_normt = 1e-11, 1e-9
    eris = mycc.ao2mo()
    mycc.kernel(eris=eris)
    F.install()
    F.install_lambda()
    try:
        conv, l1, l2 = ccsd_t_lambda.kernel(mycc, eris, mycc.t1, mycc.t2, max_cycle=200, tol=1e-10)
        if not conv:
            raise RuntimeError(f"the (T) lambda did not converge for {atom}")
        return ccsd_t_grad.Gradients(mycc).kernel(mycc.t1, mycc.t2, l1, l2, eris).tolist()
    finally:
        F.uninstall()
        F.uninstall_lambda()


if __name__ == "__main__":
    import pyscf

    pin = {"pyscf": pyscf.__version__, "gradients": {name: gradient(atom) for name, atom in MOLECULES.items()}}
    with open(sys.argv[1], "w", encoding="utf-8") as handle:
        json.dump(pin, handle, indent=1)
    print("written", sys.argv[1])
