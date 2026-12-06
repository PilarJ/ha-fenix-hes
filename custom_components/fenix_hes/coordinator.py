"""Data update coordinator for the FENIX HES."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import FenixHesClient, FenixHesError
from .const import (
    CONF_ALLOW_RISKY_WRITES,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)
from .registers import (
    READ_BLOCKS,
    READ_REGISTERS,
    WRITE_BLOCK,
    WRITE_REGISTERS,
    decode_block,
    spot_level,
    to_signed,
    to_unsigned,
)

_LOGGER = logging.getLogger(__name__)

# (start, count) ranges for the raw dump; 58-67 are undocumented
DUMP_RANGES = ((0, 58), (58, 10), (68, 1), (1000, 25))

# derived key -> keys whose sum it is
DERIVED_SUMS: dict[str, tuple[str, ...]] = {
    "pv_power": ("mppt1_pin", "mppt2_pin"),
    "grid_power": ("grid_pl1", "grid_pl2", "grid_pl3"),
    "load_power": ("load_pl1", "load_pl2", "load_pl3"),
    "inverter_power": ("inv_pl1", "inv_pl2", "inv_pl3"),
}


class FenixHesCoordinator(DataUpdateCoordinator[dict[str, float]]):
    """Polls the station and performs writes."""

    config_entry: ConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, client: FenixHesClient
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                seconds=entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ),
        )
        self.client = client

    @property
    def allow_risky_writes(self) -> bool:
        """Whether the user opted in to risky writes."""
        return bool(self.config_entry.options.get(CONF_ALLOW_RISKY_WRITES, False))

    async def _async_update_data(self) -> dict[str, float]:
        data: dict[str, float] = {}
        plan = [(b, READ_REGISTERS) for b in READ_BLOCKS] + [
            (WRITE_BLOCK, WRITE_REGISTERS)
        ]
        for block, table in plan:
            try:
                words = await self.client.read_registers(block.start, block.count)
            except FenixHesError as err:
                if block.required:
                    raise UpdateFailed(str(err)) from err
                _LOGGER.debug("Optional block %s unavailable: %s", block.start, err)
                continue
            data.update(decode_block(block, words, table))
        for key, parts in DERIVED_SUMS.items():
            if all(part in data for part in parts):
                data[key] = sum(data[part] for part in parts)
        if "spot_level" in data:
            data["spot_level_ui"] = spot_level(int(data["spot_level"]))
        return data

    async def async_write(self, values: dict[str, float]) -> None:
        """Write named values (consecutive addresses go in one 0x10 request)."""
        items = sorted(
            ((WRITE_REGISTERS[key], key, value) for key, value in values.items()),
            key=lambda item: item[0].address,
        )
        for spec, key, value in items:
            if not spec.minimum <= value <= spec.maximum:
                raise HomeAssistantError(
                    f"{key}: {value} outside {spec.minimum}..{spec.maximum}"
                )
            if spec.risky and not self.allow_risky_writes:
                raise HomeAssistantError(
                    f"{key} is a risky register; enable 'Allow risky writes' in the "
                    "integration options first"
                )
        words = [to_unsigned(round(value * spec.divisor)) for spec, _, value in items]
        addresses = [spec.address for spec, _, _ in items]
        if addresses != list(range(addresses[0], addresses[0] + len(addresses))):
            raise HomeAssistantError("Registers to write must be consecutive")
        try:
            await self.client.write_registers(addresses[0], words)
        except FenixHesError as err:
            raise HomeAssistantError(str(err)) from err
        # Store what a read-back would return (same int/float typing as polling).
        written = {
            key: (raw if spec.divisor == 1 else round(raw / spec.divisor, 2))
            for (spec, key, _), raw in zip(
                items, (to_signed(word) for word in words), strict=True
            )
        }
        self.async_set_updated_data({**self.data, **written})

    async def async_dump_registers(self) -> dict[str, int | str]:
        """Read-only raw dump (function 0x03 only) for remote debugging.

        Covers the documented ranges plus the undocumented gap 58-67. Reading is
        side-effect free; a failing range is retried register by register and
        unreadable addresses are reported as an error string.
        """
        dump: dict[str, int | str] = {}
        for start, count in DUMP_RANGES:
            try:
                words = await self.client.read_registers(start, count)
                dump.update({str(start + i): w for i, w in enumerate(words)})
                continue
            except FenixHesError:
                pass
            for address in range(start, start + count):
                try:
                    dump[str(address)] = (await self.client.read_registers(address, 1))[
                        0
                    ]
                except FenixHesError as err:
                    dump[str(address)] = f"error: {err}"
        return dump
