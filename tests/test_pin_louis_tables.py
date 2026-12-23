import subprocess
import sys
import tomllib
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "pin_louis_tables.py"

LOCK = """\
[[package]]
name = "louis-rs"
version = "1.2.4"

[[package]]
name = "louis-tables"
version = "1.2.3"
"""

PYPROJECT = """\
[project]
name = "example"
version = "1.0"

[project.optional-dependencies]
tables = [
    "louis-tables==1.0.0",
]
"""


def run_script(root):
    subprocess.run([sys.executable, SCRIPT], cwd=root, check=True)


def test_pin_gets_the_version_of_the_crate(tmp_path):
    (tmp_path / "Cargo.lock").write_text(LOCK, encoding="utf-8")
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(PYPROJECT, encoding="utf-8")
    run_script(tmp_path)
    project = tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]
    assert project["optional-dependencies"] == {"tables": ["louis-tables==1.2.3"]}


def test_right_pin_leaves_the_text_alone(tmp_path):
    (tmp_path / "Cargo.lock").write_text(LOCK, encoding="utf-8")
    pyproject = tmp_path / "pyproject.toml"
    text = PYPROJECT.replace("1.0.0", "1.2.3")
    pyproject.write_text(text, encoding="utf-8")
    run_script(tmp_path)
    assert pyproject.read_text(encoding="utf-8") == text
