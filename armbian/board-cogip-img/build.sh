#!/bin/bash
# Build a COGIP image. Two phases (see lib/): a heavy per-TARGET BASE image built
# once under qemu (packages + cogip wheel + services), then a fast host-side
# PROVISION of the per-robot data (env/hostname/IP/keys) onto a copy of that base.
#
#   ./build.sh                 # ROBOT_ID=1 (robot, rpi4b)
#   ROBOT_ID=2 ./build.sh      # ninja (rpi4b)
#   ROBOT_ID=3 ./build.sh      # pami (orangepizero4)
#   ROBOT_ID=0 ./build.sh      # beacon (rpi4b, boots the Pi5)
#   BASE_REBUILD=1 ROBOT_ID=3 ./build.sh   # force a base rebuild
#   BOARD=rpi4b ROBOT_ID=3 ./build.sh      # pami on a Pi4
#
# The base is rebuilt only when the app source changes; a different ROBOT_ID of
# the same TARGET just re-provisions (seconds). The provision needs sudo (loop-mount).
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)

ROBOT_ID="${ROBOT_ID:-1}"                  # 0=beacon, 1=robot, 2=ninja, 3-9=pami
source "${SCRIPT_DIR}/lib/derive.sh"
BOARD="${BOARD:-$(cogip_default_board)}"
# Kernel branch per board, overridable with BRANCH=
case "${BOARD}" in
    rpi4b)         DEFAULT_BRANCH="legacy" ;;   # rpi-6.12.y: downstream unicam (CSI camera via libcamera); 6.18/current ships the upstream unicam that the vc4 pipeline cannot drive
    orangepizero4) DEFAULT_BRANCH="vendor" ;;   # Orange Pi 6.6 BSP, the only A733 kernel with full peripheral support
    *)             DEFAULT_BRANCH="current" ;;
esac
BRANCH="${BRANCH:-${DEFAULT_BRANCH}}"
RELEASE="${RELEASE:-trixie}"
BEACON_IP="${BEACON_IP:-192.168.2.100}"    # base addr; ROBOT_ID adds to the last octet

source "${SCRIPT_DIR}/lib/build-base.sh"
source "${SCRIPT_DIR}/lib/provision.sh"
source "${SCRIPT_DIR}/lib/eeprom.sh"
source "${SCRIPT_DIR}/lib/cukinia.sh"

cogip_derive   # -> TARGET CLASS CLASS_LC SUFFIX HOSTNAME IP_PREFIX IP_LAST COGIP_IP

ARMBIAN_BUILD_DIR="${ARMBIAN_BUILD_DIR:-${SCRIPT_DIR}/../../../armbian-build}"
ARMBIAN_REPO="https://github.com/armbian/build"
ARMBIAN_REF="${ARMBIAN_REF:-v26.11.0-trunk.166}"   # Armbian tag (or commit), pinned for reproducibility
if [ ! -d "${ARMBIAN_BUILD_DIR}/.git" ]; then
    echo "Cloning armbian/build @ ${ARMBIAN_REF} into ${ARMBIAN_BUILD_DIR}"
    git init -q "${ARMBIAN_BUILD_DIR}"
    git -C "${ARMBIAN_BUILD_DIR}" remote add origin "${ARMBIAN_REPO}"
fi
if [ "$(git -C "${ARMBIAN_BUILD_DIR}" rev-parse -q --verify HEAD 2>/dev/null)" != \
     "$(git -C "${ARMBIAN_BUILD_DIR}" rev-parse -q --verify "${ARMBIAN_REF}^{commit}" 2>/dev/null || echo none)" ]; then
    echo "Checking out armbian/build @ ${ARMBIAN_REF}"
    git -C "${ARMBIAN_BUILD_DIR}" fetch -q --depth 1 origin "${ARMBIAN_REF}"
    git -C "${ARMBIAN_BUILD_DIR}" checkout -q --detach FETCH_HEAD
    # Keep the tag locally so the check above matches on the next run
    [[ "${ARMBIAN_REF}" =~ ^[0-9a-f]{40}$ ]] || git -C "${ARMBIAN_BUILD_DIR}" tag -f "${ARMBIAN_REF}" FETCH_HEAD >/dev/null
fi

UP="${ARMBIAN_BUILD_DIR}/userpatches"
IMAGES_DIR="${ARMBIAN_BUILD_DIR}/output/images"
REPO_ROOT=$(cd "${SCRIPT_DIR}/../.." && pwd)
mkdir -p "${UP}" "${IMAGES_DIR}"

echo "Target: ROBOT_ID=${ROBOT_ID} TARGET=${TARGET} CLASS=${CLASS} HOSTNAME=${HOSTNAME} IP=${COGIP_IP}"
cogip_ensure_base   # -> BASE_IMG
cogip_provision         # -> IMG

echo
echo "Done. Image: ${IMG}"
