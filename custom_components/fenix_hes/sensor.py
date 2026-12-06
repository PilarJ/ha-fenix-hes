"""Sensors for the FENIX HES."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfPower,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import FenixHesConfigEntry
from .entity import FenixHesEntity
from .registers import MODE_MAP, STATUS_MAP, decode_clock

_M = SensorStateClass.MEASUREMENT
_V = (SensorDeviceClass.VOLTAGE, UnitOfElectricPotential.VOLT)
_A = (SensorDeviceClass.CURRENT, UnitOfElectricCurrent.AMPERE)
_W = (SensorDeviceClass.POWER, UnitOfPower.WATT)
_T = (SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS)
_SOC = (SensorDeviceClass.BATTERY, PERCENTAGE)


@dataclass(frozen=True, kw_only=True)
class FenixSensorDescription(SensorEntityDescription):
    """Sensor description with an optional value converter."""

    convert: Callable[[float], str | float | None] | None = None
    raw_attribute: bool = False


def _num(
    key: str, kind: tuple, *, enabled: bool = True, precision: int | None = None
) -> FenixSensorDescription:
    device_class, unit = kind
    return FenixSensorDescription(
        key=key,
        translation_key=key,
        device_class=device_class,
        native_unit_of_measurement=unit,
        state_class=_M,
        entity_registry_enabled_default=enabled,
        suggested_display_precision=precision,
    )


def _build() -> tuple[FenixSensorDescription, ...]:
    sensors: list[FenixSensorDescription] = []
    for n in (1, 2):
        sensors += [
            _num(f"mppt{n}_uin", _V),
            _num(f"mppt{n}_iin", _A, precision=1),
            _num(f"mppt{n}_pin", _W),
            _num(f"mppt{n}_t", _T, enabled=False),
        ]
    for prefix in ("grid", "load"):
        for ph in (1, 2, 3):
            sensors += [
                _num(f"{prefix}_ul{ph}", _V),
                _num(f"{prefix}_il{ph}", _A, enabled=False, precision=1),
                _num(f"{prefix}_pl{ph}", _W),
            ]
    sensors.append(_num("inv_us", _V, enabled=False))
    for ph in (1, 2, 3):
        sensors += [
            _num(f"inv_il{ph}", _A, enabled=False, precision=1),
            _num(f"inv_pl{ph}", _W),
        ]
    sensors += [
        _num("inv_t", _T, enabled=False),
        _num("cha_soc", _SOC),
        _num("cha_ubat", _V),
        _num("cha_ibat", _A, precision=1),
        _num("cha_pbat", _W),
        _num("cha_t", _T, enabled=False),
    ]
    for n in range(1, 7):
        sensors += [
            _num(f"bms{n}_soc", _SOC, enabled=n <= 2),
            _num(f"bms{n}_t", _T, enabled=False),
        ]
    for key in ("pv_power", "grid_power", "load_power", "inverter_power"):
        sensors.append(_num(key, _W))
    sensors += [
        FenixSensorDescription(
            key="status",
            translation_key="status",
            device_class=SensorDeviceClass.ENUM,
            options=sorted(set(STATUS_MAP.values())),
            convert=lambda v: STATUS_MAP.get(int(v)),
            raw_attribute=True,
        ),
        FenixSensorDescription(
            key="mode",
            translation_key="mode",
            device_class=SensorDeviceClass.ENUM,
            options=sorted(set(MODE_MAP.values())),
            convert=lambda v: MODE_MAP.get(int(v)),
            raw_attribute=True,
        ),
        FenixSensorDescription(
            key="datetime",
            translation_key="datetime",
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=False,
            convert=lambda v: decode_clock(int(v) & 0xFFFF),
        ),
        FenixSensorDescription(
            key="spot_level_ui",
            translation_key="spot_level",
            state_class=_M,
            raw_attribute=True,
        ),
    ]
    return tuple(sensors)


SENSORS = _build()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FenixHesConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(FenixSensor(coordinator, desc) for desc in SENSORS)


class FenixSensor(FenixHesEntity, SensorEntity):
    """A value read from the station."""

    entity_description: FenixSensorDescription

    def __init__(self, coordinator, description: FenixSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description
        self._attr_translation_key = description.translation_key

    @property
    def native_value(self) -> str | float | None:
        """Return the converted value."""
        value = self.coordinator.data.get(self._key)
        if value is None:
            return None
        convert = self.entity_description.convert
        return convert(value) if convert else value

    @property
    def extra_state_attributes(self) -> dict[str, float] | None:
        """Expose the raw register value for open-ended enumerations."""
        if self.entity_description.raw_attribute:
            raw_key = "spot_level" if self._key == "spot_level_ui" else self._key
            raw = self.coordinator.data.get(raw_key)
            return {"raw_value": raw} if raw is not None else None
        return None
