#!/bin/bash
# Board-agnostic hardware/kernel feasibility probe. Uses only base userspace +
# /sys (no i2c-tools/gpiod/can-utils), so it runs on a minimal image untouched.
# Audits CAN / I2C / SPI / UART / camera / GPIO. Writes a report to $1 (or stdout).
set -uo pipefail

OUT="${1:-/dev/stdout}"
exec > "${OUT}" 2>&1

# Kernel config options worth knowing about, controller drivers included.
CFG='CONFIG_CAN|CONFIG_I2C|CONFIG_SPI|CONFIG_GPIO|CONFIG_PINCTRL|CONFIG_SERIAL_|CONFIG_VIDEO|MCP251|SLCAN|GS_USB|SPIDEV|I2C_CHARDEV|RTC_DRV_PCF8523'

section() { echo; echo "===== $1 ====="; }

section "system"
uname -a
for f in /etc/armbian-release /etc/os-release; do
    [ -r "$f" ] && { echo "--- $f ---"; grep -E 'BOARD|LINUXFAMILY|BRANCH|VERSION|PRETTY_NAME' "$f"; }
done

section "kernel config"
if [ -r /proc/config.gz ]; then
    zcat /proc/config.gz | grep -E "${CFG}" | sort
elif [ -r "/boot/config-$(uname -r)" ]; then
    grep -E "${CFG}" "/boot/config-$(uname -r)" | sort
else
    echo "no kernel config exposed (CONFIG_IKCONFIG off and no /boot/config-*)"
fi

section "loaded modules (peripherals)"
lsmod | grep -iE 'can|mcp25|slcan|gs_usb|spi|spidev|i2c|gpio|pinctrl|v4l|video|unicam' || echo "none matching"

section "modules available to load (modinfo)"
for m in can can_raw can_bcm mcp251x mcp251xfd slcan gs_usb vcan \
         i2c-dev spidev rtc-pcf8523 v4l2-common; do
    if modinfo "$m" >/dev/null 2>&1; then echo "available: $m"; else echo "MISSING : $m"; fi
done

section "boot config / device-tree overlays"
for f in /boot/armbianEnv.txt /boot/firmware/config.txt /boot/config.txt \
         /boot/extlinux/extlinux.conf /boot/boot.cmd; do
    [ -r "$f" ] && { echo "--- $f ---"; grep -vE '^\s*#|^\s*$' "$f"; }
done
echo "--- overlay dirs ---"
for d in /boot/firmware/overlays /boot/overlays /boot/dtb/*/overlay \
         /boot/dtb/overlays /boot/overlay-user; do
    [ -d "$d" ] && echo "present: $d ($(ls "$d" 2>/dev/null | wc -l) overlays)"
done

section "device nodes"
for pat in '/dev/i2c-*' '/dev/spidev*' '/dev/ttyAMA*' '/dev/ttyS*' '/dev/ttyAS*' \
           '/dev/ttyUSB*' '/dev/ttyACM*' '/dev/video*' '/dev/rtc*'; do
    # shellcheck disable=SC2086
    ls -ld $pat 2>/dev/null || echo "none: $pat"
done

section "I2C buses"
if command -v i2cdetect >/dev/null; then i2cdetect -l 2>/dev/null; fi
ls -1 /sys/class/i2c-dev/ 2>/dev/null || echo "no i2c-dev class (bus not enabled / i2c-dev not loaded)"

section "SPI (/sys)"
ls -1 /sys/class/spidev/ 2>/dev/null || echo "no spidev (SPI not enabled / spidev not loaded)"
ls -1 /sys/bus/spi/devices/ 2>/dev/null || true

section "CAN interfaces"
ip -details -brief link show type can 2>/dev/null || echo "no CAN netdev (expected until controller driver + DT are active)"

section "Wi-Fi"
ip -brief link show 2>/dev/null
for r in /sys/class/rfkill/*; do
    [ -e "$r" ] && echo "$(basename "$r"): type=$(cat "$r/type") name=$(cat "$r/name") soft=$(cat "$r/soft") hard=$(cat "$r/hard")"
done
ls -d /lib/firmware/aic8800* /lib/firmware/brcm /lib/firmware/rtw8* 2>/dev/null || echo "no known Wi-Fi firmware dir"
systemctl is-enabled wpa_supplicant@wlan0.service 2>&1
systemctl is-active wpa_supplicant@wlan0.service 2>&1
dmesg 2>/dev/null | grep -iE 'aic|wlan|cfg80211|brcmfmac|firmware' | tail -30

# Only on boards built with a COGIP shield overlay.
if [ -e /boot/overlay-user/cogip-shield.dtbo ]; then
    section "COGIP shield"
    grep -E '^(overlays|user_overlays)=' /boot/armbianEnv.txt 2>/dev/null
    echo "--- kernel messages ---"
    dmesg 2>/dev/null | grep -iE 'mcp251|pcf8523|spi3|2543000|twi0|2510000|overlay|rtc' | tail -40
    echo "--- I2C (twi0 = 2510000) ---"
    bus=$(i2cdetect -l 2>/dev/null | grep -i '2510000' | cut -f1 | sed 's/i2c-//')
    if [ -n "${bus}" ]; then
        echo "twi0 is i2c-${bus} (expect UU at 0x68 = RTC bound, 3c = OLED if plugged)"
        i2cdetect -y "${bus}" 2>&1
    else
        echo "twi0 adapter not found (overlay not applied?)"
    fi
    echo "--- RTC ---"
    for r in /sys/class/rtc/rtc*; do
        [ -e "$r" ] && echo "$(basename "$r"): $(cat "$r/name" 2>/dev/null) time=$(cat "$r/date" 2>/dev/null) $(cat "$r/time" 2>/dev/null)"
    done
    ls /sys/class/rtc/ 2>/dev/null | grep -q . || echo "no RTC device"
    echo "--- SPI devices ---"
    for d in /sys/bus/spi/devices/*; do
        [ -e "$d" ] && echo "$(basename "$d"): modalias=$(cat "$d/modalias" 2>/dev/null) driver=$(basename "$(readlink "$d/driver" 2>/dev/null)" 2>/dev/null)"
    done
    echo "--- CAN ---"
    ip -details -statistics link show can0 2>&1
    echo
fi

section "GPIO"
if command -v gpiodetect >/dev/null; then gpiodetect 2>/dev/null; fi
ls -1 /sys/bus/gpio/devices/ 2>/dev/null || echo "no gpio devices"
for c in /sys/class/gpio/gpiochip*; do
    [ -e "$c" ] && echo "$(basename "$c"): $(cat "$c/label" 2>/dev/null) ($(cat "$c/ngpio" 2>/dev/null) lines)"
done
# Per-line view: gives the line offset of each SoC pin and who already owns it.
if command -v gpioinfo >/dev/null; then echo "--- gpioinfo ---"; gpioinfo 2>/dev/null; fi

section "DONE"
echo "Report: ${OUT}"
