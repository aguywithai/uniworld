"""Smoke tests for an installed uniworld wheel: python -m pytest bindings/python/tests"""
import uniworld as uw


def cut(text, starts):
    data = text.encode("utf-8")
    ends = list(starts[1:]) + [len(data)]
    return [data[a:b].decode("utf-8") for a, b in zip(starts, ends)]


def test_graphemes_are_utf8_byte_offsets():
    assert uw.grapheme_boundaries("cafe\u0301") == [0, 1, 2, 3]
    assert cut("cafe\u0301", uw.grapheme_boundaries("cafe\u0301")) == ["c", "a", "f", "e\u0301"]


def test_words():
    assert cut("Hello world", uw.word_boundaries("Hello world")) == ["Hello", " ", "world"]
    thai = "\u0e20\u0e32\u0e29\u0e32\u0e44\u0e17\u0e22"
    assert cut(thai, uw.word_boundaries_with_dictionary(thai)) == [thai[:4], thai[4:]]


def test_width_case_and_normalization():
    assert uw.display_width("Hello") == 5
    assert uw.display_width("\u4f60\u597d") == 4
    assert uw.to_uppercase("stra\u00dfe") == "STRASSE"
    assert uw.normalize_nfc("cafe\u0301") == "caf\u00e9"


def test_bidi():
    info = uw.bidi_resolve("a \u05d0\u05d1")
    assert info["paragraph_level"] == 0
    assert info["reorder"] == [0, 1, 3, 2]
