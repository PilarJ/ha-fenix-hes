"""Config and options flow for the FENIX HES."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import callback
from homeassistant.helpers import selector

from .client import FenixHesClient, FenixHesError
from .const import (
    CONF_ALLOW_RISKY_WRITES,
    CONF_BAUDRATE,
    CONF_CONNECTION_TYPE,
    CONF_PARITY,
    CONF_SCAN_INTERVAL,
    CONF_SERIAL_PORT,
    CONF_SLAVE_ID,
    CONF_STOPBITS,
    CONNECTION_RTU_OVER_TCP,
    CONNECTION_SERIAL,
    CONNECTION_TCP,
    CONNECTION_TYPES,
    DEFAULT_BAUDRATE,
    DEFAULT_PARITY,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SLAVE_ID,
    DEFAULT_STOPBITS,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MAX_SLAVE_ID,
    MIN_SCAN_INTERVAL,
    MIN_SLAVE_ID,
)

_LOGGER = logging.getLogger(__name__)

STATUS_REGISTER = 52  # always present; used as connection probe

_SLAVE = vol.All(vol.Coerce(int), vol.Range(min=MIN_SLAVE_ID, max=MAX_SLAVE_ID))
_SCAN = vol.All(
    vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)
)


def _network_schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_HOST, default=defaults.get(CONF_HOST, "")): str,
            vol.Required(CONF_PORT, default=defaults.get(CONF_PORT, DEFAULT_PORT)): int,
            vol.Required(
                CONF_SLAVE_ID, default=defaults.get(CONF_SLAVE_ID, DEFAULT_SLAVE_ID)
            ): _SLAVE,
        }
    )


def _serial_schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_SERIAL_PORT, default=defaults.get(CONF_SERIAL_PORT, "")
            ): str,
            vol.Required(
                CONF_SLAVE_ID, default=defaults.get(CONF_SLAVE_ID, DEFAULT_SLAVE_ID)
            ): _SLAVE,
            vol.Required(
                CONF_BAUDRATE, default=defaults.get(CONF_BAUDRATE, DEFAULT_BAUDRATE)
            ): vol.Coerce(int),
            vol.Required(
                CONF_PARITY, default=defaults.get(CONF_PARITY, DEFAULT_PARITY)
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(options=["N", "E", "O"])
            ),
            vol.Required(
                CONF_STOPBITS, default=defaults.get(CONF_STOPBITS, DEFAULT_STOPBITS)
            ): vol.In([1, 2]),
        }
    )


class FenixHesConfigFlow(ConfigFlow, domain=DOMAIN):
    """UI setup."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose how the HES is reached."""
        return self.async_show_menu(step_id="user", menu_options=CONNECTION_TYPES)

    async def async_step_tcp(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Modbus TCP gateway."""
        return await self._connection_step(CONNECTION_TCP, "tcp", user_input)

    async def async_step_rtu_over_tcp(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Transparent RTU-over-TCP bridge."""
        return await self._connection_step(
            CONNECTION_RTU_OVER_TCP, "rtu_over_tcp", user_input
        )

    async def async_step_serial(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Local serial port."""
        return await self._connection_step(CONNECTION_SERIAL, "serial", user_input)

    async def _connection_step(
        self, connection_type: str, step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {CONF_CONNECTION_TYPE: connection_type, **user_input}
            endpoint = (
                user_input[CONF_SERIAL_PORT]
                if connection_type == CONNECTION_SERIAL
                else f"{user_input[CONF_HOST]}:{user_input[CONF_PORT]}"
            )
            await self.async_set_unique_id(f"{endpoint}/{user_input[CONF_SLAVE_ID]}")
            self._abort_if_unique_id_configured()
            if await _async_probe(data):
                return self.async_create_entry(
                    title=f"FENIX HES ({endpoint})",
                    data=data,
                    options={
                        CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL,
                        CONF_ALLOW_RISKY_WRITES: False,
                    },
                )
            errors["base"] = "cannot_connect"
        defaults = user_input or {}
        schema = (
            _serial_schema(defaults)
            if connection_type == CONNECTION_SERIAL
            else _network_schema(defaults)
        )
        return self.async_show_form(step_id=step_id, data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: Any) -> OptionsFlow:
        """Return the options flow."""
        return FenixHesOptionsFlow()


async def _async_probe(data: dict[str, Any]) -> bool:
    """Try to read one register from the station."""
    client = FenixHesClient.from_config(data)
    try:
        await client.read_registers(STATUS_REGISTER, 1)
    except FenixHesError as err:
        _LOGGER.debug("Connection probe failed: %s", err)
        return False
    finally:
        await client.close()
    return True


class FenixHesOptionsFlow(OptionsFlow):
    """Scan interval and the risky-writes opt-in."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Edit options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        options = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): _SCAN,
                vol.Required(
                    CONF_ALLOW_RISKY_WRITES,
                    default=options.get(CONF_ALLOW_RISKY_WRITES, False),
                ): bool,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
