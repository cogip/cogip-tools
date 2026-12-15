#!/bin/bash
# Orange Pi Zero 4 (Allwinner A733, sun60iw2) + COGIP PAMI shield. Same two
# contexts as board-rpi4b.sh: appended to the Armbian build config (hooks below),
# and sourced by customize-image.sh in the chroot (variables). The shield DT
# overlay lives in board-orangepizero4.d/, compiled on the host by build-base.sh.

# --- customize-image.sh variables ---
CONSOLE_TTY="ttyS0"                     # UART0 on header pins 8/10 (PB9/PB10)
BOARD_MASK_UNITS=""
BOARD_GPIO_SWD=""                       # openocd GPIO-SWD is Pi-only (bcm2835gpio)
BOARD_PURGE_PACKAGES=""
BOARD_SKIP_UNITS="cogip-mcu-logger"     # MCU console comes over syslog, no UART

# --- Armbian hook: load the shield overlay ---
function pre_umount_final_image__zzz_cogip_user_overlays() {
    local env="${MOUNT}/boot/armbianEnv.txt" o list=""
    for o in "${MOUNT}"/boot/overlay-user/*.dtbo; do
        [[ -f "${o}" ]] && list+="${list:+ }$(basename "${o}" .dtbo)"
    done
    [[ -n "${list}" && -f "${env}" ]] || { display_alert "COGIP: no user overlay set" "${env}" "wrn"; return 0; }
    sed -i '/^user_overlays=/d' "${env}"
    echo "user_overlays=${list}" >> "${env}"
    display_alert "COGIP: user_overlays=${list}" "orangepizero4" "info"
}

# --- Armbian hook: optional Wi-Fi/BT config, its absence logs an error ---
function pre_umount_final_image__cogip_aic8800_hw_config() {
    local f="${MOUNT}/lib/firmware/aic8800d80/aichw.conf"
    [[ -d "${f%/*}" && ! -f "${f}" ]] && echo "# driver defaults" > "${f}"
    return 0
}

# --- Armbian hook: shield drivers missing from the vendor config ---
function custom_kernel_config__cogip_pami_shield() {
    # Runs twice; only the second pass has a .config (see board-rpi4b.sh).
    kernel_config_modifying_hashes+=("cogip_pami_shield=CAN,MCP251XFD,PCF8523,I2C_CHARDEV,-UFS,-PCIE,-DRM,-SOUND,-GOODIX,-HYM8563,-NPU,-DDR_CCU")
    [[ -f .config ]] || return 0
    # Hardware the Zero 4 or the PAMI lacks (the vendor config is the 4 Pro one).
    # UFS, eMMC and the PCIe FPC are footprints left unpopulated on our boards:
    # re-enable AW_UFS / AW_PCIE_RC (and sdc2 in the overlay) for a board that has them.
    kernel_config_set_n CONFIG_AW_UFS
    kernel_config_set_n CONFIG_AW_PCIE_RC
    kernel_config_set_n CONFIG_AW_DRM
    kernel_config_set_n CONFIG_SOUND
    kernel_config_set_n CONFIG_TOUCHSCREEN_GOODIX
    kernel_config_set_n CONFIG_RTC_DRV_HYM8563
    kernel_config_set_n CONFIG_AW_NNA_VIP
    # Needs DRAM parameters the bootloader does not pass; DRAM runs at its boot rate
    kernel_config_set_n CONFIG_AW_DDR_CCU
    kernel_config_set_n CONFIG_AW_DMC_DEVFREQ
    kernel_config_set_m CONFIG_CAN
    kernel_config_set_m CONFIG_CAN_RAW
    kernel_config_set_m CONFIG_CAN_BCM
    kernel_config_set_m CONFIG_CAN_DEV
    kernel_config_set_y CONFIG_CAN_NETLINK
    kernel_config_set_y CONFIG_CAN_CALC_BITTIMING
    kernel_config_set_m CONFIG_CAN_VCAN
    kernel_config_set_m CONFIG_CAN_MCP251XFD
    kernel_config_set_m CONFIG_RTC_DRV_PCF8523
    kernel_config_set_y CONFIG_I2C_CHARDEV
}
