[English](README.md) | **简体中文**

# clawtouch-hid

> **ClawTouch 的开源硬件层。** 一份 CircuitPython 固件，把 Raspberry Pi Pico 2 或 ESP32-S3 变成程序可以驱动的 USB 键盘鼠标；外加它的通信协议和配套的 Python 模块。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Wire protocol: epoch 1](https://img.shields.io/badge/wire%20protocol-epoch%201-blue.svg)](docs/protocol-v1.zh-CN.md)
[![CircuitPython 10.x](https://img.shields.io/badge/CircuitPython-10.x-purple.svg)](https://circuitpython.org/)
[![官网: clawtouch.cn](https://img.shields.io/badge/website-clawtouch.cn-orange.svg)](https://clawtouch.cn/open-source.html)

<p align="center">
  <img src="https://raw.githubusercontent.com/tinqiao-oss/clawtouch-hid/master/docs/assets/hero.png" alt="clawtouch-hid 信号流: 宿主程序 (clawtouch-mcp、用 clawtouch-hid-protocol 的 Python 脚本、或自定义 bridge) 通过 USB-CDC 发带帧字节到 Raspberry Pi Pico 2 或 ESP32-S3 (跑本仓库的 ClawTouch HID 固件), 板子输出标准 USB HID 报告到目标操作系统。右侧展示 v1.0 baseline 线协议帧格式 (v1.1 累加新 opcode 但不改帧结构): 0xAA 前导 + seq u16 + cmd u8 + plen u16 + payload + csum u8。" width="900">
</p>

板子插上电脑，就是一套普通的键盘鼠标，外加一个串口。程序从串口发来简短的命令，固件把每条命令变成一个 USB HID 报告。固件自己不做任何决定，整个仓库也没有任何联网的东西。

> **只想让 AI agent 用上真实的鼠标键盘？** 从 [clawtouch-mcp](https://github.com/tinqiao-oss/clawtouch-mcp) 开始就行，它是驱动这块板子的 MCP server。本仓库给想自己烧板子、想看清固件做了什么，或者想自己写上位机软件的人。

| 目录 | 内容 |
|---|---|
| [`firmware/`](firmware/) | CircuitPython 固件 |
| [`clawtouch_hid_protocol/`](clawtouch_hid_protocol/) | 协议的 Python 模块，零依赖 |
| [`docs/`](docs/) | [烧录指南](docs/flash-guide.zh-CN.md)、[协议规范](docs/protocol-v1.zh-CN.md)、[安全与可接受用途](docs/safety.zh-CN.md) |
| [`examples/`](examples/) | 检查板子烧没烧好的小脚本 |

## 硬件

| 项目 | 说明 |
|---|---|
| 板子 | 任何 RP2350 板，比如 Raspberry Pi Pico 2（¥55 左右）。ESP32-S3 也能用，有[几处不同](docs/flash-guide.zh-CN.md#esp32-s3--s2-板子)。老款 ESP32 和 C3 / C6 不行，它们当不了 USB 键盘 |
| 固件环境 | CircuitPython 10.x |
| USB | 键盘、鼠标、串口（console + data，ESP32-S3 上只有 data）和 `CIRCUITPY` 盘。[锁定版固件](docs/flash-guide.zh-CN.md#锁定版固件不露出-u-盘)会隐藏 console 和 U 盘 |
| 不想自己烧 | 有烧好固件、带外壳和数据线的套件：[clawtouch.cn](https://clawtouch.cn/open-source.html#get-hardware) |

一块板子控制一台电脑，就是它插着的那台。

## 快速上手

1. **烧板子**，照[烧录指南](docs/flash-guide.zh-CN.md)做。

2. **用 Python 驱动它：**

   ```bash
   pip install clawtouch-hid-protocol pyserial
   ```

   ```python
   import serial
   from clawtouch_hid_protocol import (
       HidCommand, MouseButton, build_mouse_click,
       build_mouse_move, build_ping, build_type_string,
   )

   port = serial.Serial("COM7", 115200, timeout=2)  # 板子的 data 串口

   def send(command):
       port.write(command.serialize())
       return HidCommand.deserialize(port.read(7)).cmd_type.name

   print(send(build_ping(seq_id=1)))                                # PONG
   # 从这里开始，鼠标真的会动、会点，键盘真的会打字
   print(send(build_mouse_move(100, 50, relative=True, seq_id=2)))  # ACK：右移 100，下移 50
   print(send(build_mouse_click(MouseButton.LEFT, seq_id=3)))       # ACK
   print(send(build_type_string("Hello", seq_id=4)))                # ACK
   ```

[`examples/ping_test.py`](examples/ping_test.py) 会自己找串口，而且只发一条 `PING`。

## 通信协议速览

```
+------+--------+--------+---------+---------+----------+
| 0xAA | seq:u16| cmd:u8 | plen:u16| payload | csum:u8  |
+------+--------+--------+---------+---------+----------+
   1B     2B       1B       2B       plen       1B
```

整数用小端；`csum` 是前面所有字节之和的低字节；payload 最多 1024 字节。

一共 16 条命令：`PING/PONG`、`MOUSE_MOVE/CLICK/SCROLL/BUTTON_DOWN/BUTTON_UP/MOVE_ABS`、`KEY_PRESS/RELEASE/TYPE_STRING/COMBO`、`STATUS_REQUEST/RESPONSE`、`ACK` 和 `ERROR`。帧格式已经冻结（epoch 1）：新功能只会增加命令，原有命令一直可用。每个字节的含义见 [协议规范](docs/protocol-v1.zh-CN.md)。

## 安全

收到合法命令，固件就照做，板子上没有任何护栏。坐在键盘前的人能做什么，驱动这块板子的 agent 就能做什么，也可能做出你没要求的事。接入之前先读[安全与可接受用途](docs/safety.zh-CN.md)。

## 可接受用途

为无障碍辅助、RPA 和自动化测试而做。不用于批量注册账号或多账号运营，不用于绕过平台的反作弊、反滥用和风控，也不用于操作你无权操作的账户。[完整声明](docs/safety.zh-CN.md#可接受用途)说明的是维护者支持的范围，没有给 MIT 协议附加限制。

## 相关项目

[PiKVM Pico HID](https://docs.pikvm.org/pico_hid/) 用 Pico 给远程运维 KVM 当键鼠。[mcp-serial-hid-kvm](https://github.com/sunasaji/mcp-serial-hid-kvm) 用 USB-HID 芯片加采集卡给 agent 提供键鼠。CMU 的 [HIDAgent](https://arxiv.org/abs/2602.00492) 是基于 RP2040 的研究工具。本项目的不同之处在于：协议公开、有版本管理，固件能读也能改。

## 参与贡献与许可

欢迎提交文档、硬件兼容性报告、测试和其他语言的协议绑定，见 [CONTRIBUTING.md](CONTRIBUTING.md)。Python + Node SDK（`clawtouch-bridge-sdk`）在规划中。

MIT © 北京亭桥科技有限公司 — 见 [LICENSE](LICENSE) (英文版, 法定依据) 和 [LICENSE.zh-CN.md](LICENSE.zh-CN.md) (非官方中文翻译, 仅供参考)。

本仓库捆绑的第三方组件 (Adafruit CircuitPython HID 库) 和许可信息见 [NOTICE](NOTICE). 商标 (ClawTouch、Tinqiao 等亭桥旗下商标, 及本仓库引用的第三方商标) 由 [TRADEMARKS.md](TRADEMARKS.md) 单独规约—— MIT 协议**不**授予任何商标权利。

由北京亭桥科技维护，也就是 [ClawTouch](https://clawtouch.cn) 的团队。其他问题：`support@tinqiao.com`
