def test_path_holds_the_tables():
    from louis_tables import PATH

    assert (PATH / "en-ueb-g2.ctb").is_file()


def test_dutch_tables_are_expanded():
    from louis_tables import PATH

    for name in ("nl-NL-g0.utb", "nl-chardefs.uti"):
        lines = (PATH / name).read_text(encoding="utf-8").splitlines()
        assert not [line for line in lines if line.startswith("dnl")]
    assert not list(PATH.glob("*.in"))


def test_no_hyphenation_dictionaries():
    from louis_tables import PATH

    assert not list(PATH.glob("hyph_*.dic"))


def test_version_matches_the_metadata():
    from importlib.metadata import version

    from louis_tables import __version__

    assert __version__ == version("louis-tables")


def test_translates_dutch():
    from louis_py import Translator
    from louis_tables import PATH

    translator = Translator(["nl-NL-g0.utb"], search_path=[PATH])
    assert translator.translate("1a 1.a 1,a 1:a") == "⠼⠁⠠⠁⠀⠼⠁⠲⠠⠁⠀⠼⠁⠂⠠⠁⠀⠼⠁⠒⠠⠁"


def test_names_lists_the_tables():
    import louis_tables

    names = louis_tables.names()
    assert "en-ueb-g2.ctb" in names
    assert not [name for name in names if name.endswith((".py", ".pyc"))]
    assert all((louis_tables.PATH / name).is_file() for name in names)


def test_table_gives_the_text_of_a_table():
    import louis_tables

    path = louis_tables.PATH / "en-ueb-g2.ctb"
    assert louis_tables.table("en-ueb-g2.ctb") == path.read_bytes().decode("utf-8")


def test_table_gives_none_for_other_names():
    import louis_tables

    for name in ("missing.ctb", "__init__.py", "../louis_tables/en-ueb-g2.ctb"):
        assert louis_tables.table(name) is None


def test_tables_are_read_from_a_zip(tmp_path):
    import subprocess
    import sys
    import zipfile

    import louis_tables

    archive = tmp_path / "library.zip"
    with zipfile.ZipFile(archive, "w") as z:
        for path in louis_tables.PATH.iterdir():
            if path.is_file():
                z.write(path, f"louis_tables/{path.name}")
    script = f"""\
import sys
sys.path.insert(0, {str(archive)!r})
import louis_tables
print(type(louis_tables.__loader__).__name__)
print(len(louis_tables.names()))
print(len(louis_tables.table("en-ueb-g2.ctb")))
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    table = louis_tables.table("en-ueb-g2.ctb")
    assert table is not None
    assert result.stdout.split() == [
        "zipimporter",
        str(len(louis_tables.names())),
        str(len(table)),
    ]
