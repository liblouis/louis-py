import os
import pathlib
from collections.abc import Iterable, Sequence
from typing import overload

from . import (
    CompileErrorKind,
    Direction,
    TableError,
    TableProvider,
    TranslationMode,
)
from .metadata import QueryPairs

class TranslationResult:
    output: str
    emphasis: tuple[tuple[str, int, int], ...] | None
    """Backward, the emphasis of ``output`` as the braille's emphasis indicators
    give it (liblouis's typeform): ``(class, start, end)`` spans, sorted by
    class and then by start, with touching spans of a class merged. The space
    that ends an emphasized word is not emphasized. Forward, where the emphasis
    comes with the input, always ``None``."""

    output_positions: tuple[int, ...]
    """``output_positions[i]`` is the index in ``output`` of the cell that the
    input character at index ``i`` translated to. One entry per input
    character."""

    input_positions: tuple[int, ...]
    """``input_positions[j]`` is the index in the input text of the character
    that ``output[j]`` came from. One entry per output cell."""

    cursor_position: int | None
    """The position of the ``cursor_position=`` argument translated into
    ``output``, or ``None`` when no cursor was passed. Equals ``len(output)``
    for a cursor past the end of the input."""

class BrailleEncoding:
    """Which characters stand for the braille cells, such as ASCII braille,
    loaded from a liblouis display table (``.dis``). One encoding can serve
    translators in both directions."""

    @overload
    def __init__(
        self,
        table: str | os.PathLike[str],
        *,
        search_path: Sequence[str | os.PathLike[str]] | None = ...,
        provider: None = ...,
    ) -> None:
        """Load the display table ``table``.

        :param search_path: Looked up as for ``Translator``.
        :param provider: Used as for ``Translator``.
        """

    @overload
    def __init__(
        self,
        table: str | os.PathLike[str],
        *,
        search_path: None = ...,
        provider: TableProvider,
    ) -> None: ...
    @staticmethod
    def from_table_source(table: str) -> BrailleEncoding: ...
    @property
    def encoder(self) -> Encoder:
        """The encoding compiled for writing braille, to ``Encoder.encode``
        Unicode braille with. Built on first access."""

class Encoder:
    """A ``BrailleEncoding`` compiled for writing braille, from
    ``BrailleEncoding.encoder``."""

    def encode(self, braille: str) -> str:
        """``braille``, Unicode braille, in this encoding. A cell without a
        ``display`` rule, and any other character, stays as it is."""

class Translator:
    @overload
    def __init__(
        self,
        tables: Sequence[str | os.PathLike[str]],
        direction: Direction = ...,
        *,
        search_path: Sequence[str | os.PathLike[str]] | None = ...,
        provider: None = ...,
        braille_encoding: BrailleEncoding | None = ...,
    ) -> None:
        """Compile ``tables`` for translating in ``direction``.

        :param search_path: Directories searched, in order, for each table name
            and every ``include``. ``None`` reads ``LOUIS_TABLE_PATH``. When
            that is unset, louis-tables is the provider if it is installed,
            otherwise ``.`` is searched. Nothing else is searched: a table's
            own directory only when listed, and an absolute table name resolves
            against any non-empty search path.
        :param provider: Asked for the text of each table and every
            ``include``. No files are read. Exceptions it raises are passed on.
        :param braille_encoding: Read and write braille in this encoding.
            ``None`` means Unicode braille. A display table in ``tables`` is
            ignored, unlike in liblouis.
        :raises ValueError: Both ``search_path`` and ``provider`` are given.
        """

    @overload
    def __init__(
        self,
        tables: Sequence[str | os.PathLike[str]],
        direction: Direction = ...,
        *,
        search_path: None = ...,
        provider: TableProvider,
        braille_encoding: BrailleEncoding | None = ...,
    ) -> None: ...
    @staticmethod
    def from_table_source(
        table: str,
        direction: Direction = ...,
        *,
        braille_encoding: BrailleEncoding | None = ...,
    ) -> Translator: ...
    @property
    def emphasis_classes(self) -> list[str]:
        """The class names emphasis spans can use: those the tables declare
        with ``emphclass``, in the order they declare them, then
        ``EmphasisSpan.COMPUTER_BRAILLE``, which needs no declaration."""

    def translate(self, text: str) -> str: ...
    def translate_with_options(
        self,
        text: str,
        *,
        mode: TranslationMode = ...,
        emphasis: Sequence[tuple[str, int, int]] | None = ...,
        cursor_position: int | None = ...,
    ) -> TranslationResult:
        """Translate ``text`` with options, and report which input became which
        output.

        :param mode: The translation modes. No modes by default.
        :param emphasis: ``(class, start, end)`` spans over the input, such as
            ``EmphasisSpan``. Classes not in ``emphasis_classes`` are ignored.
        """

class Query:
    """A query into the metadata of tables: ``key:value`` pairs that a table
    must all carry to match."""

    def __init__(self, pairs: QueryPairs) -> None:
        """Build a query from a mapping of keys to values or from
        ``(key, value)`` pairs."""

    @staticmethod
    def parse(text: str) -> Query:
        """Parse a query: ``key:value`` pairs separated by whitespace, such as
        ``language:de grade:2``.

        :raises louis_py.metadata.InvalidQueryError: A part is not a
            ``key:value`` pair.
        """

class Table:
    """The metadata of a table, the ``#+key: value`` and ``#-key: value`` lines
    in its header."""

    @overload
    def __init__(
        self,
        table: str | os.PathLike[str],
        *,
        search_path: Sequence[str | os.PathLike[str]] | None = ...,
        provider: None = ...,
    ) -> None:
        """Read the metadata of ``table``. The tables it includes are not read.

        :param search_path: Looked up as for ``Translator``.
        :param provider: Used as for ``Translator``.
        :raises louis_py.TableParseError: The table could not be found or read.
        """

    @overload
    def __init__(
        self,
        table: str | os.PathLike[str],
        *,
        search_path: None = ...,
        provider: TableProvider,
    ) -> None: ...
    @property
    def path(self) -> pathlib.Path:
        """The path to load the table by. For a table from an ``Index``, it is
        the one ``Index.find`` returns. Otherwise it is the one given."""

    def values(self, key: str) -> list[str]:
        """The values the table has for ``key``, in the order of the file. The
        case of ``key`` does not matter.

        This covers the ``#+`` lines that queries match, such as ``language``,
        and the ``#-`` lines that they do not, such as ``display-name``. A
        ``locale`` is stored as ``language`` and ``region``.
        """

    def matches(self, query: Query | str | QueryPairs) -> bool:
        """Whether ``Index.find`` would find the table by ``query``.

        :param query: As for ``Index.find``.
        :raises louis_py.metadata.InvalidQueryError: As for ``Index.find``.
        """

class Index:
    """The metadata of a set of tables, such as those on a search path, to find
    tables by."""

    def __init__(
        self,
        *,
        search_path: Sequence[str | os.PathLike[str]] | None = ...,
    ) -> None:
        """Index the tables on the search path.

        :param search_path: ``None`` means the same tables as for
            ``Translator``. Those of louis-tables are indexed by file name.
        :raises louis_py.metadata.MetadataIOError: A directory on the search
            path could not be read.
        """

    @staticmethod
    def from_tables(tables: Iterable[Table]) -> Index:
        """Index ``tables``. Tables without a ``#+key: value`` line are left
        out. Duplicates are kept."""

    @property
    def tables(self) -> list[Table]:
        """The tables in the index, in no particular order."""

    def find(
        self,
        query: Query | str | QueryPairs,
    ) -> list[pathlib.Path]:
        """The tables that match ``query``, best match first.

        A table matches when it contradicts no pair of the query, and states
        more of its keys than it leaves out. A table for a more general
        language matches too, such as one for ``de`` with ``language:de-CH``.

        :param query: A ``Query``, a string to parse as ``Query.parse`` does,
            a mapping of keys to values, or ``(key, value)`` pairs.
        :raises louis_py.metadata.InvalidQueryError: ``query`` is a string with
            a part that is not a ``key:value`` pair.
        """

class LouisError(Exception): ...

class TableParseError(LouisError):
    errors: list[TableError]
    """One entry per problem: a table that could not be found or read, or a
    line that could not be parsed."""

class TableCompileError(LouisError):
    path: pathlib.Path | None
    """The table of the rule that failed to compile, or ``None`` for table
    source given in memory."""

    line: int
    """The line of that rule, counting from 1."""

    kind: CompileErrorKind
    """What is wrong with the rule."""

    character: str | None
    """The undefined character a rule uses implicitly."""

    base: str | None
    """The undefined base character of a ``base`` rule."""

    derived: str | None
    """The character a ``base`` rule derives from ``base``."""

    swap_class: str | None
    """The undefined swap class a rule refers to."""

    class_: str | None
    """The undefined class or swap that a ``%name`` test names."""

__version__: str

LOUIS_RS_VERSION: str
"""The version of louis-rs this module is built with."""
