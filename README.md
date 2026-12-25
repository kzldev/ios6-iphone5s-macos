# iOS 6 on the iPhone 5s

iOS 6.1.4 running natively on the iPhone 5s (iPhone6,1 / n51ap, A7), a phone that shipped with iOS 7.

It is a port of [Skeuse](https://github.com/KiwiOnGit/Skeuse) by KiwiOnGit, which runs the 32-bit iOS 6.1.4 userland on a patched 64-bit iOS 10.2.1 kernel. Skeuse did the hard part; this repository holds the 5s port, its build scripts and an installer.

**По-русски:** порт iOS 6.1.4 на iPhone 5s на основе Skeuse. Загрузка привязанная: после каждого выключения нужен компьютер. Установка полностью стирает телефон.

## Read this first

- **Installing erases the whole phone**: iOS, all data, the partition table. Going back means a full restore.
- **Tethered.** Every cold boot needs a Linux computer and DFU mode.
- **Only iPhone6,1 (n51ap).** The scripts refuse other models. iPhone6,2 is untested.
- **Weak security.** There is no working SEP, so keychain items are only obfuscated. Code signing checks are turned off. Do not keep real accounts or private data on it.
- Tested on one phone. No warranty.

## Status

| Part | State |
| --- | --- |
| Boot from flash, tethered | works |
| Display | works, correct colours at 640x1136 |
| 32-bit programs with 4K pages | works |
| Audio | works |
| Wi-Fi | works, also after a reboot |
| Bluetooth | works, no sound over Bluetooth yet |
| Touch | works; dying after a screen lock is fixed, long use not tested |
| Location | not ported |
| GPU acceleration | works: the screen and OpenGL ES 2.0 run on Apple's native A7 driver (`device/`); games not tested |
| Installing IPAs | works over USB: `./install-ipa.sh APP.ipa` (32-bit, iOS 6 or older, not App Store encrypted) |
| Camera | front works (preview and photos); rear takes 8 MP frames and focuses, picture not checked yet; no flash or torch |
| Touch ID | SEP runs, sensor answers and is calibrated, unlock tweak installed; enrolling a finger not tested yet |
| Video decoding | works in hardware: H.264 on the A7's own decoder, 1080p at about 97 pictures/s (12.8 in software), output identical to ffmpeg's; MPEG-4 part not tested |
| Cellular | partly: the modem starts by itself, reads the SIM and stays registered (watched for 5 minutes; in an earlier run it fell to "emergency calls only"). Calls, SMS and mobile internet not tested |
| Everything else (sensors) | not tested |

## What the 5s needed

- **4K pages.** iOS 10.2.1 gives 32-bit programs 16K pages on this phone and the iOS 6 dyld fails with `mmap() error 22`. The boot-args `radar_20804515=0 -use_hwpagesize` bring back 4K, so Skeuse's 16K workarounds are dropped or undone (`tools/make_n51.py`, `tools/cache_4k_5s.py`).
- **Kernel patches moved from the SE kernel** one changed cluster at a time and checked against the surrounding code (`tools/port_fine.py`), then every pointer and branch they add is audited (`tools/audit_refs.py`).
- **No SEP.** `tools/make_nosep.py` answers AppleKeyStore calls with Skeuse's stub instead of a coprocessor that never starts.
- **Wi-Fi loader sandbox.** Apple's `wifiFirmwareLoaderLegacy` locks itself into iOS 10's sandbox, which here can refuse to open the firmware file. The build removes that step.
- **App installs.** `device/a5s_install.c` reads the identifier and entitlements from an app's own signature when Apple's check refuses it. `device/a5s_lockbot.c` fixes USB services: on the iOS 10 kernel `lockbot` could not become root again after starting the first one.
- **Camera.** `device/build_camera.py` turns Skeuse's SE plugin into a 5s one: ISP firmware `adc-athena`, tuning files and sensor modes from the 5s's own iOS 10.2.1.
- **Video.** `device/build_video.py` takes iOS 10.2.1's own 32-bit H.264 and MPEG-4 decoder plug-ins out of its cache and puts a front door at the names iOS 6 loads; Skeuse's software decoder stays as the fallback (create `/private/var/tmp/a5s-video-off` to force it). Check: `tools/vdpack.py` + `probe/vdtest.c` compare every picture with ffmpeg.
- **Cellular, in progress.** The modem has no firmware of its own; iOS loads it on every start, signed by Apple for that one modem. `device/a5s_bbload.c` reads what is needed for the signature, `tools/get_bb.py` requests it (sends the ECID and the modem's serial number to Apple), iOS 10's CommCenter then runs the modem. `tools/carrier_bundle.py` adds networks Apple has no settings for.
- **Touch ID, in progress.** The SEP only starts firmware that Apple signed for that very chip, and only if its own log (ART) knows the ticket or the ticket holds the SEP's current nonce. First time: `./boot-ios6.sh full` saves the nonce, `./get-sep.sh ECID $(cat boot/sep-nonce.txt)` requests the iOS 10.3.3 ticket (sends the ECID to Apple), then on the phone `seputil --restore` with `boot/sep-restore.img4` in the same boot. After that the SEP knows the ticket and `device/a5s_sepstart.sh` is meant to start it on every boot (not tested over a reboot yet). A refused ticket panics the phone. `seputil --preflight --restore` is NOT a dry run.
- **Writable flash from a ramdisk.** The iOS 12 storage driver enables writes only with `nand-enable-reformat` set. Without it the first write panics the kernel.
- **usbmuxd** hides a device that has no lockdownd; `usb-ssh.sh` runs it with `--no-preflight`.

## Requirements

- x86_64 Linux, about 30 GB free, `python3`, `libimobiledevice` tools (`iproxy`), `usbmuxd`
- [Legacy iOS Kit](https://github.com/LukeZGD/Legacy-iOS-Kit) in `~/Legacy-iOS-Kit` (or set `KIT=`): it provides gaster, irecovery, img4, iBoot64Patcher and sshpass
- Python packages in `venv/`: `pyimg4 remotezip numpy capstone unicorn`, plus whatever Skeuse's tools ask for
- Only for the display test ramdisk: Theos with an armv7s toolchain, `arm-none-eabi-gcc`

No Apple files are included. The scripts work on firmware you download from Apple.

## Build

```sh
git clone https://github.com/KiwiOnGit/Skeuse third_party/Skeuse
git -C third_party/Skeuse checkout d1459a9
python3 -m venv venv && venv/bin/pip install pyimg4 remotezip numpy capstone unicorn
```

1. Put these in `ipsw/`: `iPhone5,1_6.1.4_10B350.ipsw`, `iPhone6,1_10.2.1_14D27.ipsw`, `iPhone8,4_10.2.1_14D27.ipsw`.
2. Create `boot/keys.txt` with the 5s 10.2.1 iBSS and iBEC keys (format at the top of `prepare.sh`).
3. Run:

```sh
./prepare.sh
./build-iboot.sh
./build-kernel.sh
./build-rootfs.sh
```

4. Have Legacy iOS Kit build its SSH ramdisk for the 5s with iOS 12.0 (16A366), then point the script at the folder with the results: `./prepare.sh ssh ~/Legacy-iOS-Kit/tmpXXXX`

## Install (erases the phone)

Each step starts from DFU: hold Power+Home for 10 s, release Power, keep Home about 10 s more. If gaster asks, replug the cable.

```sh
./boot-ssh.sh check && ./disk-check.sh        # read-only
```

The report must show one GPT with a single APFS container and "primary and backup agree". Only then accept it:

```sh
echo "checked" > work/flash/CHECK_OK
./boot-ssh.sh install && ./flash-ios6.sh      # new partition table, reboots
./boot-ssh.sh install && ./flash-ios6.sh      # DFU again: formats and writes iOS 6
```

`./usb-ssh.sh undo` puts the normal usbmuxd back afterwards.

## Boot

```sh
./boot-ios6.sh full
```

`./boot-ios6.sh screen` runs a display test from RAM and leaves the flash alone. Its ramdisk (`build-ramdisk.sh`) needs the decrypted iOS 6.1.4 restore ramdisk and a bash from an SSH ramdisk, which `prepare.sh` does not set up.

## Install apps

```sh
./install-ipa.sh APP.ipa
```

The phone must be booted and connected over USB. Apps bought in the App Store are encrypted and will not install.

## macOS (Apple silicon)

This fork also builds and runs on macOS arm64. What differs from Linux:

- `tools/platform.sh` is sourced by every script: it picks `$KIT/bin/macos` instead of `bin/linux/x86_64`, the Theos toolchain at `~/theos/toolchain/darwin/arm64/bin`, and adds small host shims (`port_open`, `usb_serial` via `ioreg`, no apple_mfi_fastcharge check).
- `tools/setup-macos.sh` creates that Theos toolchain dir from Xcode's clang/ld and Homebrew's ldid, makes the venv (`pyimg4 remotezip numpy capstone unicorn zstandard`) and warns when the volume is too small (~30 GB needed for the build).
- `./usb-ssh.sh` runs a private usbmuxd on `/tmp/a5s-usbmuxd.sock` without root; `tools/platform.sh` points iproxy at it with `USBMUXD_SOCKET_ADDRESS`.
- `boot-ssh.sh` and `boot-ios6.sh` wait up to three minutes for the phone to enter DFU mode.
- The iOS 9.3 SDK ships IOKit only as a `.tbd` and no longer lists the string builtins in its tbd files: `device/build_video.py` generates a minimal `IOKit/IOKitLib.h`, and `device/build.sh` / `device/build_cellular.sh` link small local copies of `memcpy`/`memset`/`strcmp`.

Build outputs (`work/rootfs/image/root.tar`, `data.tar`, `manifest.txt`) and the boot images stay untracked.

## Credits

- [KiwiOnGit/Skeuse](https://github.com/KiwiOnGit/Skeuse): the original port, kernel patches, overlay and tools
- [Legacy iOS Kit](https://github.com/LukeZGD/Legacy-iOS-Kit) and the authors of the tools it bundles
- 5s port by RosemaryDude, written with Claude Code
- macOS (Apple silicon) support added with Capy; see `tools/platform.sh` and `tools/setup-macos.sh`

GPL-2.0, like Skeuse. Not affiliated with Apple.
