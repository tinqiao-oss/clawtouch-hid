[English](flash-guide.md) | **简体中文**

# ClawTouch HID 固件烧录指南

> 最后验证: 2026-03-14 — 在 CircuitPython 10.1.4 + Raspberry Pi Pico 2
> 上验证了**烧录流程**。同一流程适用于本仓库所有固件。到 v1.1.2 为止都只改
> `code.py`; **v1.2.0 还改了 `boot.py`**(加了绝对坐标指针): 两个文件都要拷,
> 然后拔掉重插 —— 2026-11-14 按这个流程重新验证过(CircuitPython 10.1.4,
> Pico 2)。重插之前, 新 `code.py` 跑在旧 `boot.py` 下, 会把绝对移动命令当成
> 未知命令拒绝, 宿主继续用相对移动。

## 你需要

- 一块 **Raspberry Pi Pico 2** (RP2350 板)。ESP32-S3 / S2 板子也能用,
  先看[有哪些不同](#esp32-s3--s2-板子)
- 一根 USB-C 数据线(不是只充电的线)
- 一台跑 Windows / macOS / Linux 的电脑

## 第一步:刷 CircuitPython

1. 从官方下载最新 **CircuitPython 10.x** 的 Pico 2 版 UF2:
   <https://circuitpython.org/board/raspberry_pi_pico2/>
   (最后验证版本: 10.1.4)
2. 按住 Pico 2 上的 **BOOTSEL** 按钮(板上唯一的按钮; ClawTouch 带壳成品上 =
   USB-C 口朝上时**左侧**那个),然后插上 USB(保持按住)。
3. 电脑会出现一个名为 `RP2350` 的 USB 驱动器(内含 `INFO_UF2.TXT`)。
   (`RPI-RP2` 是老款 RP2040 Pico 的盘名;看到它说明板子不是 Pico 2。)
4. 把下载的 `.uf2` 文件拖入该驱动器。
5. Pico 2 自动重启,驱动器名变成 `CIRCUITPY`。

## 第二步:装 adafruit_hid 库

固件 import 了 Adafruit CircuitPython HID 库的键盘/鼠标类。两种装法:

**方案 A — 用本仓库内置副本(推荐):**

本仓库的 `firmware/lib/adafruit_hid/` 是已验证的副本。复制到 Pico 的
`lib/` 即可。

> 内置 `.mpy` 是 CircuitPython `mpy` 格式 v6 (ABI 6), CircuitPython 10.x
> 可直接加载 —— `.mpy` 格式在整个 10.x 系列未变。若开机报
> `incompatible .mpy file`, 改用方案 B 下载匹配的 10.x Bundle。

**方案 B — 自己从 Adafruit 拉新版:**

从 <https://circuitpython.org/libraries> 下载 **10.x** 版 Bundle,
解压后把 `lib/adafruit_hid/` 文件夹复制到 `CIRCUITPY/lib/adafruit_hid/`。

## 第三步:拷贝固件

可部署文件在本仓库 `firmware/` 目录下。在 Windows PowerShell 里
(把 `G:` 换成你实际的 `CIRCUITPY` 盘符):

```powershell
$pico = "G:"

Copy-Item "firmware\boot.py"          "$pico\boot.py"          -Force
Copy-Item "firmware\code.py"          "$pico\code.py"          -Force
Copy-Item "firmware\lib\adafruit_hid" "$pico\lib\adafruit_hid" -Recurse -Force
```

macOS / Linux 上(假设挂载在 `/Volumes/CIRCUITPY`):

```bash
PICO=/Volumes/CIRCUITPY        # Linux 上一般是 /media/$USER/CIRCUITPY

cp firmware/boot.py          "$PICO/boot.py"
cp firmware/code.py          "$PICO/code.py"
cp -R firmware/lib/adafruit_hid "$PICO/lib/adafruit_hid"
```

> **`boot.py` 上电只跑一次。** 拷完 `boot.py` 必须拔插一次 USB(或
> 在系统里 eject 后重连)。改 `code.py` 会自动重载,不用拔插。

## CIRCUITPY 上应有的布局

```
CIRCUITPY/
├── boot.py                          ← USB 描述符设置
├── code.py                          ← 固件主循环
├── boot_out.txt                     ← CircuitPython 自动生成
├── settings.toml                    ← CircuitPython 配置
└── lib/
    └── adafruit_hid/                ← HID 驱动库(.mpy)
        ├── __init__.mpy
        ├── keyboard.mpy
        ├── keycode.mpy
        ├── keyboard_layout_base.mpy
        ├── keyboard_layout_us.mpy
        ├── mouse.mpy
        ├── consumer_control.mpy
        └── consumer_control_code.mpy
```

## 第四步:冒烟测试

拔插后:

1. **LED 闪烁:** 板载 LED 每秒闪一次。一直亮或一直灭都说明固件没跑起来。
2. **COM 端口:** 多出两个串口(一个 console + 一个 data)。Windows 在
   设备管理器里看,macOS/Linux 看 `/dev/tty.usbmodem*` 或 `/dev/ttyACM*`。
3. **PING 测试:** 跑 [`examples/ping_test.py`](../examples/ping_test.py),
   对准 **data** 端口。应该看到 `PONG received`。
4. **`CIRCUITPY` 盘:** 这份(开发版)固件会一直露出这个 U 盘, 是有意的, 方便直接
   改文件。不想让被控电脑看到它, 用下面的[锁定版固件](#锁定版固件不露出-u-盘)。

## ESP32-S3 / S2 板子

同一份固件文件也能跑在 ESP32-S3 上: 2026-12-20 用 YD-ESP32-S3 N16R8 +
CircuitPython 10.3.2 + Windows 11 试过。ESP32-S2 的 USB 硬件和它一样, 应该也行,
但还没试过。老款 ESP32 和 C3 / C6 不行: 芯片上没有能当键盘用的 USB 口。和 Pico 2
不一样的地方:

1. **插芯片自己的 USB 口。** 有两个 USB-C 口的板子, 是标着 `USB` 的那个。
   另一个(标 `COM` 或 `UART`)只是串口转接, 能用来烧录, 但打字和点击不会从
   那里出来。
2. **刷你这块板子专用的 CircuitPython 10.x**(闪存和 PSRAM 大小要对得上), 在
   <https://circuitpython.org/downloads> 找。这里没有 `BOOTSEL` 盘:
   - 自带 UF2 引导的板子用 `.uf2`: 照厂家的说明打开它的盘(多半是连按两下
     `RESET`), 把文件拖进去。
   - 其他板子下载 `.bin`, 用 esptool 写进去, 有 `COM` / `UART` 口就插那个口。
     板子上原有的东西会全部擦掉:

     ```bash
     pip install esptool
     esptool --port COM5 write-flash --erase-all 0x0 adafruit-circuitpython-<板子>-<版本>.bin
     ```

     esptool 连不上时, 按住 `BOOT`, 点一下 `RESET`, 松开 `BOOT`, 再运行一次。
     写完按一下 `RESET`。
3. **接着做上面的第二步和第三步**, 插芯片自己的 USB 口。拷完弹出 `CIRCUITPY`,
   再按一下 `RESET`(或者拔掉重插)。
4. **只会多出一个串口, 它就是 data 端口。** 这两款芯片的 USB 端点不够再开一个
   console, 所以 `boot.py` 没有开。它的编号和烧录时用的那个不一样。
5. **串口要自己指定**: `python examples/ping_test.py COM7`、
   `clawtouch-mcp --port COM7`。自动识别只认树莓派的 USB 厂商编号。
6. **大多数这类板子不会闪灯。** 每秒一闪要有普通 LED, 很多板子只有一颗彩灯。
   彩灯归 CircuitPython 用来报错: 每隔几秒红闪两下是 `code.py` 崩了, 黄闪三下是
   进了安全模式。

收不到 `PONG`? 安全模式下 `boot.py` 不运行, 那个串口是 console; 按一下 `RESET` 就
退出来了。不是安全模式, 就看看报错内容: 把 `boot.py` 里调用 `usb_cdc.enable` 的
那一行临时改成 `usb_cdc.enable(console=True, data=False)`, 弹出盘, 按一下 `RESET`,
那个串口就变成 console; 用串口工具打开它, 按 `Ctrl-D` 让 `code.py` 重跑一遍。
看完改回来。

## 锁定版固件(不露出 U 盘)

默认的 `boot.py` 是**开发版**: `CIRCUITPY` 盘和 REPL console 都开着, 方便调试和
改文件。正式用起来, 一般只想让被控电脑看到键盘、鼠标和 data 串口。

把 [`firmware/boot_production.py`](../firmware/boot_production.py) 拷到 `CIRCUITPY`
盘上, **改名成 `boot.py`**(盖掉开发版那份), 弹出后拔插一次。CircuitPython 只认
`boot.py` 这个名字, 不改名不会生效。

> **注意:** 盘藏起来以后, 就不能再通过 USB 改文件了。重刷 CircuitPython 也变不
> 回来: `.uf2` 不动盘里的文件, 这份 `boot.py` 还在。要改文件就进**安全模式**:
> 插上板子时什么键都别按, 插好后马上按住 `BOOTSEL`(ESP32-S3 / S2 上是 `BOOT`)
> 两秒再松开。安全模式不运行 `boot.py` 和 `code.py`, 所以 `CIRCUITPY` 盘会回来,
> 到下次拔插为止; 没出现就拔掉再来一次。改完文件, 弹出, 拔插。

## 升级固件

CircuitPython 装好后,**升级固件不用再按 BOOTSEL** —— 直接覆盖 `code.py`, 它会自动
重载。[更新日志](../CHANGELOG.md)里写着 `boot.py` 也改了的版本, 两个文件都拷,
再弹出、拔插:

```bash
cp firmware/code.py "$PICO/code.py"
cp firmware/boot.py "$PICO/boot.py"   # 改过才用拷
```

锁定版的板子要先进安全模式(见上一节), 拷的是 `boot_production.py`, 改名成 `boot.py`。

要升级 CircuitPython 本身(换 UF2),才需要再按 BOOTSEL。

## 故障排除

| 问题 | 解决 |
|------|------|
| 第一次没出现 `CIRCUITPY` 驱动器 | 按住 BOOTSEL 重新拔插,重刷 UF2(刷了[锁定版](#锁定版固件不露出-u-盘)的板子本来就不露出盘) |
| `boot.py` 错误导致无法启动 | 进安全模式: 插上时什么键都别按, 插好后马上按住 `BOOTSEL`(ESP32-S3 / S2 上是 `BOOT`)两秒再松开, 然后修 `boot.py` |
| USB HID 设备未被系统识别 | 确认 `boot.py` 启用了 HID 描述符;拔插一次 |
| 串口没数据 | 确认 `boot.py` 是本仓库原样的那份;确认连的是 **data** 端口不是 console |
| LED 完全不闪 | [大多数 ESP32-S3 / S2 板子](#esp32-s3--s2-板子)本来就不闪。Pico 2 上是 `code.py` 有语法错误或崩了 —— 用 Thonny / `screen` / `minicom` 连到 console 端口看 traceback |
| 只出现一个 COM 端口 | `boot.py` 没执行 —— 拔插板子(在 [ESP32-S3 / S2](#esp32-s3--s2-板子) 上是正常的) |
