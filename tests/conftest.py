"""Shared fixtures: a fake Modbus client backed by a register dictionary."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant.const import CONF_HOST, CONF_PORT
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fenix_hes.client import FenixHesError
from custom_components.fenix_hes.const import (
    CONF_ALLOW_RISKY_WRITES,
    CONF_CONNECTION_TYPE,
    CONF_SCAN_INTERVAL,
    CONF_SLAVE_ID,
    CONNECTION_TCP,
    DOMAIN,
)
from custom_components.fenix_hes.registers import (
    READ_REGISTERS,
    WRITE_REGISTERS,
    to_unsigned,
)


class FakeClient:
    """Stands in for FenixHesClient; unknown registers read as 0."""

    def __init__(self) -> None:
        self.words: dict[int, int] = {}
        self.failing_addresses: set[int] = set()
        self.connect_fails = False
        self.writes: list[tuple[int, list[int]]] = []
        self.closed = False

    def set_value(self, key: str, value: float) -> None:
        """Store a human value (scaled) in the right register."""
        if key in READ_REGISTERS:
            address, divisor = READ_REGISTERS[key]
        else:
            spec = WRITE_REGISTERS[key]
            address, divisor = spec.address, spec.divisor
        self.words[address] = to_unsigned(round(value * divisor))

    async def read_registers(self, address: int, count: int) -> list[int]:
        if self.connect_fails or address in self.failing_addresses:
            raise FenixHesError("boom")
        return [self.words.get(address + i, 0) for i in range(count)]

    async def write_registers(self, address: int, values: list[int]) -> None:
        if self.connect_fails:
            raise FenixHesError("boom")
        self.writes.append((address, values))
        for offset, word in enumerate(values):
            self.words[address + offset] = word

    async def close(self) -> None:
        self.closed = True


SAMPLE = {
    "mppt1_uin": 350, "mppt1_iin": 5.5, "mppt1_pin": 1925,
    "mppt2_uin": 340, "mppt2_iin": 4.0, "mppt2_pin": 1360,
    "grid_pl1": 100, "grid_pl2": -50, "grid_pl3": 20,
    "load_pl1": 300, "load_pl2": 200, "load_pl3": 100,
    "inv_pl1": 10, "inv_pl2": 20, "inv_pl3": 30,
    "cha_soc": 64, "cha_ubat": 400, "cha_ibat": -100.0, "cha_pbat": -40000,
    "bms1_t": 23.5, "status": 1, "mode": 2,
    "km1_info": 1, "km2_info": 0, "hdo1_info": 1, "hdo2_info": 0,
    "spot_level": 1183,
    "soc_lim_a": 10, "mode_setting": 2, "par_switch": 1, "limitation_out": 0,
    "curroutlimitminus": -16.5, "lim_gridinmax": 5.5,
}  # fmt: skip


@pytest.fixture(autouse=True)
def _enable_custom_integrations(enable_custom_integrations):
    """Allow loading custom_components in every test."""


@pytest.fixture
def fake_client():
    """Patch client construction everywhere and return the shared fake."""
    client = FakeClient()
    for key, value in SAMPLE.items():
        client.set_value(key, value)
    with (
        patch(
            "custom_components.fenix_hes.FenixHesClient.from_config",
            return_value=client,
        ),
        patch(
            "custom_components.fenix_hes.config_flow.FenixHesClient.from_config",
            return_value=client,
        ),
    ):
        yield client


@pytest.fixture
def entry() -> MockConfigEntry:
    """A TCP config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_CONNECTION_TYPE: CONNECTION_TCP,
            CONF_HOST: "192.0.2.10",
            CONF_PORT: 502,
            CONF_SLAVE_ID: 2,
        },
        options={CONF_SCAN_INTERVAL: 10, CONF_ALLOW_RISKY_WRITES: False},
        unique_id="192.0.2.10:502/2",
    )
