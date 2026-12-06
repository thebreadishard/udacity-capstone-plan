"""aromir's platform pin for v1.5: the release networks' ΔH for 4-cyanobiphenyl, computed in WSL (decision 66).

    python make_v15_pin.py <aromir's src folder> <v1.4 pin .npz> <v1.5 release folder> <out .npz>

The input is v1.4's pin (`tests/data/release/delta_h_biphenyl_cn_v1.4.npz`: the molecule at its B3LYP/6-31G* geometry, its
projected B3LYP Hessian and v1.4's ΔH); the output keeps the molecule and Hessian and holds v1.5's three seeds' ΔH as
`delta_h_linux` (Ubuntu in WSL). aromir's CI then checks the same ΔH on its other platforms (`tests/test_bundled_release.py`).
No quantum chemistry is run.
"""
from __future__ import annotations

import os
import platform
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from aromir import release  # aromir from the source folder named above
from aromir.molecule import Geometry


def main() -> None:
    pin, folder, out = Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
    with np.load(pin) as arrays:
        symbols, coords, hessian, v14 = arrays["symbols"], arrays["coords_bohr"], arrays["hessian"], arrays["delta_h_linux"]
    loaded = release.load(folder)
    if loaded.network_version != "1.5":
        raise SystemExit(f"{folder} is release v{loaded.network_version}, not v1.5")
    corrections = loaded.corrections(Geometry(tuple(str(s) for s in symbols), coords), hessian)
    delta = np.array(corrections.per_seed)
    tmp = out.with_name(out.name + ".tmp.npz")
    np.savez_compressed(tmp, symbols=symbols, coords_bohr=coords, hessian=hessian, delta_h_linux=delta)
    os.replace(tmp, out)
    print(f"{platform.platform()}, numpy {np.__version__}: v{loaded.network_version}, {len(delta)} seeds, largest |ΔH| "
          f"{float(np.abs(delta).max()):.4f}; largest difference to v1.4's pin {float(np.abs(delta - v14).max()):.4f}", flush=True)


if __name__ == "__main__":
    main()
