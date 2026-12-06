"""Switches for writable on/off registers."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import FenixHesConfigEntry
from .registers import WRITE_REGISTERS
from .writable import FenixWritableEntity

SWITCH_KEYS = tuple(
    key
    for key, spec in WRITE_REGISTERS.items()
    if (spec.minimum, spec.maximum) == (0, 1)
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FenixHesConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switches."""
    coordinator = entry.runtime_data
    async_add_entities(FenixSwitch(coordinator, key) for key in SWITCH_KEYS)


class FenixSwitch(FenixWritableEntity, SwitchEntity):
    """A 0/1 register."""

    @property
    def is_on(self) -> bool | None:
        """Return the value read back from the station."""
        value = self.coordinator.data.get(self._key)
        return None if value is None else value == 1

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Write 1."""
        await self._write(1)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Write 0."""
        await self._write(0)
