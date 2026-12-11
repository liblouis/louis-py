import pytest


def test_translate_with_options_output():
    from louis_py import Translator

    t = Translator(["mini.ctb"])
    r = t.translate_with_options("abc")
    assert r.output == "⠁⠃⠉"


def test_forward_translation_reports_no_emphasis():
    """Forward, the emphasis comes with the input, so the result has none."""

    from louis_py import Translator

    t = Translator(["mini.ctb"])
    r = t.translate_with_options("abc")
    assert r.emphasis is None


def test_repr_shows_python_values():
    from louis_py import Translator

    t = Translator(["mini.ctb"])
    r = t.translate_with_options("ab", cursor_position=1)
    assert repr(r) == (
        "TranslationResult(output='⠁⠃', emphasis=None, output_positions=(0, 1), "
        "input_positions=(0, 1), cursor_position=1)"
    )


def test_results_with_equal_fields_are_equal():
    from louis_py import Translator

    t = Translator(["mini.ctb"])
    r = t.translate_with_options("ab", cursor_position=1)
    other = t.translate_with_options("ab", cursor_position=1)
    assert r is not other
    assert r == other
    assert (r != other) is False


def test_results_with_different_fields_are_unequal():
    from louis_py import Translator

    t = Translator(["mini.ctb"])
    r = t.translate_with_options("ab", cursor_position=1)
    assert r != t.translate_with_options("ba", cursor_position=1)
    assert r != t.translate_with_options("ab", cursor_position=0)
    assert r != t.translate_with_options("ab")


def test_equal_results_have_equal_hashes():
    from louis_py import Translator

    t = Translator(["mini.ctb"])
    r = t.translate_with_options("ab", cursor_position=1)
    other = t.translate_with_options("ab", cursor_position=1)
    assert hash(r) == hash(other)
    assert len({r, other}) == 1


def test_result_is_unequal_to_other_types():
    from louis_py import Translator

    t = Translator(["mini.ctb"])
    r = t.translate_with_options("ab")
    assert r != "⠁⠃"
    assert r != ("⠁⠃", None, (0, 1), (0, 1), None)
    assert r.__eq__("⠁⠃") is NotImplemented


def test_result_attributes_cannot_be_changed():
    from louis_py import Translator

    t = Translator(["mini.ctb"])
    r = t.translate_with_options("abc")
    with pytest.raises(AttributeError):
        r.output_positions.append(3)  # ty: ignore[missing-attribute]
    with pytest.raises(TypeError):
        r.input_positions[0] = 1  # ty: ignore[invalid-assignment]


def test_result_attributes_are_built_once():
    from louis_py import Translator

    t = Translator(["mini.ctb"])
    r = t.translate_with_options("abc")
    assert r.output is r.output
    assert r.output_positions is r.output_positions
    assert r.input_positions is r.input_positions
