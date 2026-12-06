"""Load the release bundled in the aromir source on PYTHONPATH and print what it ships (a smoke check)."""
from aromir import release

loaded = release.load(release.bundled())
print(f"v{loaded.network_version} {loaded.release_name}: shipped {loaded.shipped is not None}, entries "
      f"{loaded.shipped.n_entries if loaded.shipped else None}, invariance {loaded.invariance is not None}", flush=True)
for family, per in loaded.evaluation.band_error_seed_mean_cm.items():
    print(family, {name: (e.rms_cm, tuple(e.interval_cm)) for name, e in per.items()}, flush=True)
