# AGENTS.md

This file provides guidance to coding agents working with code in this repository.

## Git Commit Messages

Use the Linux kernel's coding-assistants trailer format (https://docs.kernel.org/process/coding-assistants.html): `Assisted-by: <agent>:<model>`, not `Co-authored-by:`. `<agent>` is the coding agent, such as `Claude`. `<model>` is the model actually running the session.

## Project Overview

louis-py is the Python binding for [louis-rs](https://github.com/liblouis/louis-rs). The crate is `louis-rs`; its Rust library is named `louis`. louis-py is built with PyO3 and maturin, with the `abi3-py311` and `abi3t-py315` features. Each platform gets two wheels. The `abi3` wheel serves Python 3.11 and later. The `abi3t` wheel serves Python 3.15 and later, including the free-threaded build.

- The API follows louis-rs's names and shapes. It is not a liblouis compatibility layer. Don't describe it, or choose values, in liblouis terms.
- louis-rs comes from crates.io as a full-version caret requirement, such as `louis-rs = "0.4.1"`. Never depend on a git `rev`.
- Each release in `CHANGELOG.md` names the louis-rs version it is built on.

The repository also holds a second package, louis-tables, in `louis-tables/`. See [louis-tables](#louis-tables).

## Building and Testing

```bash
# Build the extension if needed, then run all tests
uv run pytest tests

# Run one file or one test
uv run pytest tests/test_modes.py
uv run pytest tests/test_modes.py::test_name
```

`[tool.uv] cache-keys` in `pyproject.toml` makes uv rebuild the extension when `src/**/*.rs`, `Cargo.toml`, `Cargo.lock` or `pyproject.toml` change. No separate `maturin develop` step is needed.

The tests need no tables from outside the repo. `tests/conftest.py` points `LOUIS_TABLE_PATH` at `tests/tables`, which holds small fixture tables. `tests/test_tablepath.py` runs only on Windows.

### Linting

```bash
cargo fmt
cargo clippy
uv run ruff check python tests
uv run ruff format python tests
uv run ty check

# Every git hook on every file, including pytest
prek run --all-files
```

Git hooks run through prek (`prek.toml`). Clippy also runs when only `Cargo.toml` or `Cargo.lock` change.

CI (`.github/workflows/python-wheels.yml`) lints and tests. It builds the `abi3` and `abi3t` wheels for each platform and tests them, the `abi3t` wheel on free-threaded Python 3.15. It also builds the sdist. A `v*` tag uploads them to PyPI through trusted publishing, in the `pypi` environment. Then `taiki-e/create-gh-release-action` creates the GitHub Release, with the version's `CHANGELOG.md` section as its notes.

## Architecture

- `src/lib.rs` is the whole extension module, `louis_py._louis_py`. It defines the classes (`Translator`, `TranslationResult`, `BrailleEncoding`, `Encoder`, `Index`, `Query`, `Table`) and the exceptions `LouisError`, `TableParseError` and `TableCompileError`.
- `python/louis_py/__init__.py` re-exports the extension. It defines the enums (`Direction`, `TranslationMode`, `TableErrorKind`, `CompileErrorKind`), `EmphasisSpan`, the `TableProvider` protocol and the `TableError` dataclass in Python.
- `python/louis_py/metadata.py` re-exports `Index`, `Query` and `Table` and defines `MetadataError` and its subclasses.
- `python/louis_py/_louis_py.pyi` holds the stubs and the documentation of the Rust classes. Keep it in step with `src/lib.rs`.

### The Rust and Python boundary

- The enums live in Python. Rust checks that an argument is a member of the package's enum and maps it by member name (`check_enum`, `member_name`).
- Rust builds enum members and `TableError`, and raises the metadata errors, by looking them up in the package by name (`kind_member`, `package`).
- The package is the one the extension was loaded from. `_louis_py` records it from its own module name when it loads (`PACKAGE`), and sets each class's `__module__` to it. A host can then bundle louis-py as a subpackage, such as `host.louis_py`. `tests/test_bundled.py` covers this. Never import `louis_py` by its absolute name, from Rust or inside the package.
- louis-rs marks its error enums `#[non_exhaustive]`, so a match on them needs a catch-all arm. `clippy::wildcard_enum_match_arm` is denied in `Cargo.toml`, so every known variant must be mapped explicitly. A louis-rs update that adds a variant fails clippy. The catch-all arm returns `unmapped()`, a `NotImplementedError`.
- Translation and table loading run in `py.detach`, without the GIL. `Provider` attaches again to call the Python provider and keeps the first exception. `Source::load` raises that exception instead of returning the louis-rs result.
- Where louis-rs has a `with_search_path` or `with_provider` constructor, louis-py has a `search_path=` or `provider=` keyword argument.
- `pyo3_log` forwards louis-rs's `log` warnings to Python's `logging`, under the `louis` logger.

## louis-tables

louis-tables ships the liblouis tables as package data. Its import name is `louis_tables`. `louis_tables.PATH` is the location of the tables. `names()` and `table(name)` also work from a zip, and make the module a `TableProvider`.

- It is a member of a uv workspace with louis-py as its root. One `uv.lock` and one venv serve both. louis-py's `dev` group installs it editable.
- Its build backend is hatchling. The build reads the version from the louis-tables entry in `Cargo.lock` and writes it to `_version.py`, which git ignores.
- The tables are not in git. `.gitignore` ignores everything in `louis-tables/src/louis_tables` except `__init__.py`. `artifacts` in `louis-tables/pyproject.toml` puts them in the wheel and the sdist.
- The tables come from the crate `louis-tables`, as they are. The build hook `louis-tables/hatch_build.py` copies them, also for the editable install. It needs cargo, but not when it builds from an sdist. The version is that of the crate. The dev-dependency on louis-rs with the `tables` feature puts the crate in `Cargo.lock`. The wheels of louis-py don't contain it.
- Ten tables are LGPL-3.0-or-later, the rest LGPL-2.1-or-later. The `LICENSE-*` files are those of the louis-rs crate `louis-tables`.
- `Cargo.toml` excludes `/louis-tables`, so louis-py's sdist leaves it out.
- louis-py's `tables` extra installs louis-tables. Without `search_path=` or `LOUIS_TABLE_PATH`, `Source::default` in `src/lib.rs` uses the module `louis_tables` as the provider. `_louis_tables` in `python/louis_py/__init__.py` imports it, so that py2exe sees the import. When the import fails, louis-py uses the current directory. The workspace installs the real `louis_tables`, so tests of that fallback put a stand-in or `None` in `sys.modules`.
- The `tables` extra in the root `pyproject.toml` pins the version of the crate. `scripts/pin_louis_tables.py` sets the pin. A prek hook runs it, and `.github/workflows/dependabot-pin.yml` on Dependabot's pull requests. `tests/test_tables_extra.py` checks the pin.

```bash
# Run the louis-tables tests
uv run pytest louis-tables/tests
```

CI (`.github/workflows/louis-tables.yml`) builds the wheel and the sdist, and tests the wheel with louis-py from PyPI, so its tests can't use unreleased louis-py API. A `v*` tag, which releases louis-py, also uploads louis-tables to PyPI through trusted publishing, in the `pypi` environment. A version that is already on PyPI is skipped.

## Changelog

`CHANGELOG.md` follows Keep a Changelog. cargo-release (`release.toml`) replaces `Unreleased`, `ReleaseDate`, `...HEAD` and the `<!-- next-header -->` and `<!-- next-url -->` markers. Don't use those words anywhere else in the changelog.
