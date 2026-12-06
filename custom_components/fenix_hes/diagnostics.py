"""Diagnostics for the FENIX HES."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from . import FenixHesConfigEntry
from .const import CONF_SERIAL_PORT

TO_REDACT = {CONF_HOST, CONF_SERIAL_PORT}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: FenixHesConfigEntry
) -> dict[str, Any]:
    """Return config and the last decoded register snapshot."""
    coordinator = entry.runtime_data
    return {
        "config": async_redact_data(dict(entry.data), TO_REDACT),
        "options": dict(entry.options),
        "last_update_success": coordinator.last_update_success,
        "data": coordinator.data,
        # Live read-only dump (function 0x03), includes undocumented 58-67.
        "raw_registers": await coordinator.async_dump_registers(),
    }
