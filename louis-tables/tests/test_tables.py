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
