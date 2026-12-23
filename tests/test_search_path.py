import sys
from pathlib import Path
from types import ModuleType

import pytest

TABLES = Path(__file__).parent / "tables"
INCLUDING = TABLES / "including"
BOGUS = Path(__file__).parent / "does-not-exist"


def test_search_path_replaces_table_path_variable():
    """search_path= is used instead of LOUIS_TABLE_PATH, which conftest
    points at the valid tables directory."""

    from louis_py import TableParseError, Translator

    with pytest.raises(TableParseError):
        Translator(["mini.ctb"], search_path=[str(BOGUS)])


def test_search_path_finds_table_without_table_path_variable(monkeypatch):
    from louis_py import Translator

    monkeypatch.setenv("LOUIS_TABLE_PATH", str(BOGUS))
    t = Translator(["mini.ctb"], search_path=[str(TABLES)])
    assert t.translate("abc") == "⠁⠃⠉"


def test_include_resolves_across_search_path_directories():
    from louis_py import Translator

    t = Translator(["top.ctb"], search_path=[str(INCLUDING), str(TABLES)])
    assert t.translate("a.") == "⠁⠲"


def test_include_not_found_outside_search_path():
    from louis_py import TableParseError, Translator

    with pytest.raises(TableParseError):
        Translator(["top.ctb"], search_path=[str(INCLUDING)])


def test_pathlike_tables_and_search_path_entries():
    from louis_py import Translator

    t = Translator([Path("mini.ctb")], search_path=[TABLES])
    assert t.translate("abc") == "⠁⠃⠉"


def test_absolute_table_resolves_against_unrelated_search_path():
    from louis_py import Translator

    t = Translator([str(TABLES / "mini.ctb")], search_path=[str(BOGUS)])
    assert t.translate("abc") == "⠁⠃⠉"


def louis_tables(tables):
    """A stand-in for the louis_tables module, with ``tables``, a dict of names
    to texts."""
    module = ModuleType("louis_tables")
    module.names = lambda: tuple(tables)  # ty: ignore[missing-attribute]
    module.table = tables.get  # ty: ignore[missing-attribute]
    return module


def test_louis_tables_without_table_path_variable(monkeypatch):
    from louis_py import BrailleEncoding, Translator
    from louis_py.metadata import Table

    tables = {
        "top.ctb": "#+language: de\ninclude a.cti\n",
        "a.cti": "lowercase a 1\n",
        "a.dis": "display A 1\n",
    }
    monkeypatch.delenv("LOUIS_TABLE_PATH")
    monkeypatch.setitem(sys.modules, "louis_tables", louis_tables(tables))
    assert Translator(["top.ctb"]).translate("a") == "⠁"
    assert BrailleEncoding("a.dis").encoder.encode("⠁") == "A"
    assert Table("top.ctb").values("language") == ["de"]


def test_index_of_louis_tables_without_table_path_variable(monkeypatch):
    from louis_py import Translator
    from louis_py.metadata import Index

    tables = {
        "de.ctb": "#+language: de\nlowercase a 1\n",
        "fr.ctb": "#+language: fr\n",
        "a.cti": "lowercase a 1\n",
    }
    monkeypatch.delenv("LOUIS_TABLE_PATH")
    monkeypatch.setitem(sys.modules, "louis_tables", louis_tables(tables))
    index = Index()
    assert {table.path for table in index.tables} == {Path("de.ctb"), Path("fr.ctb")}
    found = index.find("language:de")
    assert found == [Path("de.ctb")]
    assert Translator(found).translate("a") == "⠁"


def test_index_passes_on_an_exception_of_louis_tables(monkeypatch):
    from louis_py.metadata import Index

    def table(name):
        raise OSError(name)

    module = louis_tables({"de.ctb": ""})
    module.table = table
    monkeypatch.delenv("LOUIS_TABLE_PATH")
    monkeypatch.setitem(sys.modules, "louis_tables", module)
    with pytest.raises(OSError, match=r"^de\.ctb$"):
        Index()


def test_table_path_variable_before_louis_tables(monkeypatch):
    from louis_py import Translator

    monkeypatch.setitem(sys.modules, "louis_tables", louis_tables({}))
    t = Translator(["mini.ctb"])
    assert t.translate("abc") == "⠁⠃⠉"
