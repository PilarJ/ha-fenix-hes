# Hardware and wiring / Hardware a zapojení

English first, česky níže ([jump to Czech](#česky)).

> **Disclaimer:** unofficial community project, not affiliated with, endorsed by or
> supported by FENIX Group / AERS. Everything below is derived from the vendor
> document *"Komunikační protokol Modbus stanice HES"* (document v1.2, register table
> v2.3, 27 Jan 2025) plus general RS-485 practice. Items marked **(general advice)**
> are not from the vendor. Nobody has verified this against a real unit yet; if
> something differs on your HES, please open an issue.

## 1. Do I need extra hardware? — Yes

The HES speaks **Modbus RTU over RS-485 only**. The vendor document describes no
Modbus TCP / Ethernet Modbus. The RS-485 bus is a **D-SUB9 connector labelled "RS-485"
on the front panel of the CHARGER module**. It is wired straight to the station's
control unit. The same connector is used by the vendor's service tool MCU01.

Home Assistant cannot talk RS-485 natively, so you need **one** of:

| Option | What you buy | Integration connection type |
| --- | --- | --- |
| **A. RS-485 ⇄ Ethernet gateway** (recommended if the HES is not next to the HA host) | e.g. Hi-Flying **Elfin EW11 / EW11A**, **Waveshare RS485 to ETH / WiFi** (e.g. "RS485 to Ethernet (B)"), USR IOT **USR-TCP232-410S** or similar | *Modbus TCP gateway* (gateway converts) or *RTU over TCP* (transparent) |
| **B. USB-RS-485 dongle** on the HA host (only if HA is within a few metres of the HES, or you can run a cable) | any FTDI/CH340/CP210x based adapter, ideally galvanically isolated | *Serial port* |

Plus in both cases: a **DB9 plug** (or ready DB9 breakout/terminal block) to mate with the
HES connector, and 2–3 wires of twisted-pair cable. In the vendor photo the HES
connector shows pin *holes*, i.e. it looks like a **female** socket, so you need a
**male** DB9 plug **(verify on your unit)**.

Recommendation: **option A** with an EW11-class gateway. It keeps HA away from the
electrical cabinet, works with HA OS / VMs / containers without USB passthrough, and
is easy to replace.

## 2. Wiring

From figure 2 of the vendor document (view onto the station connector):

| Signal | DB9 pin |
| --- | --- |
| **A** | **3** (top row, middle) |
| **B** | **8** (bottom row, second from the left in the figure) |

The vendor document labels only A and B. **Verify the pin numbers against your unit
and the photo** before connecting; it does not show a ground pin.

* Connect HES **A → adapter/gateway A (often labelled `A`, `D+` or `T/R+`)** and HES
  **B → adapter B (`B`, `D-`, `T/R-`)**. Labelling of A/B varies between
  manufacturers; if you get no response, swap the two wires. This is harmless.
* **Ground / shield (general advice):** if the gateway has a `GND` terminal and the
  HES connector exposes a signal ground, connect it; otherwise rely on the isolated
  gateway. Do not connect cable shield at both ends.
* **Termination (general advice):** a 120 Ω resistor across A–B at **each physical end**
  of the bus. For a single HES a few metres from the gateway it usually works without
  termination; if you see CRC errors or timeouts at 115200 Bd, add a 120 Ω resistor at
  the far end (EW11/Waveshare gateways have a switch or jumper for it on the gateway
  side).
* Use twisted pair (e.g. one pair of UTP) and keep the cable short and away from mains
  cables at 115200 Bd.
* **Only one master** may be on the bus. See [section 6](#6-one-master-only).

## 3. Serial parameters

From table 1 of the vendor document, the defaults of the physical layer are:

| Parameter | Value |
| --- | --- |
| Baud rate | **115200** |
| Parity | **None** (8N1) |
| Stop bits | **1** |
| Data bits | not stated, standard Modbus RTU = **8** |

The vendor recommends keeping 115200 Bd, because the same connector is used by the
service app MCU01 and changing the baud rate changes it for both.

## 4. Enabling Modbus / setting the Modbus ID on the HES

There is no Modbus switch; the protocol is always on that connector. What you must set,
**before** connecting your gateway, is the **Modbus ID** (and baud rate if you want to
change it). Per chapter 5 of the vendor document:

1. Connect a **USB-RS-485 cable** from a PC to the HES RS-485 connector and start the
   service application **MCU01** (the version with extended options for service and
   installation partners; ask your installer / the vendor for it).
2. Set baud rate 115200 at the top left, choose the COM port, press **Open**.
3. On the tab *Nadřazené řízení*, untick **Auto Mode** and then **Autonomní provoz**
   (top left). This stops the station without using the rotary switch, so you can keep
   talking to it.
4. On the tab **Station Identification**, in the **Modbus** pane, enter the **Modbus ID**
   (**hexadecimal**!) and the baud rate, press **WR**, then press **WR** under
   **User Flash** to store it permanently.
5. Restart the station: turn the front rotary switch off, wait **at least 10 s**, turn
   it on and hold the green **START** button for **2 s**.

**Modbus ID must be 02 or higher; 01 is not allowed.** The ID is entered in hex in
MCU01, but this integration takes **decimal** (hex `1A` = 26 decimal).

If your installer already commissioned the station, ask them (or read it from MCU01)
which ID is set; the default of this integration is 2.

## 5. Configuring the gateway

Set the gateway's serial side to **115200, 8, N, 1**, no flow control, and the network
side to **TCP server** (the gateway listens, Home Assistant connects), a fixed IP
(DHCP reservation) and a port, e.g. 502 or 8899 (EW11 default 8899).

Two modes exist; use the matching connection type in the integration:

| Gateway mode | Setting names (examples) | Integration option |
| --- | --- | --- |
| **Modbus TCP ⇄ RTU conversion** | EW11: *Serial protocol → Modbus* ("Modbus TCP"); Waveshare: *Transfer mode: Modbus TCP to RTU*; USR: *Modbus TCP↔RTU* | **Modbus TCP gateway** |
| **Transparent / raw** | EW11: *Protocol → None*; Waveshare: *Transparent transmission*; USR: transparent | **RTU over TCP** |

Both work. Pick Modbus-conversion if the gateway offers it (it also protects the HES
from garbage frames); the TCP unit/slave ID in conversion mode is passed on as the RTU
slave address. Menu names differ between firmware versions; the
principle is what counts.

Gateway tips: disable "multiple host / link" extras, keep the *buffer/frame timeout*
small (EW11: *Buffer Size* 512, *Gap Time* ~50 ms or less) so a Modbus frame is not split
or merged.

## 6. One master only

RS-485 Modbus allows a single master. If you already use another tool on the same wire
(e.g. a script that writes `ExtGridCurrL1–L3` to the HES, the vendor's MCU01 app, or a
second Home Assistant), **stop it** before starting this integration, or two masters
will collide and both see timeouts. With a gateway, avoid several simultaneous TCP
connections for the same reason.

## 7. Writing to the HES: read before you enable anything

(From chapter 7 and table 6 of the vendor document.)

* The cloud app **aes.aers.cz can also write these registers**. When you control the
  HES over Modbus, switch that web control **off**, otherwise the two overwrite each
  other.
* Writes go to **volatile memory** only. After a power cycle all written values are
  lost and must be written again. Read them back regularly, which this integration does
  on every poll.
* Autonomous-control registers only take effect if the HES is switched to
  *third-party control*; otherwise the cloud setting wins.
* Writing the *direct control* registers switches the HES to direct control, where
  **you** are responsible for watching the SOC limits A–F. All of these are therefore
  flagged *risky* in this integration.

---

## Česky

> **Upozornění:** neoficiální komunitní projekt, nijak nesouvisí s FENIX Group / AERS.
> Vychází z dokumentu výrobce „Komunikační protokol Modbus stanice HES" (v1.2, tabulka
> registrů v2.3) a z obecných zásad RS-485. Poznámky **(obecná rada)** nejsou od výrobce.
> Zatím nebylo ověřeno na reálné stanici.

### Potřebuji dodatečný hardware? — Ano

HES mluví **pouze Modbus RTU po RS-485**. Modbus TCP dokument nepopisuje. Sběrnice je
vyvedena na **D-SUB9 konektoru „RS-485" na předním panelu modulu CHARGER** (stejný
konektor používá servisní aplikace MCU01). Home Assistant potřebuje jedno z:

* **A. Převodník RS-485 ⇄ Ethernet** (doporučeno): Elfin **EW11/EW11A**, **Waveshare RS485
  to ETH**, USR-TCP232-410S apod. V integraci volíte *Modbus TCP brána* (převodník
  konvertuje) nebo *RTU přes TCP* (transparentní).
* **B. USB-RS-485 převodník** přímo v HA (jen když je HA blízko stanice). V integraci
  volíte *Sériový port*.

Navíc **zástrčku DB9** (podle fotky výrobce je konektor na stanici zásuvka, tedy
potřebujete **vidlici (male)**, ověřte) a kroucený dvoulinkový kabel.

### Zapojení

Dle obrázku 2: **A = pin 3**, **B = pin 8** (ověřte na své stanici). GND dokument
neuvádí. Kdyby nic neodpovídalo, prohoďte A/B (nic se nestane). **Zakončovací odpor
120 Ω** (obecná rada) dejte mezi A–B na koncích vedení, pokud se objevují chyby CRC / timeouty.

### Parametry a nastavení stanice

Výchozí: **115200 Bd, 8N1 (parita žádná, 1 stop bit)**. Modbus ID musí být **≥ 02**
(01 je zakázáno). Nastavuje se **před připojením** v servisní aplikaci MCU01 přes
USB-RS-485 kabel:

1. Nastavit rychlost 115200 a COM port, **Open**.
2. Záložka *Nadřazené řízení*: odškrtnout **Auto Mode**, pak **Autonomní provoz**.
3. Záložka **Station Identification**, podokno **Modbus**: zadat **Modbus ID (hexadecimálně!)**
   a rychlost, **WR**, pak **WR** pod **User Flash** (trvalé uložení).
4. Restart: otočným přepínačem vypnout, počkat ≥ 10 s, zapnout a podržet zelené **START**
   2 s.

V integraci zadáváte ID **desítkově** (hex `1A` = 26).

### Převodník

Sériová strana 115200 8N1 bez řízení toku, síťová strana **TCP server** s pevnou IP.
Režim „Modbus TCP↔RTU" → v integraci *Modbus TCP brána*; transparentní režim → *RTU přes
TCP*. Na sběrnici smí být **jen jeden master** (zastavte jiné skripty zapisující
`ExtGridCurrL1–3`, aplikaci MCU01 apod.).

### Zápis

Cloud **aes.aers.cz** může zapisovat stejné registry; při řízení přes Modbus ho v cloudu
vypněte. Zapsané hodnoty se ukládají jen do provozní paměti a po vypnutí stanice se
ztratí. Registry „přímého řízení" přepnou HES do přímého řízení – proto jsou v
integraci označeny jako rizikové.
