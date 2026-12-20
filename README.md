**English** | [简体中文](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/README.zh-CN.md)

# clawtouch-hid

> **The open hardware layer of ClawTouch.**
> CircuitPython firmware that turns a Raspberry Pi Pico 2 or an ESP32-S3 into a
> USB keyboard and mouse that a program can drive, plus the wire protocol and a
> Python module for it.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/LICENSE)
[![Wire protocol: epoch 1](https://img.shields.io/badge/wire%20protocol-epoch%201-blue.svg)](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/docs/protocol-v1.md)
[![CircuitPython 10.x](https://img.shields.io/badge/CircuitPython-10.x-purple.svg)](https://circuitpython.org/)
[![Website: clawtouch.cn](https://img.shields.io/badge/website-clawtouch.cn-orange.svg)](https://clawtouch.cn/en/open-source.html)

<p align="center">
  <img src="https://raw.githubusercontent.com/tinqiao-oss/clawtouch-hid/master/docs/assets/hero.png" alt="clawtouch-hid signal flow: a host program (clawtouch-mcp, a Python script using clawtouch-hid-protocol, or any custom bridge) sends framed bytes over USB-CDC to a Raspberry Pi Pico 2 or ESP32-S3 running the ClawTouch HID firmware in this repository, which emits standard USB HID reports to the target operating system. The v1.0 baseline wire frame layout is shown on the right (v1.1 adds new opcodes without changing the frame structure): 0xAA preamble, seq u16, cmd u8, plen u16, payload, csum u8." width="900">
</p>

Plugged into a computer, the board shows up as an ordinary keyboard and mouse
plus a serial port. A program sends it short commands over that port, and the
firmware turns each one into a USB HID report. It makes no decisions of its own,
and nothing here uses the network.

> **Just want an AI agent to use a real mouse and keyboard?** Start with
> [clawtouch-mcp](https://github.com/tinqiao-oss/clawtouch-mcp), the MCP server
> that drives this board. This repository is for flashing the board, checking
> what the firmware does, or building your own host software.

| Folder | What is in it |
|---|---|
| [`firmware/`](https://github.com/tinqiao-oss/clawtouch-hid/tree/master/firmware) | The CircuitPython firmware |
| [`clawtouch_hid_protocol/`](https://github.com/tinqiao-oss/clawtouch-hid/tree/master/clawtouch_hid_protocol) | The protocol as a Python module with no dependencies |
| [`docs/`](https://github.com/tinqiao-oss/clawtouch-hid/tree/master/docs) | [Flash guide](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/docs/flash-guide.md), [protocol specification](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/docs/protocol-v1.md), [safety and acceptable use](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/docs/safety.md) |
| [`examples/`](https://github.com/tinqiao-oss/clawtouch-hid/tree/master/examples) | Scripts that check a flashed board |

## Hardware

| Item | Details |
|---|---|
| Boards | Any RP2350 board, such as the Raspberry Pi Pico 2 (about $8). An ESP32-S3 works too, with [a few differences](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/docs/flash-guide.md#esp32-s3--s2-boards). The classic ESP32 and the C3 / C6 do not: they cannot act as a USB keyboard |
| Firmware runs on | CircuitPython 10.x |
| USB | Keyboard, mouse, serial (console + data; data only on an ESP32-S3) and the `CIRCUITPY` drive. The [locked-down firmware](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/docs/flash-guide.md#production-locked-down-firmware) hides the console and the drive |
| Already flashed | Dev kits with an enclosure and a cable ship within China: [clawtouch.cn](https://clawtouch.cn/en/open-source.html#get-hardware) |

One board controls one computer: the one it is plugged into.

## Quick start

1. **Flash the board** with the
   [flash guide](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/docs/flash-guide.md).

2. **Drive it from Python:**

   ```bash
   pip install clawtouch-hid-protocol pyserial
   ```

   ```python
   import serial
   from clawtouch_hid_protocol import (
       HidCommand, MouseButton, build_mouse_click,
       build_mouse_move, build_ping, build_type_string,
   )

   port = serial.Serial("COM7", 115200, timeout=2)  # the board's data port

   def send(command):
       port.write(command.serialize())
       return HidCommand.deserialize(port.read(7)).cmd_type.name

   print(send(build_ping(seq_id=1)))                                # PONG
   # From here on the mouse really moves and clicks, and the keys really type.
   print(send(build_mouse_move(100, 50, relative=True, seq_id=2)))  # ACK: 100 right, 50 down
   print(send(build_mouse_click(MouseButton.LEFT, seq_id=3)))       # ACK
   print(send(build_type_string("Hello", seq_id=4)))                # ACK
   ```

[`examples/ping_test.py`](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/examples/ping_test.py)
finds the port for you and sends only a `PING`.

## Protocol at a glance

```
+------+--------+--------+---------+---------+----------+
| 0xAA | seq:u16| cmd:u8 | plen:u16| payload | csum:u8  |
+------+--------+--------+---------+---------+----------+
   1B     2B       1B       2B       plen       1B
```

Integers are little-endian, `csum` is the low byte of the sum of everything
before it, and a payload is at most 1024 bytes.

There are sixteen commands: `PING/PONG`,
`MOUSE_MOVE/CLICK/SCROLL/BUTTON_DOWN/BUTTON_UP/MOVE_ABS`,
`KEY_PRESS/RELEASE/TYPE_STRING/COMBO`, `STATUS_REQUEST/RESPONSE`, `ACK` and
`ERROR`. The frame layout is frozen (epoch 1): new features only add commands, so
existing ones keep working. The
[specification](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/docs/protocol-v1.md)
has every byte.

## Safety

The firmware carries out every valid command it receives and has no guardrail of
its own. An agent driving the board can do whatever a person at the keyboard can,
including things you never asked for. Read
[Safety and acceptable use](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/docs/safety.md)
before you connect one.

## Acceptable use

Built for accessibility, RPA and test automation. Not for mass account creation
or multi-account operations, not for getting around a platform's anti-fraud,
anti-abuse or risk controls, and not for accounts you are not authorized to
operate. The
[full statement](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/docs/safety.md#acceptable-use)
describes what the maintainers support; it adds no restrictions to the MIT License.

## Related projects

[PiKVM Pico HID](https://docs.pikvm.org/pico_hid/) uses a Pico as the keyboard and
mouse of a remote-management KVM.
[mcp-serial-hid-kvm](https://github.com/sunasaji/mcp-serial-hid-kvm) gives agents
a USB-HID chip plus a capture card, and
[HIDAgent](https://arxiv.org/abs/2602.00492) from CMU is a research toolkit built
on an RP2040. This project differs in its open, versioned protocol and in firmware
you can read and change.

## Contributing and license

Docs, hardware reports, tests and bindings for other languages are welcome; see
[CONTRIBUTING.md](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/CONTRIBUTING.md).
A Python + Node SDK, `clawtouch-bridge-sdk`, is planned.

MIT © Beijing Tinqiao Technology Co., Ltd. — see
[LICENSE](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/LICENSE)
(English, authoritative) and
[LICENSE.zh-CN.md](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/LICENSE.zh-CN.md)
(non-official Chinese translation, for reference).

Third-party components bundled in this repository (the Adafruit CircuitPython HID
library) and their licenses are listed in
[NOTICE](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/NOTICE).
Trademarks (ClawTouch, Tinqiao, and third-party marks referenced in this
repository) are covered separately in
[TRADEMARKS.md](https://github.com/tinqiao-oss/clawtouch-hid/blob/master/TRADEMARKS.md)
— the MIT License does **not** grant any trademark rights.

Maintained by Tinqiao Technology, the team behind
[ClawTouch](https://clawtouch.cn). Questions: `support@tinqiao.com`.
