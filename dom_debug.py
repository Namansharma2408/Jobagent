from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

# Load dom-debug.py dynamically since it has a hyphen in the name
spec = importlib.util.spec_from_file_location("dom_debug", str(Path(__file__).parent / "dom-debug.py"))
if spec and spec.loader:
    module = importlib.util.module_from_spec(spec)
    sys.modules["dom_debug"] = module
    spec.loader.exec_module(module)
    main = module.main
