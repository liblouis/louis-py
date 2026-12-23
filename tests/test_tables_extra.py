import tomllib
from importlib.metadata import requires
from pathlib import Path

CARGO_LOCK = Path(__file__).parents[1] / "Cargo.lock"


def test_tables_extra_pins_the_version_of_the_crate():
    packages = tomllib.loads(CARGO_LOCK.read_text(encoding="utf-8"))["package"]
    versions = [p["version"] for p in packages if p["name"] == "louis-tables"]
    pins = [r for r in requires("louis-py") or [] if r.startswith("louis-tables")]
    assert pins == [f"louis-tables=={v} ; extra == 'tables'" for v in versions]
