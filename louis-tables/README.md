# louis-tables

The braille tables of [liblouis](https://github.com/liblouis/liblouis), as a
Python package. Its version is that of the liblouis release the tables come
from.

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

The package holds the tables that liblouis installs, without the hyphenation
dictionaries.

The tables are licensed under the GNU LGPLv2.1+, like liblouis (see the file
`LICENSE`).
