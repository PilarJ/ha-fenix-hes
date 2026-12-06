"""Select for the HES operating mode."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import FenixHesConfigEntry
from .registers import MODE_MAP
from .writable import FenixWritableEntity

_NAME_TO_CODE = {name: code for code, name in MODE_MAP.items()}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FenixHesConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the select."""
    async_add_entities([FenixModeSelect(entry.runtime_data, "mode_setting")])


class FenixModeSelect(FenixWritableEntity, SelectEntity):
    """UPS / ECO / WINTER."""

    _attr_options = list(_NAME_TO_CODE)

    @property
    def current_option(self) -> str | None:
        """Return the mode read back from the station."""
        value = self.coordinator.data.get(self._key)
        return MODE_MAP.get(int(value)) if value is not None else None

    async def async_select_option(self, option: str) -> None:
        """Write the mode."""
        await self._write(_NAME_TO_CODE[option])
