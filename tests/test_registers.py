"""Pure-logic tests for the register map (no Home Assistant needed)."""

from custom_components.fenix_hes.registers import (
    READ_BLOCKS,
    READ_REGISTERS,
    WRITE_BLOCK,
    WRITE_REGISTERS,
    ReadBlock,
    decode_block,
    decode_clock,
    spot_level,
    to_signed,
    to_unsigned,
)


def test_vendor_example_battery_current():
    """Vendor doc 6.1: raw FC18 at address 0x24 -> -1000 -> -100 A."""
    assert READ_REGISTERS["cha_ibat"] == (0x24, 10)
    block = ReadBlock(0x24, 1)
    assert decode_block(block, [0xFC18], READ_REGISTERS) == {"cha_ibat": -100.0}


def test_vendor_example_external_current_words():
    """Vendor doc 7.1: 8.0 / 7.6 / 8.2 A -> 80 / 76 / 82 at 0x03F8..."""
    assert WRITE_REGISTERS["extgridcurrl1"].address == 0x03F8
    assert [
        round(v * WRITE_REGISTERS["extgridcurrl1"].divisor) for v in (8.0, 7.6, 8.2)
    ] == [80, 76, 82]


def test_int16_round_trip():
    assert to_signed(0xFFFF) == -1
    assert to_signed(0x7FFF) == 32767
    assert to_unsigned(-1000) == 0xFC18


def test_addresses_are_unique_and_inside_blocks():
    read_addresses = [a for a, _ in READ_REGISTERS.values()]
    assert len(read_addresses) == len(set(read_addresses))
    for address in read_addresses:
        assert any(b.start <= address < b.start + b.count for b in READ_BLOCKS)
    write_addresses = [s.address for s in WRITE_REGISTERS.values()]
    assert len(write_addresses) == len(set(write_addresses))
    # every address 1000..1024 is documented exactly once
    assert sorted(write_addresses) == list(range(1000, 1025))
    assert WRITE_BLOCK.start == 1000 and WRITE_BLOCK.count == 25


def test_undocumented_gap_is_not_read():
    for block in READ_BLOCKS:
        assert not any(
            58 <= a < 68 for a in range(block.start, block.start + block.count)
        )


def test_clock_decoding():
    assert decode_clock(0x0D1E) == "13:30"
    assert decode_clock(0x0000) == "00:00"


def test_spot_level_mapping():
    assert spot_level(0) == 0
    assert spot_level(3) == 3
    assert spot_level(1247) == 5
    assert spot_level(1566) == 1
    assert spot_level(1999) is None


def test_ranges_match_vendor_table():
    assert (
        WRITE_REGISTERS["curroutlimitminus"].minimum,
        WRITE_REGISTERS["curroutlimitminus"].maximum,
    ) == (-200, 0)
    assert WRITE_REGISTERS["lim_gridinmax"].divisor == 100
    assert WRITE_REGISTERS["mode_setting"].minimum == 1
