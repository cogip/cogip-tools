# Armbian Images

The `armbian/board-cogip-img` directory builds the COGIP images for the beacon
and the robots with [Armbian](https://www.armbian.com/), then flashes them on a
micro SD card. Armbian supports many boards with one build framework, so adding
a board is one board fragment (plus a device-tree overlay for its shield); the
packages, the COGIP tools and the services are shared by all boards.

Supported boards:

| `BOARD` | Hardware | Used for |
|---|---|---|
| `rpi4b` | Raspberry Pi 4, Raspberry Pi 5 | robot and ninja (Pi 4), beacon (Pi 5) |
| `orangepizero4` | Orange Pi Zero 4 (Allwinner A733) + COGIP shield | PAMI |

The board follows `ROBOT_ID` (PAMIs on `orangepizero4`, the others on `rpi4b`);
set `BOARD=` to override it, e.g. `BOARD=rpi4b` for a PAMI on a Pi 4.

Internal details (base image cache, build hooks, bootloader EEPROM pinning) are
in `armbian/board-cogip-img/README.md`.

## Requirements

A Debian or Ubuntu host. The Armbian build runs in its own Docker container, so
the host only needs:

```sh
sudo apt install docker.io git qemu-user-static binfmt-support util-linux bmap-tools device-tree-compiler
sudo usermod -aG docker "$USER"   # then log out and back in
```

- `docker`: Armbian builds the base image in its container.
- `qemu-user-static`, `binfmt-support`: run the ARM 64-bit chroot on the host.
- `git`: fetches the pinned Armbian release.
- `util-linux` (`losetup`, `mount`): writes the per-robot files into the image.
- `bmap-tools`: fast flashing (`dd` is used otherwise).
- `device-tree-compiler`: compiles the board device-tree overlays.

The git submodules are not needed to build the images.

## ROBOT_ID

`ROBOT_ID` is the only setting. It selects the services, the robot
configuration, the hostname and the Wi-Fi address:

| `ROBOT_ID` | Image | Hostname | Wi-Fi IP |
|---|---|---|---|
| 0 | beacon | `beacon` | `192.168.2.100` |
| 1 | robot | `robot1` | `192.168.2.101` |
| 2 | ninja | `robot2` | `192.168.2.102` |
| 3-9 | PAMI | `robot3`... | `192.168.2.103`... |

On the robots, the wired port `eth0` is the fixed `192.168.3.1/24`, the link to
the MCU board.

On robots 2 and up, the MCU board is `192.168.3.10` and logs to the
robot host syslog (`journalctl -t robot-motion-control`). The host forwards UDP
port 9010 to the board TFTP updater, so the firmware can be flashed from the
Wi-Fi network: `make flash-net NET_GATEWAY=192.168.2.103` (ROBOT_ID 3).

## Wi-Fi

The robots connect to the beacon network as a Wi-Fi client, with the static IP
above. The network comes from a `wpa_supplicant` file next to `build.sh`:

- **Cup network (default)**: without any file, the robots use the committed
  `wpa_supplicant.cup.conf` (`COGIP_5G`, the beacon network).
- **Your own network**: create `armbian/board-cogip-img/wpa_supplicant.conf`.
  It is ignored by git and wins over the cup network:

```
country=FR
ctrl_interface=DIR=/var/run/wpa_supplicant GROUP=netdev
update_config=1

network={
    ssid="MY_NETWORK"
    psk="my passphrase"
}
```

  To avoid storing the passphrase in clear, replace the `psk` line with the
  hashed value printed by `wpa_passphrase MY_NETWORK "my passphrase"`.

- **Beacon**: its Wi-Fi is the uplink to the venue network, so it has no
  default: without a `wpa_supplicant.conf`, the beacon image has no Wi-Fi.

The robots get a static IP in `192.168.2.0/24` with `192.168.2.100` as gateway
and DNS. On a dev network using another range, set `BEACON_IP` to an address of
that range at build time (for example `BEACON_IP=192.168.1.100`): the robot
addresses follow (`192.168.1.101`...).

The Wi-Fi file is written per robot at the end of the build, so changing it
only re-runs the fast last step, not the full image build.

## SSH

The public keys of the builder (`~/.ssh/*.pub`) are copied into the image as
root authorized keys, so `ssh root@<ip>` works on first boot. To bake other keys,
put an `authorized_keys` file next to `build.sh`. The root password is `cogip`
by default (`COGIP_ROOT_PASSWORD` to change it).

## Build

```sh
cd armbian/board-cogip-img
ROBOT_ID=1 ./build.sh                          # robot (Pi 4)
ROBOT_ID=0 ./build.sh                          # beacon (Pi 5)
ROBOT_ID=3 ./build.sh                          # PAMI (Orange Pi Zero 4)
BOARD=rpi4b ROBOT_ID=3 ./build.sh              # PAMI on a Pi 4
```

The image is written to
`../../../armbian-build/output/images/board-cogip-img-<suffix>-<board>.img`
(suffix `robot1`, `pami3`, `beacon`...).

The build has two steps:

1. **Base image**, one per kind of image (robot, PAMI, beacon) and board: the
   system, the packages and the COGIP tools. The first build is long: it fetches
   Armbian, builds the kernel and compiles `cogip.cpp` under emulation. It is
   then reused until the code or the recipe changes.
2. **Per-robot files**, a few seconds: configuration, hostname, IP, SSH keys and
   Wi-Fi are written into a copy of the base image. So building `ROBOT_ID=4`
   right after `ROBOT_ID=3` is fast.

The second step asks for `sudo`: writing into the image means mounting its
partition (`losetup` + `mount`), which only root can do, and the files written
there must belong to root (sshd rejects keys that do not).

## Flash

```sh
ROBOT_ID=3 ./flash.sh /dev/sdX                 # same ROBOT_ID (and BOARD) as the build
```

`/dev/sdX` is the whole SD card, not a partition. The card is erased: the script
refuses the host system disk and asks for `oui` before writing.

## Self-test

The images ship [cukinia](https://github.com/savoirfairelinux/cukinia) with
tests driven by the image's own configuration: services, Wi-Fi and Ethernet
addresses, CAN, the MCU (network, CAN game reset, boot and OTOS from its syslog),
serial ports, GPIO lines, I2C devices and board-specific checks.
They run once the boot is over:

```sh
journalctl -u cogip-selftest    # result of the boot run
cukinia                         # run them again by hand
```

## Adding a board or a target

Armbian runs one script in the image chroot at the end of its build
(`userpatches/customize-image.sh`) and calls build hooks, bash functions with
reserved names (`pre_umount_final_image__*`, `custom_kernel_config__*`...), when
they are defined in its config. On top of that, `customize.d/` splits what is
specific from what is shared:

| File | Content |
|---|---|
| `userpatches/customize-image.sh` | generic: packages, COGIP tools, services, cleanup |
| `customize.d/board-<board>.sh` | per board: serial console, masked services, GPIO-SWD, purged packages, build hooks |
| `customize.d/board-<board>.d/*.dts` | per board, optional: device-tree overlays for its shield, compiled on the host |
| `customize.d/target-<target>.sh` | per image kind (`robot`, `pami`, `beacon`): extra packages, enabled services |
| `env/environment.<class>[-<board>]` | per robot class, optionally per board: ports, pins and settings of the COGIP tools |

The build stages the matching board and target fragments into the chroot, where
`customize-image.sh` sources them and removes them before the image is closed.
The board fragment is also appended to the Armbian config, so its hooks run
during the Armbian build (for instance the Raspberry Pi `config.txt` overlays,
or the extra kernel drivers and the `user_overlays` setting of the Orange Pi).

Adding a board is one `board-<board>.sh` file, plus `board-<board>.d/` when it
has a shield and an `env/environment.<class>-<board>` when its ports or pins
differ. The generic part is untouched.
