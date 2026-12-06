# FENIX HES for Home Assistant

Unofficial Home Assistant integration for the **FENIX Group HES** battery storage /
hybrid station, using the Modbus register map v2.3 published by the vendor.

> **Disclaimer.** This project is **not affiliated with, endorsed by or supported by
> FENIX Group** (or AERS). "FENIX" and "HES" are their names. It was written from the
> vendor's public Modbus document and has **not yet been tested on a real device**.
> Writing to a battery system can change how your installation behaves. Use at your own
> risk; read [Writing](#writing-to-the-hes-risky) first.
> Vendor register documentation: <https://www.fenixgroup.cz/> / <https://www.aers.cz/> (ask the vendor for
> "Komunikační protokol Modbus stanice HES"). The PDF is not included here.

[Česky níže / Czech section below](#česky)

## Do I need extra hardware?

**Yes.** The HES exposes Modbus **RTU over RS-485 only** (D-SUB9 "RS-485" connector on the
front of the CHARGER module). There is no documented Ethernet / Modbus TCP. You need
either

* an **RS-485 ⇄ Ethernet gateway** (e.g. Elfin EW11, Waveshare RS485-to-ETH), or
* a **USB-RS-485 dongle** in the Home Assistant host,

plus a DB9 plug and a twisted pair. Defaults: **115200 Bd, 8N1**, Modbus ID **≥ 2**
(set via the vendor's MCU01 service app). Full wiring, gateway and station setup:
**[docs/hardware.md](docs/hardware.md)**.

## Installation

**HACS (custom repository):** HACS → ⋮ → *Custom repositories* → add this repository,
category *Integration* → install **FENIX HES** → restart Home Assistant.

**Manual:** copy `custom_components/fenix_hes` into your `config/custom_components/`
and restart.

Then *Settings → Devices & services → Add integration → FENIX HES*.

## Configuration (UI)

Choose how the HES is reached:

| Option | When |
| --- | --- |
| **Modbus TCP gateway** | gateway converts Modbus TCP ⇄ RTU. Host, port (502 / 8899…), Modbus ID |
| **RTU over TCP** | transparent serial bridge, raw RTU frames in TCP. Host, port, Modbus ID |
| **Serial port** | USB-RS-485 on the HA host. Port (`/dev/ttyUSB0` or `/dev/serial/by-id/...`), Modbus ID, baud (115200), parity (N), stop bits (1) |

The connection is tested by reading one register. Modbus ID 1 is rejected (the device
does not allow it). **Options** (⚙): scan interval (default 10 s, 2–3600) and
**Allow risky writes** (default off).

## Entities

* **Sensors** (power, voltage, current, temperature, SOC with proper device/state
  classes): MPPT1/2 (U, I, P, T), grid / load / inverter per phase (U, I, P), battery
  (SOC, U, I, P), charger/inverter heatsink temperatures, up to 6 battery packs (SOC,
  T), status, mode, spot level, device clock; plus derived sums **PV / grid / load /
  inverter power**. Less common ones (phase currents, temperatures, packs 3–6, clock)
  are disabled by default.
* **Binary sensors:** building connected to grid (KM1), inverter connected (KM2), low
  tariff (HDO1), feed-in prohibited (HDO2).
* **Writable (all disabled by default):** SOC limits A–H, power limits, grid export
  limit (number); mode UPS/ECO/WINTER (select); station ON/OFF, grid export, night
  tariff charging, direct charge/discharge, output/input limitation, AC coupling
  (switch).
* **Services:** `fenix_hes.set_external_grid_current` for `ExtGridCurrL1–L3` (risky, opt-in) and `fenix_hes.dump_registers` (read-only raw dump for debugging).

Signs follow the vendor document and are **not inverted**: grid power `+` = import, `-`
= export; battery power/current `+` = discharging, `-` = charging; inverter `+` =
output. For the Energy dashboard create template/helper sensors that split these by sign.
`status` / `mode` expose the raw code as attribute `raw_value`. The vendor lists only
RUN/OFF/SLEEP/ERR for status; other codes show as *unknown* with the raw value.

## Writing to the HES (risky)

* Every writable entity is **disabled by default** in the entity registry.
* Registers that switch the station or hand control over to you (**direct control**
  group, `par_switch`, external grid currents) are **risky**: they only work after you
  tick **Allow risky writes** in the integration options. Their attributes show
  `risky: true` and `control_group`.
* The vendor warns: the cloud app **aes.aers.cz can overwrite** the same registers;
  switch it off when controlling by Modbus. Values live in **volatile memory** and are
  lost on a power cycle. Autonomous-control registers need the HES in third-party
  control mode to take effect.
* `ExtGridCurrL1–L3` are an input to the HES regulation loop (external meter). Use the
  service from an automation that repeats it regularly (e.g. every few seconds) and
  make sure the values are correct and have the sign the HES expects.

```yaml
action: fenix_hes.set_external_grid_current
data:
  device_id: <your HES device>
  l1: 8.0
  l2: 7.6
  l3: 8.2
```

## Troubleshooting

| Symptom | Check |
| --- | --- |
| *Cannot connect* in the setup | IP/port reachable? Gateway is TCP **server**, firewall/VLAN OK? Only one TCP client at a time? Right connection type (conversion vs transparent)? |
| Connects but no/timeout answers | wrong **Modbus ID** (decimal here, hex in MCU01; 1 is not allowed), baud ≠ station setting, **A/B swapped** (swap, harmless), missing ground/termination, another master on the bus (MCU01, an old script) |
| Works with TCP gateway but garbage with *RTU over TCP* (or the reverse) | the other connection type; the gateway mode must match |
| Occasional CRC/timeout, entities flap to *unavailable* | add 120 Ω termination, shorten/shield the cable, increase scan interval, lower gateway frame gap issues |
| `Permission denied` on serial port | HA OS: use the add-on / `/dev/serial/by-id/…`; Docker: pass the device through |
| Written values reset | expected after a power cycle (volatile). Re-apply from an automation |
| Setting does nothing | HES not in third-party control mode, or cloud overwrote it |
| Some sensors *unavailable* | optional blocks (spot level, writable registers) not supported by your firmware; main block is mandatory |

See [Reporting issues / remote debugging](#reporting-issues--remote-debugging) for debug logs, diagnostics and the raw register dump.

## Reporting issues / remote debugging

When something does not work (or to help tune the register map), please send:

1. **Debug log.** Add to `configuration.yaml`, restart (or use *Settings → System → Logs →
   Enable debug logging* on the integration), reproduce the problem, then download the
   log from *Settings → System → Logs → Download full log*:

   ```yaml
   logger:
     default: warning
     logs:
       custom_components.fenix_hes: debug
       pymodbus: debug
   ```

2. **Diagnostics file.** *Settings → Devices & services → FENIX HES → ⋮ → Download
   diagnostics.* It contains the config (host / serial port redacted), options, decoded
   values **and a fresh raw register dump**.
3. **Raw register dump (optional, standalone).** *Developer tools → Actions →
   `fenix_hes.dump_registers`*, pick the device, *Perform action*. The response shows
   every register as a raw unsigned 16-bit word (e.g. `"36": 64536` is `0xFC18` = -1000
   = -100 A for `cha_Ibat`) and is also written to the log at INFO level. The dump
   covers addresses 0-57, the **undocumented 58-67**, 68 and 1000-1024. It uses only
   Modbus function 0x03 (read), never writes, so it is safe on a running system.
   Unreadable addresses show `error: ...`.
4. A description of what the station shows on its own display / in the cloud at the
   same moment (SOC, power), the HES firmware if you know it, your connection type
   and gateway model.

Please check the files for anything private before posting publicly (the diagnostics
redact the host; the log can contain your IP address).
Open issues at <https://github.com/PilarJ/ha-fenix-hes/issues>.

## Development

```bash
pip install -r requirements_test.txt ruff
pytest
ruff check . && ruff format --check .
```

Tests use a mocked Modbus client; no device is needed. The register map lives in
[`custom_components/fenix_hes/registers.py`](custom_components/fenix_hes/registers.py).

## Releasing

HACS installs the newest **regular** GitHub release (pre-releases are hidden), so every
version is published by tag:

1. Bump `version` in `custom_components/fenix_hes/manifest.json`, commit and push to `main`.
2. Tag and push: `git tag v0.1.1 && git push origin v0.1.1`.
3. The *Release* workflow fails if the tag and `manifest.json` version differ, otherwise
   it creates a regular release with generated notes.

## Known open points (need a real device)

* Descriptions in the vendor table carry typos (`mppt*_Iin` "[V]", `grid_P*` "[kW]"); units A / W are used.
* Status values beyond 1/2/3/55; meaning of the bit flags 1024–2047 in register 68 (only the documented lookup table is decoded).
* `lim_GridInMax`: documented as kW, 0.01 resolution, range 0–30000, interpreted as 0–300 kW.
* Whether unused battery packs report 0 or a sentinel value.

## License

MIT, see [LICENSE](LICENSE). Not affiliated with FENIX Group.

---

## Česky

Neoficiální integrace Home Assistantu pro **FENIX HES** přes Modbus (registry v2.3).
**Nijak nesouvisí s FENIX Group** a zatím **nebyla ověřena na reálné stanici**.

**Potřebuji další hardware? Ano.** HES má jen **RS-485 (Modbus RTU)** na D-SUB9
konektoru modulu CHARGER, Ethernet Modbus TCP dokument nepopisuje. Potřebujete buď
**převodník RS-485 ⇄ Ethernet** (Elfin EW11, Waveshare RS485 to ETH), nebo **USB-RS-485**
dongle v zařízení s HA. Parametry **115200 Bd 8N1**, Modbus ID **≥ 2** (nastaví se v
servisní aplikaci MCU01). Podrobný návod včetně zapojení, nastavení převodníku a
stanice: **[docs/hardware.md](docs/hardware.md#česky)**.

**Instalace:** HACS → vlastní repozitář (kategorie *Integration*) → FENIX HES → restart →
*Přidat integraci*. Zvolíte typ připojení (Modbus TCP brána / RTU přes TCP / sériový
port), adresu, Modbus ID a interval čtení.

**Hlášení chyb / ladění na dálku:** viz [Reporting issues / remote debugging](#reporting-issues--remote-debugging) – zapněte debug log pro `custom_components.fenix_hes`, stáhněte *Diagnostika* a případně spusťte službu `fenix_hes.dump_registers` (jen čtení, vypíše i nedokumentované registry 58–67).

**Zápis:** všechny zapisovatelné entity jsou ve výchozím stavu **vypnuté**. Rizikové
(přímé řízení, vypínač stanice, externí proud sítě) vyžadují v nastavení integrace
zaškrtnout **Povolit rizikové zápisy**. Cloud aes.aers.cz může stejné registry
přepisovat a zapsané hodnoty se po vypnutí stanice ztratí (viz výše).

Znaménka jsou dle výrobce: síť `+` odběr / `-` dodávka, baterie `+` vybíjení / `-` nabíjení.
