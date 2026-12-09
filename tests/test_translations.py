"""Tests that all translation files have the same recursive keys as en.json."""

import json
from pathlib import Path

import pytest

TRANSLATIONS_DIR = (
    Path(__file__).resolve().parent.parent
    / "custom_components"
    / "zha_toolkit"
    / "translations"
)


def _flatten_keys(obj: dict, prefix: str = "") -> set[str]:
    """Recursively collect dotted key paths from a nested dict."""
    keys: set[str] = set()
    for key, value in obj.items():
        path = f"{prefix}.{key}" if prefix else key
        keys.add(path)
        if isinstance(value, dict):
            keys |= _flatten_keys(value, path)
    return keys


def _load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


# Data-driven: every *.json in translations/ except en.json
_translation_files = sorted(
    p for p in TRANSLATIONS_DIR.glob("*.json") if p.name != "en.json"
)


@pytest.mark.parametrize(
    "translation_file",
    _translation_files,
    ids=[p.name for p in _translation_files],
)
def test_translation_keys_match_en(translation_file: Path) -> None:
    """Every translation file must have the same recursive keys as en.json."""
    en_keys = _flatten_keys(_load_json(TRANSLATIONS_DIR / "en.json"))
    other_keys = _flatten_keys(_load_json(translation_file))

    missing = sorted(en_keys - other_keys)
    extra = sorted(other_keys - en_keys)

    if missing or extra:
        parts = [f"{translation_file.name} has key drift vs en.json:"]
        if missing:
            parts.append("  Missing keys (in en.json, not in this file):")
            parts.extend(f"    - {k}" for k in missing)
        if extra:
            parts.append("  Extra keys (in this file but not in en.json):")
            parts.extend(f"    + {k}" for k in extra)
        pytest.fail("\n".join(parts))
