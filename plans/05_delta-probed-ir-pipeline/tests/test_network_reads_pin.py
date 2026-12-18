"""The live reads that run the ΔH networks on a molecule folder, pinned: `probes/network_invariance_check.py` (its check under every
kind of change, and the corrected frequencies) and `probes/product_error_read.py`'s `molecule_read`, on the frozen corpus's benzene
with the pin model (one network; nothing is trained). No other test runs these two scripts' network step on real inputs, so a change
of the step they share (`dpir.networks.correction`) or of their own arithmetic shows here.

`tests/data/network_reads_pin.json` was written with the code of 18 Dec 2026 before that step moved from module 08's pipeline into
`dpir.networks` (TASKS 422). Floats are compared to 1e-5 (relative, and absolute near zero): the networks run in float32, and the
B3LYP differences of a turned or relisted copy are eigensolver noise of 1e-12 cm⁻¹.

    python tests/test_network_reads_pin.py --write-golden     # after a deliberate change
"""
from __future__ import annotations

import json
import sys

import pytest

from pin_tools import DATA, PIN_CORPUS, PLAN, environment, first_difference, require_free_memory, require_frozen_corpus

sys.path.insert(0, str(PLAN / "probes"))

GOLDEN = DATA / "network_reads_pin.json"
PIN_MODEL = DATA / "rungC_cc_pin_model.pt"
BENZENE = "A_8448043181"
REL_TOL = 1e-5
DECIMALS = 6


def _rounded(values) -> list:
    return [round(float(x), DECIMALS) for x in values]


def reads(monkeypatch: pytest.MonkeyPatch) -> dict:
    """Both scripts' outputs on the pin corpus's benzene, with the pin model standing in for the registry's carried networks."""
    import network_invariance_check as N
    import product_error_read as PE

    molecules = PIN_CORPUS / "molecules"
    monkeypatch.setattr(N.P, "carried_models", lambda kind: (PIN_MODEL,))
    monkeypatch.setattr(N.P, "CORPUS", molecules)
    network, b3lyp = N.corrected_frequencies(molecules / BENZENE)
    read = PE.molecule_read(molecules / BENZENE, (PIN_MODEL,))
    return {"check": {what: N.check(BENZENE, 0, what) for what in N.WHAT},
            "corrected_frequencies": {"network": _rounded(network), "b3lyp": _rounded(b3lyp)},
            "molecule_read": {"record_family": read.record_family.tolist(), "family": read.family.tolist(),
                              "band_family": read.band_family.tolist(), "first_order": [_rounded(row) for row in read.first_order],
                              "band": _rounded(read.band), "freq": _rounded(read.freq)}}


def test_the_network_reads_give_the_pinned_numbers(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("torch")
    require_frozen_corpus()
    require_free_memory()
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    got = reads(monkeypatch)
    assert (diff := first_difference(golden["reads"], json.loads(json.dumps(got)), rel_tol=REL_TOL)) is None, diff


if __name__ == "__main__":
    if sys.argv[1:] != ["--write-golden"]:
        sys.exit(__doc__)
    with pytest.MonkeyPatch.context() as patch:
        pin = {"environment": environment(), "reads": reads(patch)}
    tmp = GOLDEN.with_name(GOLDEN.name + ".tmp")
    tmp.write_text(json.dumps(pin, indent=1, sort_keys=True), encoding="utf-8")
    tmp.replace(GOLDEN)
    print(f"pinned the network reads to {GOLDEN}")
