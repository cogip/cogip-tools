# board-probe-img: board feasibility probe

Goal: on **any** board (rpi4b, Rockchip rock-5b, ...), build a minimal Armbian
image that boots on its own and reports, on real hardware, what the stock
vendor kernel offers for the COGIP peripherals: CAN, I2C, SPI, UART, camera,
GPIO. This decides, per board, what is ready as modules/overlays vs what (if
anything) needs a kernel change, before porting any COGIP customization.

The image is deliberately minimal (`BUILD_MINIMAL=yes`, no desktop). Only a few
small, on-topic tools are installed: `i2c-tools`, `gpiod` and `can-utils` for
the probe (which still falls back to `/sys` when a tool is missing), and
`wpasupplicant` and `iw` for the optional Wi-Fi.

A board that has a COGIP shield overlay is the exception to "stock kernel": its
kernel is rebuilt with the shield drivers (see the Orange Pi Zero 4 below).

## 1. Build

Needs Docker (Armbian builds in a container) and ~25 GB free disk. Pick the
board; the name is whatever `armbian/build`'s `./compile.sh` lists.

```sh
./build.sh                # defaults to BOARD=rpi4b
BOARD=rock-5b ./build.sh
BOARD=rock-5b BRANCH=vendor RELEASE=noble ./build.sh
```

Env vars: `BOARD` (default `rpi4b`), `BRANCH` (default `current`), `RELEASE`
(default `trixie`), `ARMBIAN_BUILD_DIR`, `ARMBIAN_REF`, `COGIP_ROOT_PASSWORD`
(default `cogip`). Output image lands in `armbian-build/output/images/`.

The built image:
- is **root-only**, password `cogip` (override with `COGIP_ROOT_PASSWORD`), with
  the Armbian firstlogin wizard disabled (no interactive user creation);
- runs `cogip-hw-report.service` once at first boot;
- brings Ethernet up by DHCP; Wi-Fi only if you stage a config (below).

## 2. Boot and collect the report

Flash (`dd` or balena-etcher), boot the board, wait ~1 min. The report is
written to the **boot partition** as `cogip-hw-report.txt` (and `/root/`), so
you can just pull the SD and read it from any PC, no network needed:

```sh
# boot partition is the first one; mount it and read the report
cat /media/$USER/*/cogip-hw-report.txt
```

Over the network instead: `ssh root@<ip>` then `cat /root/cogip-hw-report.txt`.

Send the report back; it drives the per-board decision.

## 3. Wi-Fi (optional)

The feasibility report does not need the network. If you still want Wi-Fi,
drop a filled `wpa_supplicant.conf` next to `build.sh` (gitignored, holds the
passphrase) before building:

```
country=FR
ctrl_interface=DIR=/run/wpa_supplicant GROUP=netdev
update_config=1
network={
    ssid="YOUR_SSID"
    psk="YOUR_PASSPHRASE"
}
```

It is board-agnostic: a systemd `.link` renames any wireless interface to
`wlan0` at boot (whatever the board calls it, e.g. `wlP1p1s0`), so the stock
`wpa_supplicant@wlan0` template unit just works; systemd-networkd does DHCP by
matching `Type=wlan`.

Note: Armbian's `armbian_first_run.txt` no longer configures the network (its
`FR_net_*` keys are ignored); the stack is systemd-networkd + wpa_supplicant.

## What this probe reports

- kernel + board/Armbian release
- kernel config for CAN / I2C / SPI / UART / camera / GPIO (`/proc/config.gz`)
- loaded modules + which of the key drivers are loadable (`modinfo`)
- boot config and device-tree overlay dirs present
- device nodes (`/dev/i2c-*`, `/dev/spidev*`, UARTs, `/dev/video*`, `/dev/rtc*`)
- I2C/SPI/GPIO via `/sys`, CAN netdevs via `ip`, per-line `gpioinfo`
- Wi-Fi: interfaces, rfkill, firmware dirs, `wpa_supplicant@wlan0` state
- COGIP shield (boards with a shield overlay): overlay enabled, I2C scan of the
  shield bus, RTC, SPI devices, `can0`

## Orange Pi Zero 4

Allwinner A733 board. Its board config only exists on Armbian
`main` (not in the `v26.08` release pinned by `board-cogip-img`) and only with
the vendor kernel. This script never switches an existing checkout, so use a
separate one:

```sh
BOARD=orangepizero4 BRANCH=vendor ARMBIAN_REF=main \
ARMBIAN_BUILD_DIR=$HOME/armbian-build-main ./build.sh
```

The build also runs on macOS (Apple Silicon, Docker Desktop): Armbian then
needs `brew install bash coreutils git` and a checkout under the home
directory, hence `$HOME` above.

This board has a single partition: the report is in `/boot` of the rootfs
(ext4), not on a FAT boot partition. The serial console is `ttyS0` (115200) on
the 3-pin debug header.

### COGIP shield bring-up

A board that has a `shield-<board>.dts` overlay source next to the `config.txt`
fragments (`../board-cogip-img/userpatches/overlay/usr/local/lib/cogip-config/`)
is built with its board fragment (`../board-cogip-img/customize.d/board-<board>.sh`):
the kernel drivers the shield needs (kernel rebuild), the device-tree overlay
(`/boot/overlay-user/cogip-shield.dtbo`, enabled through `user_overlays=`), and
`can0` (CAN-FD 500k/1M, systemd-networkd). The report gains a "COGIP shield"
section. Only the Orange Pi Zero 4 has one today; other boards still get the
plain probe of their stock kernel.

Orange Pi Zero 4 shield (`hardware/orange-pi-zero-4-shield`) pinout, GPIO line =
bank x 32 + pin on `gpiochip0`:

| Function | Header pin | SoC pin | Linux |
|---|---|---|---|
| I2C SDA / SCL (RTC PCF8523 @0x68, J10) | 3 / 5 | PB3 / PB2 | twi0 |
| SPI3 MOSI / MISO / SCLK / CS (MCP2518FD) | 19 / 21 / 23 / 24 | PE2 / PE3 / PE1 / PE0 | spi3 |
| CAN interrupt | 31 | PB4 | line 36 |
| RTC interrupt (not used by the overlay) | 26 | PE4 | line 132 |
| Blink LED | 7 | PD0 | line 96 |
| RGB LED R / G / B (J9) | 36 / 37 / 38 | PD13 / PD16 / PD17 | lines 109 / 112 / 113 |
| Switched 5 V enable (J7, J8, J11) | 15 | PE11 | line 139 |

Manual checks once booted with the shield (the report covers I2C/RTC/SPI/CAN
detection; these drive outputs, so they are not run automatically):

```sh
gpioset -c gpiochip0 96=1                  # blink LED on, Ctrl-C to release
gpioset -c gpiochip0 109=1 112=1 113=1     # RGB LED
gpioset -c gpiochip0 139=1                 # switched 5 V on
hwclock -w -f /dev/rtc0 && hwclock -r -f /dev/rtc0
candump can0                               # with a motor board on the bus
```
