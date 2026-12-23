from pathlib import Path

import pytest

LETTERS = "space \\s 0\nlowercase a 1\nlowercase b 12\n"


class Tables(dict[str, str]):
    """A provider of the tables in a dict of names to texts."""

    def table(self, name: str) -> str | None:
        return self.get(name)


def test_tables_and_their_includes_come_from_the_provider():
    from louis_py import Translator

    provider = Tables({"top.ctb": "include letters.cti\n", "letters.cti": LETTERS})
    assert Translator(["top.ctb"], provider=provider).translate("ab") == "⠁⠃"


def test_display_table_comes_from_the_provider():
    from louis_py import BrailleEncoding

    provider = Tables({"top.dis": "include a.dis\n", "a.dis": "display A 1\n"})
    encoding = BrailleEncoding("top.dis", provider=provider)
    assert encoding.encoder.encode("⠁") == "A"


def test_table_the_provider_lacks_is_not_found():
    from louis_py import TableErrorKind, TableParseError, Translator

    with pytest.raises(TableParseError) as excinfo:
        Translator(["mini.ctb"], provider=Tables())
    (error,) = excinfo.value.errors
    assert error.kind is TableErrorKind.NOT_FOUND
    assert error.path == Path("mini.ctb")


def test_exception_of_the_provider_reaches_the_caller():
    from louis_py import BrailleEncoding, Translator

    class Broken:
        def table(self, name: str) -> str | None:
            raise PermissionError(name)

    with pytest.raises(PermissionError, match=r"a\.ctb"):
        Translator(["a.ctb", "b.ctb"], provider=Broken())
    with pytest.raises(PermissionError, match=r"a\.dis"):
        BrailleEncoding("a.dis", provider=Broken())


def test_provider_that_returns_no_text_raises_type_error():
    from louis_py import Translator

    class Bytes:
        def table(self, name: str) -> bytes:
            return LETTERS.encode()

    with pytest.raises(TypeError, match="bytes"):
        Translator(["a.ctb"], provider=Bytes())  # ty: ignore[no-matching-overload]


def test_search_path_and_provider_together_raise_value_error():
    from louis_py import BrailleEncoding, Translator
    from louis_py.metadata import Table

    with pytest.raises(ValueError, match="search_path and provider"):
        Translator(["a"], search_path=["."], provider=Tables())  # ty: ignore[no-matching-overload]
    with pytest.raises(ValueError, match="search_path and provider"):
        BrailleEncoding("a", search_path=["."], provider=Tables())  # ty: ignore[no-matching-overload]
    with pytest.raises(ValueError, match="search_path and provider"):
        Table("a", search_path=["."], provider=Tables())  # ty: ignore[no-matching-overload]


def test_none_counts_as_no_provider_and_no_search_path():
    from louis_py import Translator

    provider = Tables({"a.ctb": LETTERS})
    t = Translator(["a.ctb"], search_path=None, provider=provider)
    assert t.translate("a") == "⠁"
    assert Translator(["mini.ctb"], provider=None).translate("a") == "⠁"
