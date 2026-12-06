"""Binary sensors for the FENIX HES."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import FenixHesConfigEntry
from .entity import FenixHesEntity

# Register value 1 means "on" for all of these (see translations for meaning):
#   km1_info  - building connected to the distribution grid (contactor KM1)
#   km2_info  - inverter connected to the grid (contactor KM2)
#   hdo1_info - low tariff active
#   hdo2_info - grid feed-in prohibited
BINARY_SENSOR_KEYS = ("km1_info", "km2_info", "hdo1_info", "hdo2_info")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FenixHesConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(FenixBinarySensor(coordinator, k) for k in BINARY_SENSOR_KEYS)


class FenixBinarySensor(FenixHesEntity, BinarySensorEntity):
    """A flag read from the station."""

    @property
    def is_on(self) -> bool | None:
        """Return True when the register is 1."""
        value = self.coordinator.data.get(self._key)
        return None if value is None else value == 1
