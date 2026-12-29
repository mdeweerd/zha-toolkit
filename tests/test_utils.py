"""Unit tests for utils helpers (FR-5, PR #406 root cause).

Pins isManf sentinel handling: the legacy empty-bytes sentinel from
the extractParams fallback means "no manufacturer", like "" and None.
"""

from custom_components.zha_toolkit import utils


def test_ismanf_none():
    assert utils.isManf(None) is False
    assert utils.isManf(None, True) is True


def test_ismanf_empty_string():
    assert utils.isManf("") is False
    assert utils.isManf("", True) is False


def test_ismanf_empty_bytes_sentinel():
    """The legacy b"" fallback sentinel is not a manufacturer code."""
    assert utils.isManf(b"") is False
    assert utils.isManf(b"", True) is False


def test_ismanf_integer_code():
    assert utils.isManf(0x1233) is True
    assert utils.isManf(0x1233, True) is True


def test_ismanf_non_empty_string():
    """Characterization: a non-empty string is manf-like today."""
    assert utils.isManf("0x1233") is True
