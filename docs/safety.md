**English** | [简体中文](safety.zh-CN.md)

# Safety and acceptable use

## Safety

The firmware is a generic HID executor: it faithfully turns whatever
frames the host sends into HID reports, with no on-device guardrail and
no inspection of intent. The properties the README sells as features —
input that the OS treats like a physical keyboard/mouse, and "all
decisions live on the host" — have a symmetric consequence: an
autonomous agent driving the board has, in practice, the same reach
over the target as a person at the keyboard, and that can happen against
the user's intent via prompt injection, model error, or over-broad
autonomy.

This is an agent-behavior / deployment risk, not a firmware bug (see
[SECURITY.md](../SECURITY.md)). For the full risk disclosure and the
operator mitigations (dedicated/least-privilege host, human-in-the-loop,
network isolation, panic stop, treating screen content as untrusted),
see
[Safety and acceptable use](https://github.com/tinqiao-oss/clawtouch-mcp/blob/master/docs/safety.md)
in `clawtouch-mcp`.

## Scope — one device, one target

The hardware is a USB peripheral with a single host connection. The
firmware in this repo is the same — one Pico, one target machine.
That's by design. This is a **tethered control device, not a fleet
automation tool**. If you want to drive ten machines you flash ten
Picos.

Suitable for: RPA / automated testing on machines where you can't
install an input driver, accessibility tooling (AI agent + HID = real
keyboard for a user who can't use a regular one), workflows where the
agent runs on another machine. The program that sends the board its
commands always runs on the target machine: they arrive over the same
USB cable.

Not suitable for: mass account creation or multi-account operations on
consumer platforms (a single-host peripheral is the wrong shape; users
are responsible for applicable laws and platform policies), or
application-specific scripted shortcut layers (those belong in agent /
RPA frameworks built on top of this primitive layer).

## Acceptable use

This firmware translates host-issued protocol frames into HID
reports. This project does **not** support, document, or assist
with use cases that:

- Bypass, evade, or interfere with any target platform's anti-fraud,
  anti-abuse, rate-limiting, or risk-control measures.
- Operate accounts the user does not lawfully own or have explicit
  authorization to operate.
- Are prohibited by the target application's Terms of Service in
  the user's jurisdiction.
- Violate applicable law — including, but not limited to, PRC
  *Anti-Unfair Competition Law* Art. 13 (the Internet sector
  specific provision; promulgated 2025-06-27, effective
  2025-10-15) covering improper means — including circumventing
  technical management measures — to acquire or use another
  operator's data; *Personal Information Protection Law*;
  *Cybersecurity Law*; and equivalent laws in other jurisdictions.

These statements describe the scope of our maintainer support and
documentation — they are **not** additional restrictions on the
MIT License, which continues to govern all use, modification, and
redistribution of the source code. Users are independently
responsible for evaluating their specific use case against
applicable laws and the target platform's ToS.

This repository contains no AI / ML model and generates no text,
image, audio, or video content. Content-generation obligations
(e.g. PRC *AI Generated Content Labeling Measure* effective
2025-09-01) attach to whatever upstream agent drives this firmware,
not to the firmware itself.
