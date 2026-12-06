"""FENIX HES integration (unofficial, not affiliated with FENIX Group)."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr

from .client import FenixHesClient
from .const import DOMAIN, SERVICE_DUMP_REGISTERS, SERVICE_SET_EXTERNAL_GRID_CURRENT
from .coordinator import FenixHesCoordinator
from .registers import EXT_GRID_KEYS, WRITE_REGISTERS

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]

type FenixHesConfigEntry = ConfigEntry[FenixHesCoordinator]

_ext = WRITE_REGISTERS["extgridcurrl1"]
DUMP_SCHEMA = vol.Schema({vol.Required("device_id"): cv.string})
SET_EXT_CURRENT_SCHEMA = vol.Schema(
    {
        vol.Required("device_id"): cv.string,
        **{
            vol.Required(f"l{phase}"): vol.All(
                vol.Coerce(float), vol.Range(min=_ext.minimum, max=_ext.maximum)
            )
            for phase in (1, 2, 3)
        },
    }
)


async def async_setup_entry(hass: HomeAssistant, entry: FenixHesConfigEntry) -> bool:
    """Set up a station from a config entry."""
    client = FenixHesClient.from_config(entry.data)
    coordinator = FenixHesCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    entry.async_on_unload(entry.add_update_listener(_async_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    if not hass.services.has_service(DOMAIN, SERVICE_SET_EXTERNAL_GRID_CURRENT):
        hass.services.async_register(
            DOMAIN,
            SERVICE_SET_EXTERNAL_GRID_CURRENT,
            _async_set_external_current,
            schema=SET_EXT_CURRENT_SCHEMA,
        )
        hass.services.async_register(
            DOMAIN,
            SERVICE_DUMP_REGISTERS,
            _async_dump_registers,
            schema=DUMP_SCHEMA,
            supports_response=SupportsResponse.ONLY,
        )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: FenixHesConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.client.close()
        if not hass.config_entries.async_loaded_entries(DOMAIN):
            hass.services.async_remove(DOMAIN, SERVICE_SET_EXTERNAL_GRID_CURRENT)
            hass.services.async_remove(DOMAIN, SERVICE_DUMP_REGISTERS)
    return unloaded


async def _async_reload(hass: HomeAssistant, entry: FenixHesConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


def _loaded_entry(call: ServiceCall) -> FenixHesConfigEntry:
    """Resolve the loaded FENIX HES config entry for a device_id."""
    device = dr.async_get(call.hass).async_get(call.data["device_id"])
    entry = next(
        (
            call.hass.config_entries.async_get_entry(entry_id)
            for entry_id in (device.config_entries if device else ())
            if (candidate := call.hass.config_entries.async_get_entry(entry_id))
            and candidate.domain == DOMAIN
        ),
        None,
    )
    if entry is None or entry.state.value != "loaded":
        raise HomeAssistantError("Device is not a loaded FENIX HES entry")
    return entry


async def _async_set_external_current(call: ServiceCall) -> None:
    """Write the externally measured grid currents (ExtGridCurrL1-L3)."""
    entry = _loaded_entry(call)
    values = {key: call.data[f"l{i}"] for i, key in enumerate(EXT_GRID_KEYS, 1)}
    await entry.runtime_data.async_write(values)


async def _async_dump_registers(call: ServiceCall) -> dict[str, Any]:
    """Return (and log) a read-only raw register dump for remote debugging."""
    coordinator = _loaded_entry(call).runtime_data
    dump = await coordinator.async_dump_registers()
    _LOGGER.info("Raw register dump: %s", dump)
    return {"registers": dump}
