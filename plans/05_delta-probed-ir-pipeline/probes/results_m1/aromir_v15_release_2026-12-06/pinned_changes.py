"""The largest band change of each stored-Hessian case of aromir's tests/test_releases_on_stored_hessians.py, per release.

    python pinned_changes.py <aromir checkout> v1.4 v1.5

Uses the test module's own `_change`, so the numbers are what its pin test compares; v1.4's must come out as the test pins them.
"""
import importlib.util
import sys
from pathlib import Path

checkout = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(checkout / "tests"))
spec = importlib.util.spec_from_file_location("stored", checkout / "tests" / "test_releases_on_stored_hessians.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
for version in sys.argv[2:]:
    changes = {case: round(module._change(version, case), 4) for case in module.LARGEST_CHANGE_CM["v1.4"]}
    print(version, changes, flush=True)
