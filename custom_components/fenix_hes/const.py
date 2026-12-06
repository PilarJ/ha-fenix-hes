"""Constants for the FENIX HES integration."""

from __future__ import annotations

DOMAIN = "fenix_hes"
MANUFACTURER = "FENIX Group"
MODEL = "HES"

CONF_CONNECTION_TYPE = "connection_type"
CONF_SLAVE_ID = "slave_id"
CONF_SERIAL_PORT = "serial_port"
CONF_BAUDRATE = "baudrate"
CONF_PARITY = "parity"
CONF_STOPBITS = "stopbits"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_ALLOW_RISKY_WRITES = "allow_risky_writes"

# Modbus TCP gateway (MBAP framing)
CONNECTION_TCP = "tcp"
# Transparent serial-to-Ethernet bridge (RTU frames tunnelled over TCP)
CONNECTION_RTU_OVER_TCP = "rtu_over_tcp"
# Serial port directly on the Home Assistant host (USB-RS485 dongle)
CONNECTION_SERIAL = "serial"
CONNECTION_TYPES = [CONNECTION_TCP, CONNECTION_RTU_OVER_TCP, CONNECTION_SERIAL]

# Vendor defaults (document v1.2, table 1)
DEFAULT_PORT = 502
DEFAULT_SLAVE_ID = 2  # Modbus ID 01 is not allowed by the device
MIN_SLAVE_ID = 2
MAX_SLAVE_ID = 247
DEFAULT_BAUDRATE = 115200
DEFAULT_PARITY = "N"
DEFAULT_STOPBITS = 1
DEFAULT_SCAN_INTERVAL = 10
MIN_SCAN_INTERVAL = 2
MAX_SCAN_INTERVAL = 3600

SERVICE_SET_EXTERNAL_GRID_CURRENT = "set_external_grid_current"
SERVICE_DUMP_REGISTERS = "dump_registers"
