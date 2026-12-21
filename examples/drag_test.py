# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Beijing Tinqiao Technology Co., Ltd.
"""End-to-end drag smoke test for protocol v1.1.

Tests MOUSE_BUTTON_DOWN (0x13) and MOUSE_BUTTON_UP (0x14) on real
hardware with 40 relative moves to the right over about one second.

Usage:
    pip install clawtouch-hid-protocol pyserial
    python drag_test.py                 # auto-detect Pico data port
    python drag_test.py COM7            # explicit port (Windows)
    python drag_test.py /dev/ttyACM1    # explicit port (Linux/macOS)

Expected behaviour on success:
    1. The cursor moves right. Pointer settings affect the distance.
    2. While it moves, the LEFT button is held down — so any selectable
       text under the path gets selected, or an icon gets dragged.
    3. The button releases at the end.
    4. The board acknowledges the press, 40 moves and two releases.

If the board does not recognise the button commands, the Pico may be
running pre-v1.1 firmware (1.0.x) — flash firmware/code.py from
this repo (v1.1.0+) and try again.

**Before running**: focus a window where dragging won't do damage.
A blank text editor with a few lines of text is a good target — the
drag should highlight some text. Do NOT run this with a draggable
file/icon under the cursor unless you know where it would end up.
"""
from __future__ import annotations

import sys
import time

# Reuse port auto-detect from ping_test for consistency.
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from ping_test import auto_detect_port, read_frame  # noqa: E402

import serial  # pip install pyserial  # noqa: E402

from clawtouch_hid_protocol import (  # noqa: E402
    CommandType,
    HidCommand,
    MouseButton,
    build_mouse_button_down,
    build_mouse_button_up,
    build_mouse_move,
)


def _send_and_expect_ack(ser: serial.Serial, cmd: HidCommand, label: str,
                         *, quiet: bool = False) -> None:
    """Write one framed packet, read its reply frame, verify it is the ACK
    to this request."""
    t0 = time.perf_counter()
    ser.write(cmd.serialize())
    ser.flush()
    resp = read_frame(ser)
    dt_ms = (time.perf_counter() - t0) * 1000
    if resp is None:
        raise RuntimeError(
            f"{label}: no complete reply in {dt_ms:.1f} ms — "
            "firmware may be unresponsive or not running v1.1"
        )
    if resp.seq_id != cmd.seq_id:
        raise RuntimeError(
            f"{label}: reply to another request (seq {resp.seq_id}, "
            f"expected {cmd.seq_id})"
        )
    if resp.cmd_type == CommandType.ERROR:
        err_code = resp.payload[0] if resp.payload else 0
        err_msg = resp.payload[1:].decode("utf-8", "replace") if len(resp.payload) > 1 else ""
        if err_code == 0x01:  # ERR_UNKNOWN_COMMAND
            raise RuntimeError(
                f"{label}: firmware does not recognise this opcode. "
                "Most likely cause: Pico is running pre-v1.1 firmware "
                "(v1.0.x). Flash firmware/code.py from this repo "
                "(>=1.1.0) and rerun."
            )
        raise RuntimeError(f"{label}: ERROR 0x{err_code:02x} {err_msg!r}")
    if resp.cmd_type != CommandType.ACK:
        raise RuntimeError(
            f"{label}: expected ACK (0xFE), got {resp.cmd_type.name} "
            f"(0x{int(resp.cmd_type):02x})"
        )
    if not quiet:
        print(f"  {label:18s} ACK in {dt_ms:.1f} ms")


def _release_quietly(ser: serial.Serial) -> None:
    """Best effort after a failure: the button must not stay down. The UP
    goes out first and its reply is not waited for."""
    try:
        ser.write(build_mouse_button_up(MouseButton.LEFT, seq_id=99).serialize())
        ser.flush()
    except Exception as e:
        print(f"Could not send the release ({e}): the left button may still "
              "be down. Unplug the board to let go of it.", file=sys.stderr)


def run_drag(port: str) -> None:
    print(f"Opening {port} @ 115200 ...")
    with serial.Serial(port, 115200, timeout=2) as ser:
        # Brief settle so the data CDC channel is fully up.
        time.sleep(0.2)
        ser.reset_input_buffer()

        print("Performing rightward drag with LEFT button held ...")

        STEPS = 40
        STEP_PX = 10
        STEP_INTERVAL_S = 0.025
        try:
            # Step 1: press LEFT button (no release). Inside the try: a
            # press whose ACK was lost may still have gone out.
            _send_and_expect_ack(
                ser, build_mouse_button_down(MouseButton.LEFT, seq_id=1),
                "BUTTON_DOWN",
            )
            # Step 2: glide the cursor over ~1 s in 40 small relative moves
            # (10 px each). 25 ms per step keeps host event handlers
            # comfortably ahead of any debounce while the button is held.
            for i in range(STEPS):
                _send_and_expect_ack(
                    ser,
                    build_mouse_move(STEP_PX, 0, relative=True, seq_id=10 + i),
                    f"MOUSE_MOVE {i + 1}", quiet=True,
                )
                time.sleep(STEP_INTERVAL_S)
            print(f"  {'MOUSE_MOVE x' + str(STEPS):18s} ACKed ({STEPS} × {STEP_PX} px = {STEPS * STEP_PX} relative units)")

            # Step 3: release LEFT button.
            _send_and_expect_ack(
                ser, build_mouse_button_up(MouseButton.LEFT, seq_id=100), "BUTTON_UP",
            )
        except BaseException:
            # A failed reply, a serial error or Ctrl+C before the release was
            # confirmed: one more UP (a button already up stays up).
            _release_quietly(ser)
            raise

        # Step 4: idempotent release — verify firmware accepts a second
        # BUTTON_UP without erroring (a non-held button release is a no-op).
        _send_and_expect_ack(
            ser, build_mouse_button_up(MouseButton.LEFT, seq_id=101),
            "BUTTON_UP (2nd)",
        )

    print("\nDrag complete. On the host, look for:")
    print("  - text selection extending to the right of where")
    print("    the cursor was when you started this script, OR")
    print("  - an icon / window dragged to the right of its origin.")
    print("\nIf nothing visible happened, the host probably wasn't focused")
    print("on a drag-aware surface — try again with a text editor focused.")


def main() -> int:
    port = sys.argv[1] if len(sys.argv) > 1 else None
    if port is None:
        port = auto_detect_port()
    if port is None:
        print("ERROR: no Pico HID data port found.", file=sys.stderr)
        print("  Plug the Pico in via USB, or pass the port explicitly:", file=sys.stderr)
        print("    python drag_test.py COM7              # Windows", file=sys.stderr)
        print("    python drag_test.py /dev/ttyACM1      # Linux/macOS", file=sys.stderr)
        return 1
    try:
        run_drag(port)
    except RuntimeError as e:
        print(f"\nTest failed: {e}", file=sys.stderr)
        return 2
    except serial.SerialException as e:
        print(f"\nSerial error on {port}: {e}", file=sys.stderr)
        print("  Possible causes:", file=sys.stderr)
        print("  - Port held by another process (close Arduino IDE, a serial monitor or", file=sys.stderr)
        print("    an MCP client using the board).", file=sys.stderr)
        print("  - Wrong port: the board has two; pass the data one, not the console.", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
