"""Config and options flow tests."""

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.data_entry_flow import FlowResultType

from custom_components.fenix_hes.const import (
    CONF_ALLOW_RISKY_WRITES,
    CONF_BAUDRATE,
    CONF_CONNECTION_TYPE,
    CONF_PARITY,
    CONF_SCAN_INTERVAL,
    CONF_SERIAL_PORT,
    CONF_SLAVE_ID,
    CONF_STOPBITS,
    DOMAIN,
)

TCP_INPUT = {CONF_HOST: "192.0.2.10", CONF_PORT: 502, CONF_SLAVE_ID: 2}


async def _start(hass, step):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.MENU
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": step}
    )


async def test_tcp_flow_creates_entry(hass, fake_client):
    result = await _start(hass, "tcp")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], TCP_INPUT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_CONNECTION_TYPE] == "tcp"
    assert result["options"][CONF_ALLOW_RISKY_WRITES] is False
    assert fake_client.closed


async def test_serial_flow_creates_entry(hass, fake_client):
    result = await _start(hass, "serial")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_SERIAL_PORT: "/dev/ttyUSB0",
            CONF_SLAVE_ID: 3,
            CONF_BAUDRATE: 115200,
            CONF_PARITY: "N",
            CONF_STOPBITS: 1,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_SERIAL_PORT] == "/dev/ttyUSB0"


async def test_cannot_connect(hass, fake_client):
    fake_client.connect_fails = True
    result = await _start(hass, "rtu_over_tcp")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], TCP_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_slave_id_one_is_rejected(hass, fake_client):
    import voluptuous as vol

    result = await _start(hass, "tcp")
    try:
        await hass.config_entries.flow.async_configure(
            result["flow_id"], {**TCP_INPUT, CONF_SLAVE_ID: 1}
        )
    except Exception as err:  # InvalidData wraps the schema error
        assert "slave_id" in str(err) or isinstance(err, vol.Invalid)
    else:
        raise AssertionError("Modbus ID 1 must be rejected")


async def test_duplicate_aborts(hass, fake_client, entry):
    entry.add_to_hass(hass)
    result = await _start(hass, "tcp")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], TCP_INPUT
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_options_flow(hass, fake_client, entry):
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_SCAN_INTERVAL: 30, CONF_ALLOW_RISKY_WRITES: True},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_SCAN_INTERVAL] == 30
    assert entry.options[CONF_ALLOW_RISKY_WRITES] is True
