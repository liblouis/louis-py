# louis-py

Python bindings for [louis-rs](https://github.com/liblouis/louis-rs), a
pure-Rust braille translator.

louis-py needs Python 3.11 or newer. It also runs on the free-threaded build
of Python 3.15 and newer. Install it from PyPI:

```
pip install louis-py
```

Or add it to an uv-managed project:

```
uv add louis-py
```

louis-py comes without tables. The `tables` extra installs louis-tables, which
holds the tables of [liblouis](https://github.com/liblouis/liblouis):

```
pip install "louis-py[tables]"
```

louis-py then finds the tables by itself. You can also point
`LOUIS_TABLE_PATH` at a set of tables, such as the `tables` directory of
liblouis. Then translate something:

```python
from louis_py import Translator, Direction

t = Translator(["en-us-g1.ctb"], Direction.FORWARD)
print(t.translate("hello world"))  # ⠓⠑⠇⠇⠕⠀⠺⠕⠗⠇⠙
```

`translate_with_options` also reports where each character ended up:

```python
r = t.translate_with_options("Hello", cursor_position=1)
r.output  # the braille text
r.output_positions  # for each input character, the index of its braille cell
r.input_positions  # for each braille cell, the index of its input character
r.cursor_position  # index in r.output of the cursor passed in
```

It also takes translation modes, such as showing the word at the cursor in
computer braille:

```python
from louis_py import TranslationMode

r = t.translate_with_options(
    "hello world", mode=TranslationMode.COMPBRL_AT_CURSOR, cursor_position=1
)
```

Emphasis goes in as `(class, start, end)` spans over the input.
Back-translation returns the emphasis its braille indicates in the same form.
`t.emphasis_classes` lists the class names the tables declare with
`emphclass`. It ends with `EmphasisSpan.COMPUTER_BRAILLE`, which every
translator has. A span of that class is translated in computer braille:

```python
from louis_py import EmphasisSpan

t.emphasis_classes  # e.g. ["italic", "underline", "bold", "computer_braille"]
t.translate_with_options("Hello", emphasis=[EmphasisSpan("bold", 0, 5)])
```

louis-py looks up table names and their `include` lines in the directories
given as `search_path=`, in order. Without `search_path=`, it uses
`LOUIS_TABLE_PATH`, and without that the tables of louis-tables when it is
installed. Nothing else is searched, so a host that manages its own
table directories lists them all:

```python
t = Translator(["en-ueb-g2.ctb"], search_path=[my_tables, louis_tables.PATH])
```

If your tables are not files in a folder, but in a zip for example, pass
`provider=` instead of `search_path=`. A provider is an object with a `table`
method that takes the name of a table and returns its text, or `None` if it
doesn't have that table. The `louis_tables` module is one itself. This provider
looks in a folder of your own first and falls back to louis-tables:

```python
import louis_tables


class FolderFirst:
    def __init__(self, folder):
        self.folder = folder

    def table(self, name):
        path = self.folder / name
        if path.is_file():
            return path.read_text(encoding="utf-8")
        return louis_tables.table(name)


provider = FolderFirst(my_tables)
t = Translator(["en-ueb-g2.ctb"], provider=provider)
```

Includes go through the provider too. If your folder has a table that louis-tables
also has, every table that includes it gets yours.

Braille is read and written as Unicode braille. To use other characters for
the cells, such as ASCII braille, load a liblouis display table as a
`BrailleEncoding` and pass it to the translator:

```python
from louis_py import BrailleEncoding

brf = BrailleEncoding("en-us-brf.dis")
t = Translator(["en-us-g2.ctb"], braille_encoding=brf)
t.translate("the")  # "!"
```

To convert Unicode braille you changed after translation, such as laid-out
pages, use the encoding's `encoder`:

```python
brf.encoder.encode("⠮")  # "!"
```

`louis_py.metadata` finds tables by the `#+key: value` metadata they carry. An
`Index` reads the tables on the search path. Without a search path, it reads those
of louis-tables. Its `find` returns the tables that match a query, best match
first:

```python
from louis_py.metadata import Index

Index().find("language:de grade:2")  # [Path("de-g2.ctb"), Path("de-g2-detailed.ctb")]
```

For tables on a search path, `find` returns full paths.

`Index.tables` lists the tables in the index, and a `Table` has the metadata of one
of them. louis-py can't ask a provider which tables it has. To index them, make a
`Table` for each name yourself:

```python
from louis_py.metadata import Table

names = {*louis_tables.names(), *(path.name for path in my_tables.iterdir())}
index = Index.from_tables(Table(name, provider=provider) for name in names)
for table in index.tables:
    print(table.path, table.values("display-name"))
```

Warnings from louis-rs go to Python's `logging`. For example, louis-rs warns
when it ignores an indicator during back-translation. Each warning goes to the
logger named after its louis-rs module, under `louis`.

`louis_py.LOUIS_RS_VERSION` is the version of louis-rs that louis-py is built
with.

The full API is documented in `python/louis_py/`:

- the classes in `_louis_py.pyi`
- the enums and table errors in `__init__.py`
- the metadata errors in `metadata.py`

## Coming from the liblouis Python bindings

The [`louis` module](https://github.com/liblouis/liblouis/blob/master/python/louis/__init__.py.in)
of liblouis takes the tables with every call. The liblouis manual describes it
under [Python bindings](https://liblouis.io/documentation/liblouis/Python-bindings.html).
louis-py compiles the tables once into a `Translator`, which translates in one
direction. Build one with `t = Translator(tables)` and use it for each string.

The liblouis names below are written as if imported with `from louis import ...`.

| liblouis                                        | louis-py                                                                        |
|-------------------------------------------------|---------------------------------------------------------------------------------|
| `translateString(tables, text)`                 | `t.translate(text)`                                                             |
| `translate(tables, text, cursorPos=c)`          | `t.translate_with_options(text, cursor_position=c)`                             |
| `backTranslateString`, `backTranslate`          | the same, with `Translator(tables, Direction.BACKWARD)`                         |
| the tuple from `translate` and `backTranslate`  | the result's `output`, `input_positions`, `output_positions`, `cursor_position` |
| `mode=`                                         | `mode=` with `TranslationMode` members                                          |
| `typeform=`                                     | `emphasis=` with `EmphasisSpan`s                                                |
| the `typeform` list that back-translation fills | the result's `emphasis`                                                         |
| `getTypeformForEmphClass`                       | not needed: a span names its class                                              |
| a display table in the table list               | `braille_encoding=`                                                             |
| `dotsIO`, `ucBrl`                               | not needed: braille is Unicode braille by default                               |
| `checkTable(tables)`                            | `Translator(tables)`                                                            |
| `findTables({"language": "de"})`                | `Index().find({"language": "de"})`                                              |
| `registerLogCallback`, `setLogLevel`            | the `louis` logger in `logging`                                                 |
| `version()`                                     | `LOUIS_RS_VERSION`                                                              |
| `charSize()`                                    | not needed: text is a `str`                                                     |
| the environment variable `LOUIS_TABLEPATH`      | the environment variable `LOUIS_TABLE_PATH`, or `search_path=`                  |

Each liblouis mode except `dotsIO` and `ucBrl` has a `TranslationMode` member,
such as `COMPBRL_AT_CURSOR` for `compbrlAtCursor`. Combine members with `|`.

A typeform has a bit per emphasis class. `emph_1` is the first class in
`t.emphasis_classes`, `emph_2` the second, and so on. `computer_braille` is
the last.

`Index().find` returns the paths of the tables that match the query, best match
first. For `findTable`, take the first one. `find` also takes a string, such as
`"language:de"`.

Building a `Translator` raises `TableParseError` or `TableCompileError` where
liblouis raises `RuntimeError`. Both derive from `LouisError`, so
`except RuntimeError` does not catch them.

`LOUIS_TABLEPATH` separates its directories with commas. `LOUIS_TABLE_PATH`
separates them like `PATH`. Without `LOUIS_TABLE_PATH` or `search_path=`,
louis-py looks for tables in louis-tables when it is installed, otherwise in
the current directory.

louis-py has no counterpart for:

- `hyphenate`, `charToDots` and `dotsToChar`
- `compileString`
- `getTableInfo` and `listTables`
- the `no_translate` and `no_contract` typeforms
