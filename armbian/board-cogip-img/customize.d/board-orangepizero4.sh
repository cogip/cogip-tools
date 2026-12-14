#!/bin/bash
# Orange Pi Zero 4 (Allwinner A733, Armbian family sun60iw2, vendor kernel 6.6)
# board specifics. Same two contexts as board-rpi4b.sh:
#  - appended to the Armbian build config: registers the hooks below;
#  - sourced by customize-image.sh in the chroot: provides the variables.
#
# The board config only exists on Armbian main (not v26.08) and only with
# BRANCH=vendor.

# --- customize-image.sh variables ---
CONSOLE_TTY="ttyS0"          # uart0 on the 3-pin debug header
BOARD_MASK_UNITS=""
BOARD_GPIO_SWD=""            # no GPIO-SWD on this board
BOARD_PURGE_PACKAGES=""

# --- Armbian hook: kernel drivers for the COGIP shield ---
# The family config has no CAN stack at all ("# CONFIG_CAN is not set") and no
# PCF8523 RTC driver, so there is nothing to load as a module: the kernel has
# to be rebuilt with them. I2C_CHARDEV, GPIO_CDEV and SPI_SPIDEV are already on.
function custom_kernel_config__cogip_shield() {
    opts_m+=("CAN" "CAN_RAW" "CAN_DEV" "CAN_VCAN")
    opts_y+=("CAN_NETLINK" "CAN_CALC_BITTIMING")
    opts_m+=("CAN_MCP251XFD")       # MCP2518FD on spi3
    opts_m+=("RTC_DRV_PCF8523")     # PCF8523 on twi0
}

# --- Armbian hook: COGIP shield device-tree overlay ---
# Same scheme as board-rpi4b.sh: the hook keeps the logic, the data lives in the
# rootfs overlay (usr/local/lib/cogip-config/, removed at the end so it does not
# ship). The overlay source is compiled and enabled as a user overlay; the family
# boot script applies /boot/overlay-user/<name>.dtbo for every name in
# user_overlays=. Runs on the final image, after armbianEnv.txt is complete.
function pre_umount_final_image__zzz_cogip_shield() {
    local dts="${MOUNT}/usr/local/lib/cogip-config/shield-${BOARD}.dts"
    local env="${MOUNT}/boot/armbianEnv.txt"
    if [[ ! -f "${dts}" ]]; then
        display_alert "COGIP: missing shield overlay source" "${dts}" "wrn"
        return 0
    fi
    [[ -f "${env}" ]] || exit_with_error "COGIP: no armbianEnv.txt to enable the shield overlay" "${env}"

    display_alert "COGIP: shield overlay" "${BOARD}" "info"
    mkdir -p "${MOUNT}/boot/overlay-user"
    # The disabled spidev@0 and can@0 share chip select 0 on purpose.
    run_host_command_logged dtc -@ -I dts -O dtb -W no-unique_unit_address \
        -o "${MOUNT}/boot/overlay-user/cogip-shield.dtbo" "${dts}"

    if grep -q '^user_overlays=' "${env}"; then
        grep -q '^user_overlays=.*\bcogip-shield\b' "${env}" \
            || sed -i 's/^user_overlays=.*/& cogip-shield/' "${env}"
    else
        echo "user_overlays=cogip-shield" >> "${env}"
    fi

    rm -rf "${MOUNT}/usr/local/lib/cogip-config"
}
