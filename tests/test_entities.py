"""Setup, entity states, writes, diagnostics."""

from datetime import timedelta

import pytest
import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.fenix_hes.const import (
    CONF_ALLOW_RISKY_WRITES,
    DOMAIN,
)
from custom_components.fenix_hes.diagnostics import async_get_config_entry_diagnostics


async def _setup(hass, entry):
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _entity_id(hass, entry, platform, key):
    return er.async_get(hass).async_get_entity_id(
        platform, DOMAIN, f"{entry.entry_id}_{key}"
    )


async def _enable(hass, entry, platform, key):
    """Enable a disabled-by-default entity and reload."""
    registry = er.async_get(hass)
    entity_id = _entity_id(hass, entry, platform, key)
    registry.async_update_entity(entity_id, disabled_by=None)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    return entity_id


async def test_sensor_states(hass, fake_client, entry):
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED

    def state(key):
        return hass.states.get(_entity_id(hass, entry, "sensor", key))

    assert state("cha_ibat").state == "-100.0"
    assert state("cha_ibat").attributes["unit_of_measurement"] == "A"
    assert state("cha_soc").state == "64"
    assert state("pv_power").state == "3285"
    assert state("grid_power").state == "70"
    assert state("load_power").state == "600"
    assert state("status").state == "run"
    assert state("mode").state == "eco"
    assert state("spot_level_ui").state == "4"
    assert state("spot_level_ui").attributes["raw_value"] == 1183
    # disabled by default -> not in the state machine
    assert _entity_id(hass, entry, "sensor", "mppt1_t") is not None
    assert state("mppt1_t") is None


async def test_unknown_status_code_is_unknown_with_raw(hass, fake_client, entry):
    fake_client.set_value("status", 7)
    await _setup(hass, entry)
    state = hass.states.get(_entity_id(hass, entry, "sensor", "status"))
    assert state.state == "unknown"
    assert state.attributes["raw_value"] == 7


async def test_binary_sensors(hass, fake_client, entry):
    await _setup(hass, entry)

    def on(key):
        return hass.states.get(_entity_id(hass, entry, "binary_sensor", key)).state

    assert on("km1_info") == "on"
    assert on("km2_info") == "off"
    assert on("hdo1_info") == "on"
    assert on("hdo2_info") == "off"


async def test_write_entities_disabled_by_default(hass, fake_client, entry):
    await _setup(hass, entry)
    registry = er.async_get(hass)
    for platform, key in (
        ("number", "soc_lim_a"),
        ("switch", "par_switch"),
        ("select", "mode_setting"),
    ):
        entity_id = _entity_id(hass, entry, platform, key)
        assert registry.async_get(entity_id).disabled_by is not None
        assert hass.states.get(entity_id) is None


async def test_number_write_safe_register(hass, fake_client, entry):
    await _setup(hass, entry)
    entity_id = await _enable(hass, entry, "number", "soc_lim_a")
    assert hass.states.get(entity_id).state == "10"
    await hass.services.async_call(
        "number", "set_value", {"entity_id": entity_id, "value": 25}, blocking=True
    )
    assert fake_client.writes[-1] == (1000, [25])
    assert hass.states.get(entity_id).state == "25"


async def test_negative_scaled_write(hass, fake_client, entry):
    await _setup(hass, entry)
    entity_id = await _enable(hass, entry, "number", "curroutlimitminus")
    assert hass.states.get(entity_id).state == "-16.5"
    await hass.services.async_call(
        "number", "set_value", {"entity_id": entity_id, "value": -20.5}, blocking=True
    )
    assert fake_client.writes[-1] == (1022, [(-205) & 0xFFFF])


async def test_risky_switch_requires_opt_in(hass, fake_client, entry):
    await _setup(hass, entry)
    entity_id = await _enable(hass, entry, "switch", "par_switch")
    assert hass.states.get(entity_id).attributes["risky"] is True
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            "switch", "turn_off", {"entity_id": entity_id}, blocking=True
        )
    assert fake_client.writes == []

    hass.config_entries.async_update_entry(
        entry, options={**entry.options, CONF_ALLOW_RISKY_WRITES: True}
    )
    await hass.async_block_till_done()
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": entity_id}, blocking=True
    )
    assert fake_client.writes[-1] == (1007, [0])


async def test_select_mode(hass, fake_client, entry):
    await _setup(hass, entry)
    entity_id = await _enable(hass, entry, "select", "mode_setting")
    assert hass.states.get(entity_id).state == "eco"
    await hass.services.async_call(
        "select", "select_option", {"entity_id": entity_id, "option": "winter"},
        blocking=True,
    )  # fmt: skip
    assert fake_client.writes[-1] == (1006, [3])


async def test_external_grid_current_service(hass, fake_client, entry):
    await _setup(hass, entry)
    device = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, entry.entry_id)})
    data = {"device_id": device.id, "l1": 8.0, "l2": 7.6, "l3": 8.2}
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            DOMAIN, "set_external_grid_current", data, blocking=True
        )
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, CONF_ALLOW_RISKY_WRITES: True}
    )
    await hass.services.async_call(
        DOMAIN, "set_external_grid_current", data, blocking=True
    )
    # one 0x10 request, exactly as in the vendor example
    assert fake_client.writes == [(1016, [80, 76, 82])]


async def test_service_rejects_out_of_range(hass, fake_client, entry):
    await _setup(hass, entry)
    device = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, entry.entry_id)})
    with pytest.raises(vol.Invalid):
        await hass.services.async_call(
            DOMAIN,
            "set_external_grid_current",
            {"device_id": device.id, "l1": 500, "l2": 0, "l3": 0},
            blocking=True,
        )


async def test_optional_block_failure_keeps_main_data(hass, fake_client, entry):
    fake_client.failing_addresses = {68, 1000}
    await _setup(hass, entry)
    assert hass.states.get(_entity_id(hass, entry, "sensor", "cha_soc")).state == "64"
    assert (
        hass.states.get(_entity_id(hass, entry, "sensor", "spot_level_ui")).state
        == "unavailable"
    )


async def test_main_block_failure_makes_setup_retry(hass, fake_client, entry):
    fake_client.failing_addresses = {0}
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_entities_unavailable_after_poll_failure(hass, fake_client, entry):
    await _setup(hass, entry)
    entity_id = _entity_id(hass, entry, "sensor", "cha_soc")
    fake_client.connect_fails = True
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=11))
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == "unavailable"


async def test_diagnostics_redacts_host(hass, fake_client, entry):
    await _setup(hass, entry)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["config"]["host"] == "**REDACTED**"
    assert result["data"]["cha_soc"] == 64


async def test_unload(hass, fake_client, entry):
    await _setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED
    assert fake_client.closed
    assert not hass.services.has_service(DOMAIN, "set_external_grid_current")


async def test_dump_registers_service_and_diagnostics(hass, fake_client, entry):
    await _setup(hass, entry)
    device = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, entry.entry_id)})
    result = await hass.services.async_call(
        DOMAIN,
        "dump_registers",
        {"device_id": device.id},
        blocking=True,
        return_response=True,
    )
    registers = result["registers"]
    assert registers["36"] == 0xFC18  # cha_ibat
    assert "60" in registers  # undocumented gap is read
    assert "1000" in registers and "68" in registers
    assert fake_client.writes == []  # reads only
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["raw_registers"]["36"] == 0xFC18


async def test_dump_falls_back_to_single_registers(hass, fake_client, entry):
    await _setup(hass, entry)
    fake_client.failing_addresses = {58}
    dump = await entry.runtime_data.async_dump_registers()
    assert dump["58"].startswith("error")
    assert dump["59"] == 0
