"""Thin async Modbus client wrapper for the FENIX HES."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping
from typing import Any

from homeassistant.const import CONF_HOST, CONF_PORT
from pymodbus import FramerType
from pymodbus.client import AsyncModbusSerialClient, AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException

from .const import (
    CONF_BAUDRATE,
    CONF_CONNECTION_TYPE,
    CONF_PARITY,
    CONF_SERIAL_PORT,
    CONF_SLAVE_ID,
    CONF_STOPBITS,
    CONNECTION_RTU_OVER_TCP,
    CONNECTION_SERIAL,
)

_LOGGER = logging.getLogger(__name__)

REQUEST_TIMEOUT = 3
REQUEST_RETRIES = 2


class FenixHesError(Exception):
    """Communication with the HES failed."""


class FenixHesClient:
    """Serialises Modbus requests to one station and handles reconnects."""

    def __init__(self, client: Any, slave_id: int) -> None:
        self._client = client
        self._slave_id = slave_id
        self._lock = asyncio.Lock()

    @classmethod
    def from_config(cls, config: Mapping[str, Any]) -> FenixHesClient:
        """Build a client from config entry data."""
        connection_type = config[CONF_CONNECTION_TYPE]
        common = {"timeout": REQUEST_TIMEOUT, "retries": REQUEST_RETRIES}
        if connection_type == CONNECTION_SERIAL:
            client: Any = AsyncModbusSerialClient(
                config[CONF_SERIAL_PORT],
                framer=FramerType.RTU,
                baudrate=config[CONF_BAUDRATE],
                bytesize=8,
                parity=config[CONF_PARITY],
                stopbits=config[CONF_STOPBITS],
                **common,
            )
        else:
            framer = (
                FramerType.RTU
                if connection_type == CONNECTION_RTU_OVER_TCP
                else FramerType.SOCKET
            )
            client = AsyncModbusTcpClient(
                config[CONF_HOST], port=config[CONF_PORT], framer=framer, **common
            )
        return cls(client, config[CONF_SLAVE_ID])

    async def _ensure_connected(self) -> None:
        if not self._client.connected:
            await self._client.connect()
        if not self._client.connected:
            raise FenixHesError("Cannot connect to the Modbus endpoint")

    async def _call(self, method: str, *args: Any, **kwargs: Any) -> Any:
        async with self._lock:
            try:
                await self._ensure_connected()
                response = await getattr(self._client, method)(
                    *args, device_id=self._slave_id, **kwargs
                )
            except (ModbusException, OSError, TimeoutError) as err:
                self._client.close()
                raise FenixHesError(f"{method} failed: {err}") from err
            if response.isError():
                # A protocol-level error (e.g. illegal address) leaves the link usable.
                raise FenixHesError(f"{method} returned error: {response}")
            return response

    async def read_registers(self, address: int, count: int) -> list[int]:
        """Read holding registers (function 0x03)."""
        response = await self._call("read_holding_registers", address, count=count)
        if len(response.registers) != count:
            raise FenixHesError("Unexpected number of registers in response")
        return list(response.registers)

    async def write_registers(self, address: int, values: list[int]) -> None:
        """Write one (0x06) or several consecutive (0x10) registers."""
        if len(values) == 1:
            await self._call("write_register", address, values[0])
        else:
            await self._call("write_registers", address, values)

    async def close(self) -> None:
        """Close the connection."""
        async with self._lock:
            self._client.close()
