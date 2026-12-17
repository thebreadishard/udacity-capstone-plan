"""Refuse to go on unless `import aromir` gives the source folder named (a stale editable install would measure other code).

    python check_aromir_path.py <aromir src folder>
"""
import sys
from pathlib import Path

import aromir

if not Path(aromir.__file__).resolve().is_relative_to(Path(sys.argv[1]).resolve()):
    raise SystemExit(f"aromir is {aromir.__file__}, not from {sys.argv[1]}")
print(f"aromir from {aromir.__file__}", flush=True)
