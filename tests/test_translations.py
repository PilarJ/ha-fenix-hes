"""Every entity key must be translated in en and cs."""

import json
from pathlib import Path

import pytest

from custom_components.fenix_hes.binary_sensor import BINARY_SENSOR_KEYS
from custom_components.fenix_hes.number import NUMBERS
from custom_components.fenix_hes.select import FenixModeSelect  # noqa: F401
from custom_components.fenix_hes.sensor import SENSORS
from custom_components.fenix_hes.switch import SWITCH_KEYS

DIR = Path(__file__).parent.parent / "custom_components" / "fenix_hes" / "translations"


@pytest.mark.parametrize("lang", ["en", "cs"])
def test_all_entities_translated(lang):
    entity = json.loads((DIR / f"{lang}.json").read_text(encoding="utf-8"))["entity"]
    expected = {
        "sensor": {d.translation_key for d in SENSORS},
        "binary_sensor": set(BINARY_SENSOR_KEYS),
        "number": set(NUMBERS),
        "switch": set(SWITCH_KEYS),
        "select": {"mode_setting"},
    }
    for platform, keys in expected.items():
        assert keys <= set(entity[platform]), (
            lang,
            platform,
            keys - set(entity[platform]),
        )
