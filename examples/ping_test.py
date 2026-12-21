# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Beijing Tinqiao Technology Co., Ltd.
"""End-to-end smoke test: PING the ClawTouch HID firmware over USB CDC.

Usage:
    pip install clawtouch-hid-protocol pyserial
    python ping_test.py                 # auto-detect Pico data port
    python ping_test.py COM7            # explicit port (Windows)
    python ping_test.py /dev/ttyACM1    # explicit port (Linux/macOS)

Expected output on success:
    Sending PING to COM7 (115200) ...
    PONG received in 3.2 ms
"""
from __future__ import annotations

import sys
import time

import re

import serial                          # pip install pyserial
import serial.tools.list_ports

from clawtouch_hid_protocol import (
    MAX_PAYLOAD_LEN,
    CommandType,
    HidCommand,
    build_ping,
)

# Raspberry Pi USB VID. CircuitPython assigns the CDC PID dynamically
# (commonly 0x0005 / 0x000A / 0x000C / 0x0010), so we match on VID alone.
# If auto-detect guesses wrong, pass the port explicitly.
_PICO_VID = 0x2E8A
_PORT_NUM_RE = re.compile(r"(\d+)$")


def _port_sort_key(device: str) -> int:
    """Trailing integer of a port name (COM7 → 7, /dev/ttyACM3 → 3)."""
    m = _PORT_NUM_RE.search(device or "")
    return int(m.group(1)) if m else -1


def _interface_number(location: str | None) -> int | None:
    """The USB interface number at the end of pyserial's location:
    ``1-13:x.2`` on Windows, ``1-1.4:1.2`` on Linux. None where the OS
    reports none (macOS, whose device names encode it instead)."""
    if not location or ":" not in location:
        return None
    last = location.rpartition(":")[2].rsplit(".", 1)[-1]
    return int(last) if last.isascii() and last.isdigit() else None


def auto_detect_port() -> str | None:
    """Return the data CDC port of the first Pico we find, else None.

    The firmware enables a composite USB device with TWO CDC channels: a
    REPL **console** and a **data** channel that speaks the framed HID
    protocol. Both share VID/PID/serial. The console is declared first, so
    the data channel is the port on the higher USB interface number.
    Port numbers do not say it: Windows hands out COM numbers from
    whatever is free, and a console can get the higher one. Where not every
    port reports an interface number (macOS reports none), the
    highest-numbered device name stands in, since there it encodes the same
    thing. Frames sent to the console reach the REPL, where sequence bytes
    0x03 and 0x04 are Ctrl-C and Ctrl-D.

    Single-CDC firmwares (or boards with only one port enumerated)
    degrade gracefully — the sole port wins.
    """
    pico_ports = [
        p for p in serial.tools.list_ports.comports()
        if p.vid == _PICO_VID
    ]
    if not pico_ports:
        return None
    # The first board, by serial number; its ports.
    first_serial = min(p.serial_number or "" for p in pico_ports)
    board = [p for p in pico_ports if (p.serial_number or "") == first_serial]
    if len(board) == 1:
        return board[0].device
    found = [(_interface_number(getattr(p, "location", None)), p) for p in board]
    if all(i is not None for i, _ in found):
        return max(found, key=lambda t: t[0])[1].device
    return max(board, key=lambda p: _port_sort_key(p.device)).device


def read_frame(ser: serial.Serial) -> HidCommand | None:
    """One reply frame: the 6-byte head (header, seq, command, payload
    length), then as many payload bytes as it names, then the checksum.
    None when too little came back in time, or the length is more than any
    frame carries (the bytes are not a reply)."""
    head = ser.read(6)
    if len(head) < 6:
        return None
    plen = int.from_bytes(head[4:6], "little")
    if plen > MAX_PAYLOAD_LEN:
        return None
    rest = ser.read(plen + 1)
    if len(rest) < plen + 1:
        return None
    return HidCommand.deserialize(head + rest)


def ping(port: str, *, timeout: float = 2.0) -> None:
    print(f"Sending PING to {port} (115200) ...")
    with serial.Serial(port, 115200, timeout=timeout) as ser:
        time.sleep(0.2)                # let the CDC channel settle
        ser.reset_input_buffer()

        t0 = time.perf_counter()
        ser.write(build_ping(seq_id=1).serialize())
        ser.flush()

        resp = read_frame(ser)
        elapsed_ms = (time.perf_counter() - t0) * 1000

        if resp is None:
            raise SystemExit(f"No response within {timeout:.1f} s — is the port correct?")
        if resp.seq_id != 1:
            raise SystemExit(f"Reply to another request (seq {resp.seq_id}) — run it again")
        if resp.cmd_type == CommandType.PONG:
            print(f"PONG received in {elapsed_ms:.1f} ms")
        else:
            raise SystemExit(f"Unexpected reply: {resp.cmd_type.name}")


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else auto_detect_port()
    if not target:
        raise SystemExit(
            "No Pico data port found. Pass it explicitly, e.g.:\n"
            "    python ping_test.py COM7"
        )
    ping(target)
