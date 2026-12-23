# /// script
# requires-python = ">=3.11"
# ///
"""Pin louis-tables in ``pyproject.toml`` to the version of its crate.

Run this in the root of the repository.
"""

import subprocess
import tomllib
from pathlib import Path

packages = tomllib.loads(Path("Cargo.lock").read_text(encoding="utf-8"))["package"]
(version,) = [p["version"] for p in packages if p["name"] == "louis-tables"]
pin = f"louis-tables=={version}"
subprocess.run(["uv", "add", "--frozen", "--optional", "tables", pin], check=True)
