# louis-tables

The braille tables of [liblouis](https://github.com/liblouis/liblouis), as a
Python package. The tables come from the
[louis-tables](https://crates.io/crates/louis-tables) crate of
[louis-rs](https://github.com/liblouis/louis-rs). The package has the same version
as that crate.

Install it from PyPI:

```
pip install louis-tables
```

Or add it to an uv-managed project:

```
uv add louis-tables
```

`louis_tables.PATH` is the folder that holds the tables. Pass it to
[louis-py](https://pypi.org/project/louis-py/) as a search path:

```python
from louis_py import Translator
from louis_tables import PATH

t = Translator(["en-ueb-g2.ctb"], search_path=[PATH])
```

`PATH` only works when the tables are files on disk. py2exe puts Python packages in
`library.zip`, and louis-py can't search a folder inside a zip. Pass the module
itself as the provider there, and it reads the tables from the zip:

```python
import louis_tables

t = Translator(["en-ueb-g2.ctb"], provider=louis_tables)
```

`louis_tables.names()` returns the file names of all tables, and
`louis_tables.table(name)` the text of one. Both also work outside a zip.

The package holds the tables of louis-rs: those that liblouis installs, without
the hyphenation dictionaries.

Most tables are licensed under LGPL-2.1-or-later, ten under LGPL-3.0-or-later. A
table states its licence at the top. Those that state none are under the licence
of liblouis, LGPL-2.1-or-later. `LICENSE-GPL-3.0` is included because the
LGPL-3.0 builds on its text.
