import pickle
from pathlib import Path

import pytest


@pytest.fixture
def tables(tmp_path):
    """A directory of three tables that carry language and grade metadata."""

    (tmp_path / "b.utb").write_text("#+language: de\n#+grade: 2\n")
    (tmp_path / "a.utb").write_text("#+language: de\n#+grade: 2\n")
    (tmp_path / "c.utb").write_text("#+language: de\n#+grade: 1\n")
    return tmp_path


def test_index_finds_the_tables_carrying_every_pair_sorted(tables):
    from louis_py.metadata import Index, Query

    index = Index(search_path=[tables])
    expected = [tables / "a.utb", tables / "b.utb"]
    assert index.find(Query.parse("language:de grade:2")) == expected
    assert index.find("language:de grade:2") == expected
    assert index.find({"language": "de", "grade": "2"}.items()) == expected
    assert index.find({"language": "de", "grade": "2"}) == expected
    assert all(isinstance(path, Path) for path in index.find("grade:2"))


def test_index_finds_nothing_for_a_pair_no_table_carries(tables):
    from louis_py.metadata import Index

    assert Index(search_path=[tables]).find("language:fr") == []


def test_find_with_a_bad_query_raises_invalid_query_error(tables):
    from louis_py.metadata import Index, InvalidQueryError

    with pytest.raises(InvalidQueryError) as excinfo:
        Index(search_path=[tables]).find("language=de")
    assert excinfo.value.pair == "language=de"


def test_index_reads_the_table_path_variable(tables, monkeypatch):
    from louis_py.metadata import Index

    monkeypatch.setenv("LOUIS_TABLE_PATH", str(tables))
    assert Index().find("grade:1") == [tables / "c.utb"]


def test_index_on_a_missing_directory_raises_metadata_io_error(tmp_path):
    from louis_py import LouisError
    from louis_py.metadata import Index, MetadataIOError

    with pytest.raises(MetadataIOError) as excinfo:
        Index(search_path=[tmp_path / "does-not-exist"])
    assert isinstance(excinfo.value, OSError)
    assert isinstance(excinfo.value, LouisError)


def test_query_parses_pairs_separated_by_whitespace():
    from louis_py.metadata import Query

    query = Query.parse("grade:2 language:de")
    assert query == Query([("grade", "2"), ("language", "de")])
    assert query == Query(
        (key, value) for key, value in [("grade", "2"), ("language", "de")]
    )
    assert query == Query({"grade": "2", "language": "de"})
    assert str(query) == "grade:2 language:de"


def test_query_pairs_is_a_mapping_or_key_value_pairs():
    from collections.abc import Iterable, Mapping

    from louis_py.metadata import QueryPairs

    assert QueryPairs == Mapping[str, str] | Iterable[tuple[str, str]]


def test_query_prints_its_pairs_sorted():
    from louis_py.metadata import Query

    assert str(Query([("language", "de"), ("grade", "2")])) == "grade:2 language:de"


def test_query_without_key_value_pair_raises_invalid_query_error():
    from louis_py import LouisError
    from louis_py.metadata import InvalidQueryError, MetadataError, Query

    with pytest.raises(InvalidQueryError) as excinfo:
        Query.parse("grade:2 language=de")

    exc = excinfo.value
    assert isinstance(exc, MetadataError)
    assert isinstance(exc, LouisError)
    assert isinstance(exc, ValueError)
    assert exc.pair == "language=de"
    assert str(exc) == '"language=de" is not a key:value pair'


def test_invalid_query_error_survives_pickling():
    from louis_py.metadata import InvalidQueryError, Query

    with pytest.raises(InvalidQueryError) as excinfo:
        Query.parse("language:")

    exc = pickle.loads(pickle.dumps(excinfo.value))
    assert type(exc) is InvalidQueryError
    assert str(exc) == str(excinfo.value)
    assert exc.pair == "language:"


GERMAN = """\
#-display-name: German braille
#+language: de
#+language: de-CH
#+grade: 2
lowercase a 1
"""


class Tables(dict[str, str]):
    """A provider of the tables in a dict of names to texts."""

    def table(self, name: str) -> str | None:
        return self.get(name)


class Overridden:
    """A provider that looks in ``folder`` before ``provider``."""

    def __init__(self, folder: Path, provider: Tables) -> None:
        self.folder = folder
        self.provider = provider

    def table(self, name: str) -> str | None:
        path = self.folder / name
        if path.is_file():
            return path.read_text(encoding="utf-8")
        return self.provider.table(name)


def test_table_gives_the_values_of_a_key():
    from louis_py.metadata import Table

    table = Table("de.ctb", provider=Tables({"de.ctb": GERMAN}))
    assert table.path == Path("de.ctb")
    assert table.values("language") == ["de", "de-CH"]
    assert table.values("Display-Name") == ["German braille"]
    assert table.values("author") == []


def test_table_matches_the_queries_find_takes():
    from louis_py.metadata import InvalidQueryError, Query, Table

    table = Table("de.ctb", provider=Tables({"de.ctb": GERMAN}))
    assert table.matches(Query.parse("language:de"))
    assert table.matches("language:de grade:2")
    assert table.matches({"grade": "2"})
    assert table.matches([("language", "de-CH")])
    assert not table.matches("language:fr")
    with pytest.raises(InvalidQueryError):
        table.matches("language=de")


def test_table_is_looked_up_on_the_search_path(tables, monkeypatch):
    from louis_py.metadata import Table

    assert Table("c.utb", search_path=[tables]).values("grade") == ["1"]
    monkeypatch.setenv("LOUIS_TABLE_PATH", str(tables))
    assert Table("c.utb").values("grade") == ["1"]


def test_missing_table_raises_table_parse_error(tables):
    from louis_py import TableErrorKind, TableParseError
    from louis_py.metadata import Table

    with pytest.raises(TableParseError) as excinfo:
        Table("missing.utb", search_path=[tables])
    assert excinfo.value.errors[0].kind is TableErrorKind.NOT_FOUND
    with pytest.raises(TableParseError) as excinfo:
        Table("missing.utb", provider=Tables())
    assert excinfo.value.errors[0].kind is TableErrorKind.NOT_FOUND


def test_table_passes_on_the_exception_of_the_provider():
    from louis_py.metadata import Table

    class Broken:
        def table(self, name: str) -> str | None:
            raise PermissionError(name)

    with pytest.raises(PermissionError):
        Table("de.ctb", provider=Broken())


def test_index_lists_the_tables_with_matched_metadata():
    from louis_py.metadata import Index, Table

    provider = Tables(
        {
            "de.ctb": GERMAN,
            "described.cti": "#-display-name: Letters\n",
            "bare.cti": "lowercase a 1\n",
        },
    )
    index = Index.from_tables(Table(name, provider=provider) for name in provider)
    assert [table.path for table in index.tables] == [Path("de.ctb")]
    assert index.tables[0].values("display-name") == ["German braille"]


def test_index_on_a_search_path_lists_its_tables(tables):
    from louis_py.metadata import Index

    paths = {table.path for table in Index(search_path=[tables]).tables}
    assert paths == {tables / "a.utb", tables / "b.utb", tables / "c.utb"}


def test_overridden_tables_win_in_the_index_and_in_translation(tmp_path):
    from louis_py import Translator
    from louis_py.metadata import Index, Table

    built_in = Tables(
        {
            "de.ctb": "#+language: de\n#+grade: 1\ninclude letters.cti\n",
            "fr.ctb": "#+language: fr\ninclude letters.cti\n",
            "letters.cti": "lowercase a 1\n",
        },
    )
    (tmp_path / "de.ctb").write_text(
        "#+language: de\n#+grade: 2\ninclude letters.cti\nlowercase b 12\n",
    )
    (tmp_path / "letters.cti").write_text("lowercase a 2\n")
    provider = Overridden(tmp_path, built_in)

    names = {*built_in, *(path.name for path in tmp_path.iterdir())}
    index = Index.from_tables(Table(name, provider=provider) for name in names)
    assert sorted(table.path for table in index.tables) == [
        Path("de.ctb"),
        Path("fr.ctb"),
    ]
    assert index.find("language:de grade:1") == []
    found = index.find("language:de grade:2")
    assert found == [Path("de.ctb")]
    assert Translator(found, provider=provider).translate("ab") == "⠂⠃"
    assert Translator(["fr.ctb"], provider=provider).translate("a") == "⠂"
