"""The liblouis braille tables."""

import functools
import pkgutil
from importlib import resources
from pathlib import Path

from ._version import __version__ as __version__

PATH = Path(__file__).parent
"""The location of the tables. When the package is in a zip, this is a path inside
the zip, not a folder on disk. ``names`` and ``table`` still work."""


@functools.cache
def names() -> tuple[str, ...]:
    """The file names of the tables."""
    return tuple(
        entry.name
        for entry in resources.files(__name__).iterdir()
        if not entry.name.startswith("_")
    )


def table(name: str) -> str | None:
    """The text of the table ``name``, or ``None`` if there is no such table."""
    if name not in names():
        return None
    data = pkgutil.get_data(__name__, name)
    return None if data is None else data.decode("utf-8", errors="strict")
