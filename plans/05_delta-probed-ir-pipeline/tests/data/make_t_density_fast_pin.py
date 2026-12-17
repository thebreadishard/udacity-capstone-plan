"""Write a pin of tests/test_t_density_fast_memory.py: the CCSD(T) gradient of water and of formaldehyde through the fast (T)
density and lambda of a named code folder, under the running pyscf. One pin per pyscf version, because two versions differ by ~5e-8
in these gradients (their CPHF solves stop at different residuals), far above the 1e-10 the pin checks.

The code folder holds the t_density_fast.py of the commit the pin is made from (TASKS 346: the commit before the memory change,
`git show <commit>:plans/05_delta-probed-ir-pipeline/probes/t_density_kernel/t_density_fast.py`) beside a built
ccsd_t_rdm_kernel.so; the record names that commit and the source's sha256, so a pin is never made from the code it checks.
Run in WSL, in the environment of the version to pin:
    python tests/data/make_t_density_fast_pin.py <code folder> <commit> tests/data/t_density_fast_gradient_pin_<pyscf version>.json
"""
import hashlib
import importlib.util
import json
import os
import sys

MOLECULES = {
    "water": "O 0 0 0.1173; H 0 0.7572 -0.4692; H 0 -0.7572 -0.4692",
    "formaldehyde": "C 0 0 -0.53; O 0 0 0.68; H 0 0.94 -1.11; H 0 -0.94 -1.11",
}


def pin_path(plan: str, version: str) -> str:
    """The pin of one pyscf version."""
    return os.path.join(plan, "tests", "data", f"t_density_fast_gradient_pin_{version}.json")


def code_of(folder: str):
    """The t_density_fast module of `folder`, refused unless its library is built there."""
    spec = importlib.util.spec_from_file_location("t_density_fast_pinned", os.path.join(folder, "t_density_fast.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not module.available():
        raise RuntimeError(f"{module.SO} is not built: the pin needs the library beside the code")
    return module


def gradient(atom: str, F) -> list[list[float]]:
    """The frozen-core CCSD(T)/cc-pVDZ gradient through F's fast density and lambda, as the anchor runner computes it."""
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


def main(argv: list[str]) -> int:
    import pyscf

    if len(argv) != 3:
        raise SystemExit("usage: make_t_density_fast_pin.py <code folder> <commit> <out.json>")
    folder, commit, out = argv
    if os.path.exists(out):
        raise SystemExit(f"{out} exists: a pin is never overwritten")
    F = code_of(folder)
    with open(F.__file__, "rb") as handle:
        source = hashlib.sha256(handle.read()).hexdigest()
    pin = {"pyscf": pyscf.__version__, "commit": commit, "source_sha256": source,
           "gradients": {name: gradient(atom, F) for name, atom in MOLECULES.items()}}
    partial = out + ".partial"
    with open(partial, "w", encoding="utf-8") as handle:
        json.dump(pin, handle, indent=1)
    os.replace(partial, out)
    print("written", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
