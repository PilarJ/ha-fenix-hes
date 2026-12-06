"""Base entity for the FENIX HES."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, MODEL
from .coordinator import FenixHesCoordinator


class FenixHesEntity(CoordinatorEntity[FenixHesCoordinator]):
    """Entity backed by one key of the coordinator data."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: FenixHesCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._key = key
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer=MANUFACTURER,
            model=MODEL,
            name="FENIX HES",
        )

    @property
    def available(self) -> bool:
        """Unavailable when the last poll failed or the register was not read."""
        return super().available and self._key in self.coordinator.data
