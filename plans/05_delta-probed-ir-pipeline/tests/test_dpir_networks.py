"""Which networks the product runs (`src/dpir/networks.py`, decision 66 of 17 Nov 2026): the carried version's release networks once their
checks record has passed for exactly those files, else its measurement networks with the reason; and the share a network was stopped on,
read from its checkpoint. On the committed registry and on made-up registries with tiny checkpoint files. Moved here from module 08's
release-networks test (TASKS 422 step 4); the admission and the certificate went with module 08."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")                  # dpir.networks imports the trainer, which imports torch

from dpir import networks as N  # noqa: E402

NK = N.NK
BENZENE = "A_8448043181"


def checkpoint(path: Path, kind: str, train_ids: tuple[str, ...] = ("A_x",)) -> Path:
    torch.save({"args": {NK.FIELD: kind} if kind == NK.RELEASE else {}, "train_ids": list(train_ids)}, path)
    return path


@pytest.fixture
def version(tmp_path, monkeypatch):
    """A carried version as a pair of two seeds each, in a folder that stands for the registry: `carried_models` answers from it.
    Returns (measurement files, release files, a function that writes the release checks record, the listing)."""
    measurement = tuple(checkpoint(tmp_path / f"V_meas_model_n19_seed{s}.pt", NK.MEASUREMENT) for s in (0, 1))
    release = tuple(checkpoint(tmp_path / f"V_rel_model_n21_seed{s}.pt", NK.RELEASE, ("A_x", BENZENE)) for s in (0, 1))
    listed = {NK.MEASUREMENT: measurement, NK.RELEASE: release}
    monkeypatch.setattr(N, "carried_models", lambda kind: listed[kind])

    def checks(passed: bool = True, **changed) -> None:
        record = {"passed": passed, "refusals": [] if passed else ["check 4 (early_stopping): 1 release seed(s) stopped by the cap"],
                  NK.RELEASE: [p.name for p in release], NK.MEASUREMENT: [p.name for p in measurement],
                  "model_sha16": {p.name: N.sha16(p) for p in (*measurement, *release)}} | changed
        (tmp_path / f"V_rel{N.RELEASE_CHECKS_SUFFIX}").write_text(json.dumps(record), encoding="utf-8")

    return measurement, release, checks, listed


def test_the_product_is_the_carried_release_networks_whose_checks_record_passed():
    """The committed registry and the tracked checks record beside the release checkpoints: the pipeline runs the carried release
    networks. The record is compared by file name everywhere and by hash only where a checkpoint is on this machine
    (`release_checks_reason` skips an absent file's hash): in CI, which has no checkpoints, this checks the names and the verdict."""
    product = N.product_networks()
    status = N.MR.read_status(N.MR.STATUS_FILE)
    assert (product.kind, product.held_back, len(product.models)) == (NK.RELEASE, None, 3)
    assert sorted(N.MR.checkpoint_key(p, N.MR.OUT) for p in product.models) == N.MR.carried_keys(status, N.NETWORK, NK.RELEASE)


def test_release_networks_are_the_product_only_after_their_checks_passed_for_these_files(version):
    measurement, release, checks, listed = version
    assert N.product_networks() == N.ProductNetworks(measurement, NK.MEASUREMENT, "no checks record V_rel_release_checks.json beside them "
                                                     "(python probes/release_checks.py makes it)")
    checks(passed=False)
    held = N.product_networks()
    assert held.kind == NK.MEASUREMENT and held.held_back == ("V_rel_release_checks.json refused them: check 4 (early_stopping): 1 release "
                                                              "seed(s) stopped by the cap")
    checks(**{NK.MEASUREMENT: ["other_model_n19_seed0.pt"]})
    assert "checked other measurement networks (other_model_n19_seed0.pt)" in N.product_networks().held_back
    checks(model_sha16={p.name: "0" * 16 for p in (*measurement, *release)})
    assert "checked other files of the same names: V_rel_model_n21_seed0.pt" in N.product_networks().held_back
    checks()
    assert N.product_networks() == N.ProductNetworks(release, NK.RELEASE, None)
    listed[NK.RELEASE] = ()                                                   # and a version without release networks: as always
    assert N.product_networks() == N.ProductNetworks(measurement, NK.MEASUREMENT, None)


def test_release_checkpoints_of_two_stems_are_not_one_version(version, tmp_path):
    _, release, _, _ = version
    other = checkpoint(tmp_path / "W_rel_model_n21_seed0.pt", NK.RELEASE)
    assert N.release_checks_reason((release[0], other), ()) == "the release checkpoints are of 2 stems (['V_rel', 'W_rel']); one version's share one"


def test_the_share_a_network_is_stopped_on_is_its_checkpoints_own(tmp_path):
    models = []
    for name, share in (("a.pt", 0.15), ("b.pt", 0.15), ("c.pt", 0.0)):
        torch.save({"args": {"inner_val": share}}, tmp_path / name)
        models.append(tmp_path / name)
    assert N.inner_validation_share(tuple(models[:2])) == 0.15
    with pytest.raises(ValueError, match="2 inner-validation shares"):
        N.inner_validation_share(tuple(models))


def test_the_networks_say_how_the_molecule_is_read(monkeypatch):
    """TASKS 388: networks trained on symmetrized molecules read symmetrized ones; a set of both kinds names no one way, and no set none."""
    records = {"plain": {}, "sym": N.RT.symmetrize_record(True)}
    monkeypatch.setattr(N.RT, "load_hybrid_model", lambda p: (None, records[Path(p).name]))
    assert N.reads_symmetrized((Path("plain"),)) is False and N.reads_symmetrized((Path("sym"),)) is True
    with pytest.raises(ValueError, match="two ways"):
        N.reads_symmetrized((Path("plain"), Path("sym")))
    with pytest.raises(ValueError, match="no networks named"):
        N.reads_symmetrized(())
