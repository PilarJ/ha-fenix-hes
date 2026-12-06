"""Shared base for entities backed by a writable register."""

from __future__ import annotations

from homeassistant.helpers.entity import EntityCategory

from .coordinator import FenixHesCoordinator
from .entity import FenixHesEntity
from .registers import WRITE_REGISTERS


class FenixWritableEntity(FenixHesEntity):
    """Disabled by default; risky registers need an explicit opt-in."""

    _attr_entity_registry_enabled_default = False
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: FenixHesCoordinator, key: str) -> None:
        super().__init__(coordinator, key)
        self._spec = WRITE_REGISTERS[key]

    @property
    def extra_state_attributes(self) -> dict[str, str | bool]:
        """Tell users which control group a register belongs to and its risk."""
        return {"control_group": self._spec.group.value, "risky": self._spec.risky}

    async def _write(self, value: float) -> None:
        await self.coordinator.async_write({self._key: value})
