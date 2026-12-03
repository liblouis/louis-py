# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Copy the tables liblouis installs, without the hyphenation dictionaries."""

import argparse
import re
import shutil
import subprocess
from fnmatch import fnmatchcase
from pathlib import Path


def table_files(makefile: Path) -> list[str]:
    """Return the names in the ``table_files`` variable of ``makefile``."""
    text = makefile.read_text(encoding="utf-8")
    match = re.search(r"^table_files\s*=((?:.*\\\n)*.*)$", text, re.MULTILINE)
    if match is None:
        raise SystemExit(f"{makefile}: no table_files")
    return match.group(1).replace("\\\n", " ").split()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tables", type=Path, help="the tables folder of liblouis")
    parser.add_argument("dest", type=Path, help="the folder to copy into")
    args = parser.parse_args()
    tables = args.tables
    for name in table_files(tables / "Makefile.am"):
        if fnmatchcase(name, "hyph_*.dic"):
            continue
        source = tables / name
        target = args.dest / name
        if source.is_file():
            shutil.copyfile(source, target)
        elif (tables / f"{name}.in").is_file():
            with target.open("wb") as out:
                subprocess.run(
                    ["m4", "-G", f"{name}.in"],
                    cwd=tables,
                    stdout=out,
                    check=True,
                )
        else:
            raise SystemExit(f"{name}: neither {name} nor {name}.in in {tables}")


if __name__ == "__main__":
    main()
