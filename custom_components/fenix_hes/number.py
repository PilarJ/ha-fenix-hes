"""Numbers for writable FENIX HES registers."""

from __future__ import annotations

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import (
    PERCENTAGE,
    UnitOfElectricCurrent,
    UnitOfPower,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import FenixHesConfigEntry
from .registers import WRITE_REGISTERS
from .writable import FenixWritableEntity

# key -> (unit, device class, step). ExtGridCurrL* are service-only (see services.yaml).
NUMBERS: dict[str, tuple[str, NumberDeviceClass | None, float]] = {
    **{f"soc_lim_{c}": (PERCENTAGE, None, 1) for c in "abcdefgh"},
    "lim_fvybijenidositeperc": (PERCENTAGE, None, 1),
    "lim_fnabijenizesiteperc": (PERCENTAGE, None, 1),
    "curroutlimitplus": (UnitOfElectricCurrent.AMPERE, NumberDeviceClass.CURRENT, 0.1),
    "curroutlimitminus": (UnitOfElectricCurrent.AMPERE, NumberDeviceClass.CURRENT, 0.1),
    "lim_gridinmax": (UnitOfPower.KILO_WATT, NumberDeviceClass.POWER, 0.01),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FenixHesConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the numbers."""
    coordinator = entry.runtime_data
    async_add_entities(FenixNumber(coordinator, key) for key in NUMBERS)


class FenixNumber(FenixWritableEntity, NumberEntity):
    """A writable numeric register."""

    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key)
        unit, device_class, step = NUMBERS[key]
        spec = WRITE_REGISTERS[key]
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        self._attr_native_step = step
        self._attr_native_min_value = spec.minimum
        self._attr_native_max_value = spec.maximum

    @property
    def native_value(self) -> float | None:
        """Return the value last read back from the station."""
        return self.coordinator.data.get(self._key)

    async def async_set_native_value(self, value: float) -> None:
        """Write the value."""
        await self._write(value)
