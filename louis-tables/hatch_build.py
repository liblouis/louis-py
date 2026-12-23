import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from hatchling.builders.config import BuilderConfig
from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class TablesHook(BuildHookInterface[BuilderConfig]):
    def initialize(self, version: str, build_data: dict[str, Any]) -> None:  # noqa: ARG002
        """Copy the tables of the louis-tables crate into the package.

        An sdist already has them.
        """
        root = Path(self.root)
        if (root / "PKG-INFO").is_file():
            return
        metadata = subprocess.run(
            ["cargo", "metadata", "--locked", "--format-version", "1"],
            cwd=root.parent,
            stdout=subprocess.PIPE,
            check=True,
        )
        packages = json.loads(metadata.stdout)["packages"]
        (manifest,) = [
            p["manifest_path"] for p in packages if p["name"] == "louis-tables"
        ]
        tables = Path(manifest).with_name("tables")
        shutil.copytree(tables, root / "src" / "louis_tables", dirs_exist_ok=True)
