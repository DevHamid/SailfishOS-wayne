# Boot mechanics — hybris-boot / switchroot on A-only sdm660 (wayne)

*Researched directly by Dev (provider down). Citations on every claim. Uncertainty marked.
Last checked 2026-12-06.*

## 1. The switchroot model (how hybris boots Sailfish without wiping Android)
From the official HADK docs — this is the authoritative model wayne will follow:
- **`hybris-boot.img`** (kernel + custom initrd) is flashed to the **boot** partition; the
  **Sailfish rootfs is placed in a subdirectory of `/data`** alongside the *existing,
  unmodified* Android system. [sailfishos.wiki HADK](https://sailfishos.wiki/books/hardware/page/hadk)
- The rootfs is used as a **switchroot target** with `/data` bind-mounted inside it.
  [HADK](https://sailfishos.wiki/books/hardware/page/hadk)
- Install: `mkdir -p /data/.stowaways/sailfishos` then untar the rootfs there. [HADK](https://sailfishos.wiki/books/hardware/page/hadk)
- **`hybris-boot` repo** provides the initrd: it boots by loading the Android `/data`
  partition, then bind-mounts a rootfs under a stowaways path, then `switch_root`. README
  notes the path is easily edited in `./initramfs/init`. [mer-hybris/hybris-boot](https://github.com/mer-hybris/hybris-boot)
- The actual init script `mount_stowaways()` does exactly: mount `$DATA_PARTITION /data`;
  `mount --bind /data/${data_subdir}/.stowaways/${DEFAULT_OS} /target`; `mkdir /target/data`;
  `mount --bind /data/${data_subdir} /target/data`; then `exec switch_root /target /init`. 
  [hybris-boot/init-script](https://github.com/mer-hybris/hybris-boot/blob/master/init-script)
- **This matches our authored `init.sfos`** which binds `/data/.stowaways/sailfishos` to
  `/newroot` and runs `busybox switch_root`. Our A-only, no-`data_subdir` variant is a
  simplification of this reference (wayne uses `.stowaways/sailfishos` directly on userdata).

> **Design note:** the official init uses `/data/media/0/.stowaways/...` or a `data_subdir`
> kernel param. Our `init.sfos` hardcodes `/data/.stowaways/sailfishos`. Both are valid;
> the reference supports the parameterized form. Flag for revisit if we adopt upstream
> hybris-boot's initrd wholesale.

## 2. dm-verity handling
- On wayne, Android's system is `android-verity /dev/mmcblk0p61` (verified live). The
  Sailfish switchroot **never mounts the Android system** — it only mounts `userdata`
  (mmcblk0p64) and switchroots into the stowaways rootfs. So Android's dm-verity table is
  simply never set up by our initramfs.
- Our approach (authored into `sfos-build.yml`): **disable dm-verity in the kernel config**
  (`# CONFIG_DM_VERITY is not set`, plus `DM_ANDROID_VERITY`, `DM_VERITY_AVB`, `DM_VERITY_FEC`)
  and ship `CONFIG_CMDLINE=""` so the Android verity cmdline isn't forced. This is the
  cleanest path — the kernel itself won't create verity mappings.
- BL is **unlocked** (`verifiedbootstate=orange`, verified live) → custom boot images are
  accepted; no need to defeat AVB signing for a test boot.
- ⚠️ **Uncertainty:** whether the bootloader enforces any vbmeta/AVB check on the boot
  partition despite `orange` state. The `verifiedbootstate=orange` strongly implies
  unlocked/custom-allowed, but this is inferred from the cmdline, not from a boot test.

## 3. hybris-boot.img layout + mkbootimg for arm64 sdm660
- `boot.img` = Linux kernel + initramfs as a **cpio archive** (gzipped). [HADK](https://sailfishos.wiki/books/hardware/page/hadk)
- The `hybris-boot` build target produces both `hybris-boot.img` (boot Sailfish) and
  `hybris-recovery.img` (debug via telnet). [HADK](https://sailfishos.wiki/books/hardware/page/hadk) · [mer-hybris/hybris-boot](https://github.com/mer-hybris/hybris-boot)
- Our `sfos-build.yml` uses AOSP `mkbootimg` with wayne values (from live cmdline/kernel):
  kernel `Image.gz-dtb`, base `0x00000000`, pagesize `4096`, kernel_offset `0x8000`,
  ramdisk_offset `0x1000000`, tags_offset `0x100`.
- ⚠️ **Uncertainty — VERIFY before flash:** these mkbootimg offsets are reasonable arm64
  defaults but were NOT read from wayne's *existing* boot.img header. **Action: dump the
  current boot (p58) and read its real header with `abootimg -i` / `unpack_bootimg` before
  flashing**, and match those values. (The `wayne-rom-build-flash` skill's push-boot.sh does
  a full backup first — this is mandatory.)

## 4. Mi A2 (jasmine_sprout) baseline — CONFIRMED NON-BOOTING at hybris-17.1
- The `SailfishOS-MI-A2/Releases` repo (archived Aug 2023) latest tagged build is
  **"Build 20210726 (non-booting)"** — switched to hybris-17.1 + official lineage-17.1
  device trees. [Releases](https://github.com/SailfishOS-MI-A2/releases/releases)
- The **older** `Build 20210323` (hybris pre-17.1) booted but with bugs: "phone boots
  screen is usually black/blank… screen stays awake". [Releases](https://github.com/SailfishOS-MI-A2/releases/releases)
- So: **hybris-17.1 MI-A2 never reached a booting release.** The pre-17.1 build booted but
  had display bugs. Confirms our caveat: MI-A2 is an *implementation reference*, not a
  proven baseline.
- IRC logs corroborate the 17.1 pain: "hybris-17.1 stuck at oem logo… telnet is not
  connecting" on sdm660 ports (sagit/X00TD). [IRC 2021-05-15](https://irclogs.sailfishos.org/logs/%23sailfishos-porters/2021/%23sailfishos-porters.2021-05-15.log.html)

## 5. CRITICAL hybris-17.1 build gotcha (from HADK FAQ)
- **You MUST `export TEMPORARY_DISABLE_PATH_RESTRICTIONS=true` before building the Android
  part, otherwise `hybris-boot.img` will NOT include the hybris initramfs.**
  [mer-hybris/hadk-faq §3.4](https://github.com/mer-hybris/hadk-faq)
- This is exactly the failure mode seen in the IRC log where someone's boot.img "does not
  contain valid initramfs". [IRC 2023-12-06](https://irclogs.sailfishos.org/logs/%23sailfishos-porters/2023/%23sailfishos-porters.2021-05-15.log.html)
- **Action for us:** our `sfos-build.yml` builds its OWN minimal initramfs (not the full
  hybris-boot Android target), so this specific flag may not apply — but if we ever build
  the real `hybris-boot` Android target for wayne, this env var is mandatory.

## 6. SELinux — a known hybris-17.1 boot blocker
- A sdm660 port hung at the OEM logo because `CONFIG_SECURITY_SELINUX_BOOTPARAM_VALUE=0`
  disabled SELinux; the fix was to **set it to 1** (enable SELinux), plus `audit=y`.
  [IRC 2021-05-15](https://irclogs.sailfishos.org/logs/%23sailfishos-porters/2021/%23sailfishos-porters.2021-05-15.log.html)
- ⚠️ **Action:** audit our kernel defconfig for `CONFIG_SECURITY_SELINUX_BOOTPARAM_VALUE`.
  If it's 0, hybris userspace may hang. Also ensure `CONFIG_AUDIT=y`. (This is a concrete
  kernel-config item to check before the flash phase.)

## 7. wayne-specific Sailfish/hybris port attempts
- No public SailfishOS port for Mi 6X (wayne) was found. The `SailfishOS-sdm660` GitHub org
  hosts ports for *other* sdm660 devices (X00TD/zenfone-max-pro, sagit) but **not wayne**.
- Conclusion: **wayne would be the first Mi 6X Sailfish port** — no existing baseline to
  copy; we build from the MI-A2 reference + our live device data.

## Bottom line — concrete pre-flash checklist
1. **Dump current boot (p58)** → read real mkbootimg header values → match them (don't trust defaults).
2. **Back up boot** to bridge PC (push-boot.sh does this) before any flash.
3. **Check kernel defconfig:** `CONFIG_SECURITY_SELINUX_BOOTPARAM_VALUE=1`, `CONFIG_AUDIT=y` (avoid logo-hang).
4. **dm-verity disabled in-kernel** (already done in sfos-build.yml) so Android verity never engages.
5. **Confirm SELinux/verity** won't block; `verifiedbootstate=orange` suggests custom boot OK (inferred).
6. **hybris-boot Android target** (if used): set `TEMPORARY_DISABLE_PATH_RESTRICTIONS=true`.
