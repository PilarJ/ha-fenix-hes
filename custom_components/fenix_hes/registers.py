"""Register map of the FENIX HES station.

Derived from the vendor document "Komunikační protokol Modbus stanice HES",
register table v2.3 (the vendor PDF is not redistributed here). Addresses are
zero-based protocol addresses as printed in the document. All registers are
int16; values are signed and scaled by ``divisor`` (raw / divisor).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

# --- Read-only registers (function 0x03) ------------------------------------

# key -> (address, divisor)
READ_REGISTERS: dict[str, tuple[int, int]] = {
    "mppt1_uin": (0, 1),
    "mppt1_iin": (1, 10),
    "mppt1_pin": (2, 1),
    "mppt1_t": (3, 1),
    "mppt2_uin": (4, 1),
    "mppt2_iin": (5, 10),
    "mppt2_pin": (6, 1),
    "mppt2_t": (7, 1),
    "grid_ul1": (8, 1),
    "grid_ul2": (9, 1),
    "grid_ul3": (10, 1),
    "grid_il1": (11, 10),
    "grid_il2": (12, 10),
    "grid_il3": (13, 10),
    "grid_pl1": (14, 1),
    "grid_pl2": (15, 1),
    "grid_pl3": (16, 1),
    "load_ul1": (17, 1),
    "load_ul2": (18, 1),
    "load_ul3": (19, 1),
    "load_il1": (20, 10),
    "load_il2": (21, 10),
    "load_il3": (22, 10),
    "load_pl1": (23, 1),
    "load_pl2": (24, 1),
    "load_pl3": (25, 1),
    "inv_us": (26, 1),
    "inv_il1": (27, 10),
    "inv_il2": (28, 10),
    "inv_il3": (29, 10),
    "inv_pl1": (30, 1),
    "inv_pl2": (31, 1),
    "inv_pl3": (32, 1),
    "inv_t": (33, 1),
    "cha_soc": (34, 1),
    "cha_ubat": (35, 1),
    "cha_ibat": (36, 10),
    "cha_pbat": (37, 1),
    "cha_t": (38, 1),
    "bms1_soc": (39, 1),
    "bms1_t": (40, 10),
    "bms2_soc": (41, 1),
    "bms2_t": (42, 10),
    "bms3_soc": (43, 1),
    "bms3_t": (44, 10),
    "bms4_soc": (45, 1),
    "bms4_t": (46, 10),
    "bms5_soc": (47, 1),
    "bms5_t": (48, 10),
    "bms6_soc": (49, 1),
    "bms6_t": (50, 10),
    "datetime": (51, 1),
    "status": (52, 1),
    "mode": (53, 1),
    "km1_info": (54, 1),
    "km2_info": (55, 1),
    "hdo1_info": (56, 1),
    "hdo2_info": (57, 1),
    "spot_level": (68, 1),
}


@dataclass(frozen=True, slots=True)
class ReadBlock:
    """A contiguous range read with one request."""

    start: int
    count: int
    required: bool = True


# Addresses 58-67 are not documented, so they are never read.
READ_BLOCKS: tuple[ReadBlock, ...] = (
    ReadBlock(0, 58),
    ReadBlock(68, 1, required=False),
)

# --- Read/write registers (functions 0x03, 0x06, 0x10) ----------------------


class WriteGroup(StrEnum):
    """Register groups as colour-coded in table 6 of the vendor document."""

    AUTONOMOUS = "autonomous"  # analogue of cloud control; needs 3rd-party mode
    DIRECT = "direct"  # switches HES to direct control (autonomous logic stops)
    MULTI_POINT = "multi_point"  # cooperation with data from other meters
    SPOT = "spot"  # limits for spot-market trading


@dataclass(frozen=True, slots=True)
class WriteRegister:
    """A writable (and readable) holding register."""

    address: int
    divisor: int  # raw = round(value * divisor)
    minimum: float
    maximum: float
    group: WriteGroup
    risky: bool = False  # requires the "allow risky writes" option


A = WriteGroup.AUTONOMOUS
D = WriteGroup.DIRECT
M = WriteGroup.MULTI_POINT
S = WriteGroup.SPOT

WRITE_REGISTERS: dict[str, WriteRegister] = {
    "soc_lim_a": WriteRegister(1000, 1, 0, 100, A),
    "soc_lim_b": WriteRegister(1001, 1, 0, 100, A),
    "soc_lim_c": WriteRegister(1002, 1, 0, 100, A),
    "soc_lim_d": WriteRegister(1003, 1, 0, 100, A),
    "soc_lim_e": WriteRegister(1004, 1, 0, 100, A),
    "soc_lim_f": WriteRegister(1005, 1, 0, 100, A),
    "mode_setting": WriteRegister(1006, 1, 1, 3, A),
    "par_switch": WriteRegister(1007, 1, 0, 1, A, risky=True),
    "par_gridoverflow": WriteRegister(1008, 1, 0, 1, A),
    "par_hdo": WriteRegister(1009, 1, 0, 1, A),
    "limitation_out": WriteRegister(1010, 1, 0, 1, D, risky=True),
    "limitation_in": WriteRegister(1011, 1, 0, 1, D, risky=True),
    "par_uvybijenidositeen": WriteRegister(1012, 1, 0, 1, D, risky=True),
    "lim_fvybijenidositeperc": WriteRegister(1013, 1, 0, 100, D, risky=True),
    "par_unabijenizesiteen": WriteRegister(1014, 1, 0, 1, D, risky=True),
    "lim_fnabijenizesiteperc": WriteRegister(1015, 1, 0, 100, D, risky=True),
    "extgridcurrl1": WriteRegister(1016, 10, -100, 100, M, risky=True),
    "extgridcurrl2": WriteRegister(1017, 10, -100, 100, M, risky=True),
    "extgridcurrl3": WriteRegister(1018, 10, -100, 100, M, risky=True),
    "soc_lim_g": WriteRegister(1019, 1, 0, 100, S),
    "soc_lim_h": WriteRegister(1020, 1, 0, 100, S),
    "curroutlimitplus": WriteRegister(1021, 10, 0, 200, M),
    "curroutlimitminus": WriteRegister(1022, 10, -200, 0, M),
    "par_accenable": WriteRegister(1023, 1, 0, 1, D, risky=True),
    "lim_gridinmax": WriteRegister(1024, 100, 0, 300, D, risky=True),
}

WRITE_BLOCK = ReadBlock(1000, 25, required=False)
EXT_GRID_KEYS = ("extgridcurrl1", "extgridcurrl2", "extgridcurrl3")

# --- Enumerations -------------------------------------------------------------

# Document lists "1 = RUN, 2 = OFF, 3 = SLEEP…, 55 = ERR" - the list is open-ended.
STATUS_MAP: dict[int, str] = {1: "run", 2: "off", 3: "sleep", 55: "error"}
MODE_MAP: dict[int, str] = {1: "ups", 2: "eco", 3: "winter"}

# Table 4: spot control code (register 68) -> UI level.
SPOT_CODE_TO_LEVEL: dict[int, int] = {
    1247: 5,
    1183: 4, 1182: 4, 1180: 4,
    1167: 3, 1166: 3, 1164: 3,
    1055: 2, 1054: 2, 1052: 2,
    1567: 1, 1566: 1, 1564: 1,
}  # fmt: skip


def to_signed(raw: int) -> int:
    """Convert an unsigned 16-bit register word to int16."""
    return raw - 0x10000 if raw >= 0x8000 else raw


def to_unsigned(value: int) -> int:
    """Convert an int16 to the unsigned 16-bit word sent on the wire."""
    return value & 0xFFFF


def decode_block(block: ReadBlock, words: list[int], table: dict) -> dict[str, float]:
    """Decode the registers of ``table`` that fall inside ``block``."""
    values: dict[str, float] = {}
    for key, spec in table.items():
        address, divisor = (
            (spec.address, spec.divisor) if isinstance(spec, WriteRegister) else spec
        )
        if block.start <= address < block.start + block.count:
            signed = to_signed(words[address - block.start])
            values[key] = signed if divisor == 1 else round(signed / divisor, 2)
    return values


def decode_clock(raw: int) -> str:
    """Decode the device clock: UTC, high byte hours, low byte minutes."""
    return f"{(raw >> 8) & 0xFF:02d}:{raw & 0xFF:02d}"


def spot_level(code: int) -> int | None:
    """Map the spot register to a UI level 0-5, or None for unknown codes."""
    if code == 0:
        return 0
    if 1 <= code <= 5:
        return code
    return SPOT_CODE_TO_LEVEL.get(code)
