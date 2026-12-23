from importlib.metadata import requires

from louis_py import LOUIS_RS_VERSION


def test_tables_extra_pins_the_louis_rs_version():
    pins = [r for r in requires("louis-py") or [] if r.startswith("louis-tables")]
    assert pins == [f"louis-tables=={LOUIS_RS_VERSION} ; extra == 'tables'"]
