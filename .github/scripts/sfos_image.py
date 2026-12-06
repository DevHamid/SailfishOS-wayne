#!/usr/bin/env python3
"""Build/verify wayne's minimal ramdisk and Android v0 boot container (stdlib only)."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
import zlib

CMDLINE = (
    "androidboot.hardware=qcom androidboot.bootdevice=c0c4000.sdhci "
    "androidboot.usbcontroller=a800000.dwc3 androidboot.selinux=enforcing "
    "androidboot.veritymode=disabled androidboot.verifiedbootstate=orange"
)
PAGE = 4096
PARTITION_SIZE = 67108864
ENABLED = (
    "BLK_DEV_INITRD", "RD_GZIP", "DEVTMPFS", "TMPFS", "PROC_FS", "SYSFS",
    "BINFMT_ELF", "BINFMT_SCRIPT", "EXT4_FS", "F2FS_FS", "MMC", "MMC_BLOCK",
    "MMC_SDHCI_MSM", "FHANDLE", "CGROUPS", "IKCONFIG", "IKCONFIG_PROC",
    "USB_GADGET", "CONFIGFS_FS", "USB_CONFIGFS", "USB_CONFIGFS_ACM", "TTY", "UNIX98_PTYS", "SYNC_FILE", "MEMFD_CREATE", "CGROUP_PIDS", "CGROUP_CPUACCT",
    "NF_TABLES_INET", "NFT_MASQ", "NFT_NAT", "ANDROID_BINDER_IPC", "ANDROID_BINDERFS",
    "ASHMEM", "NAMESPACES", "PID_NS", "NET_NS", "VETH", "BRIDGE", "QCOM_KGSL", "FB_MSM_MDSS",
)
DISABLED = ("DM_VERITY", "DM_ANDROID_VERITY", "DM_VERITY_AVB", "DM_VERITY_FEC", "CMDLINE_FORCE")
APPLETS = ("sh", "mount", "mdev", "blkid", "sleep", "readlink", "switch_root",
           "awk", "cat", "chmod", "chroot", "cmp", "cp", "getty", "grep", "ln",
           "login", "mkdir", "mkpasswd", "mountpoint", "sync", "umount", "zcat")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_config(text):
    lines = set(text.splitlines())
    for symbol in ENABLED:
        require(f"CONFIG_{symbol}=y" in lines, f"CONFIG_{symbol} must be built in")
    for symbol in DISABLED:
        require(not any(f"CONFIG_{symbol}={v}" in lines for v in ("y", "m")),
                f"CONFIG_{symbol} must be disabled")
    require('CONFIG_CMDLINE=""' in lines, "Built-in kernel cmdline must be empty")


def check_elf(data):
    require(len(data) >= 64 and data[:6] == b"\x7fELF\x02\x01", "BusyBox must be ELF64 little endian")
    require(struct.unpack_from("<H", data, 18)[0] == 183, "BusyBox must be AArch64, not runner x86_64")
    offset = struct.unpack_from("<Q", data, 32)[0]
    size, count = struct.unpack_from("<HH", data, 54)
    require(size >= 56 and count > 0 and offset + size * count <= len(data), "Invalid ELF program headers")
    require(all(struct.unpack_from("<I", data, offset + i * size)[0] != 3 for i in range(count)),
            "BusyBox has PT_INTERP: early init requires a STATIC binary")


def newc(entries):
    """Root-owned reproducible newc, including console nodes without sudo/mknod."""
    output = bytearray()
    for ino, (name, mode, data, major, minor) in enumerate(entries + [("TRAILER!!!", 0, b"", 0, 0)], 1):
        name_bytes = name.encode() + b"\0"
        fields = (ino, mode, 0, 0, 1, 0, len(data), 0, 0, major, minor, len(name_bytes), 0)
        output.extend(b"070701" + "".join(f"{value:08x}" for value in fields).encode())
        output.extend(name_bytes)
        output.extend(b"\0" * (-len(output) % 4))
        output.extend(data)
        output.extend(b"\0" * (-len(output) % 4))
    output.extend(b"\0" * (-len(output) % 512))
    return bytes(output)


def read_newc(data):
    result = {}
    pos = 0
    while pos + 110 <= len(data):
        require(data[pos:pos + 6] == b"070701", "Invalid ramdisk cpio magic")
        fields = [int(data[pos + 6 + 8 * i:pos + 14 + 8 * i], 16) for i in range(13)]
        mode, size, namesize = fields[1], fields[6], fields[11]
        require(namesize > 0 and pos + 110 + namesize <= len(data), "Truncated cpio name")
        rawname = data[pos + 110:pos + 110 + namesize]
        require(rawname.endswith(b"\0"), "Unterminated cpio name")
        name = rawname[:-1].decode()
        pos = (pos + 110 + namesize + 3) & ~3
        require(pos + size <= len(data), "Truncated cpio body")
        if name == "TRAILER!!!":
            require(not any(data[pos + size:]), "Unexpected data after cpio trailer")
            return result
        require(name not in result and not name.startswith("/") and ".." not in Path(name).parts,
                f"Unsafe or duplicate ramdisk path: {name}")
        result[name] = {"mode": mode, "data": data[pos:pos + size], "uid": fields[2],
                        "gid": fields[3], "rdev": fields[9:11]}
        pos = (pos + size + 3) & ~3
    raise ValueError("Missing cpio trailer")


def check_ramdisk(data):
    entries = read_newc(gzip.decompress(data))
    for path in ("init", "bin/busybox", "bin/wayne-early", "fstab.wayne",
                 "etc/wayne/userdata-policy.sh", "etc/wayne/usb-serial.sh", "etc/wayne/rescue.sh",
                 "etc/shadow", "etc/passwd", "etc/device/xiaomi/wayne/init.wayne.rc"):
        require(path in entries, f"Missing ramdisk entry: {path}")
    for path in ("init", "bin/busybox", "bin/wayne-early"):
        require(stat.S_ISREG(entries[path]["mode"]) and entries[path]["mode"] & 0o111,
                f"{path} must be executable")
    init = entries["init"]["data"]
    require(init.startswith(b"#!/bin/busybox sh\n") and b"/data/.stowaways/sailfishos" in init,
            "Wrong switchroot init")
    require(b"/dev/mmcblk0p64" in init and b"exec /bin/wayne-early switch-root" in init,
            "Missing raw-userdata/switchroot wiring")
    check_elf(entries["bin/busybox"]["data"])
    check_elf(entries["bin/wayne-early"]["data"])
    require(stat.S_IMODE(entries["etc/shadow"]["mode"]) == 0o600, "Rescue shadow must be private")
    require(entries["etc/shadow"]["data"].startswith((b"root:!:", b"root:$6$")), "Unsafe rescue account")
    fstab = entries["fstab.wayne"]["data"].decode()
    require(fstab == "/dev/mmcblk0p64 /data auto rw,noatime 0 0\n", "Unexpected initramfs mount policy")
    for applet in APPLETS:
        entry = entries.get(f"bin/{applet}", {})
        require(stat.S_ISLNK(entry.get("mode", 0)) and entry.get("data") == b"busybox",
                f"Missing BusyBox symlink: {applet}")
    require(stat.S_ISCHR(entries.get("dev/console", {}).get("mode", 0)) and
            entries["dev/console"]["rdev"] == [5, 1], "Missing /dev/console character node")
    require(all(e["uid"] == e["gid"] == 0 for e in entries.values()), "Ramdisk must be root-owned")
    return len(entries)


def make_ramdisk(args):
    busybox = args.busybox.read_bytes()
    check_elf(busybox)
    check_elf(args.early_helper.read_bytes())
    # Credentials and current-device evidence are supplied privately by the caller.
    # Missing credentials deliberately lock rescue; missing evidence stops handoff.
    root_hash = "!"
    if args.password_hash_file:
        from prepare_wayne_rootfs import password_hash
        root_hash = password_hash(args.password_hash_file)
    evidence = {}
    if args.userdata_evidence:
        directory = args.userdata_evidence
        manifest = json.loads((directory / "capture.json").read_text())
        require(manifest.get("device") == "wayne", "Evidence is not from wayne")
        for name in ("android.fstab", "android.properties", "userdata.blkid"):
            payload = (directory / name).read_bytes()
            require(manifest.get("sha256", {}).get(name) == sha(payload), f"Evidence hash mismatch: {name}")
            evidence[name] = payload
    device = args.device_init
    entries = [(d, stat.S_IFDIR | 0o755, b"", 0, 0) for d in (
        "bin", "sbin", "dev", "dev/pts", "proc", "sys", "data", "run", "root", "newroot", "etc", "etc/wayne", "etc/device",
        "etc/device/xiaomi", "etc/device/xiaomi/wayne")]
    entries.extend([
        ("dev/console", stat.S_IFCHR | 0o600, b"", 5, 1),
        ("dev/null", stat.S_IFCHR | 0o666, b"", 1, 3),
        ("bin/busybox", stat.S_IFREG | 0o755, busybox, 0, 0),
        ("bin/wayne-early", stat.S_IFREG | 0o755, args.early_helper.read_bytes(), 0, 0),
        ("etc/passwd", stat.S_IFREG | 0o644, b"root:x:0:0:Rescue root:/root:/bin/sh\n", 0, 0),
        ("etc/group", stat.S_IFREG | 0o644, b"root:x:0:\n", 0, 0),
        ("etc/shadow", stat.S_IFREG | 0o600, f"root:{root_hash}:1:0:99999:7:::\n".encode(), 0, 0),
        ("etc/securetty", stat.S_IFREG | 0o644, b"console\nttyGS0\n", 0, 0),
        ("etc/issue", stat.S_IFREG | 0o644, b"Wayne bring-up STOPPED. Root password required; no default password.\nLog: /run/wayne-initramfs.log or /data/.stowaways/bootlogs/last-initramfs.log\n", 0, 0),
        ("init", stat.S_IFREG | 0o755, (device / "init.sfos").read_bytes(), 0, 0),
        ("fstab.wayne", stat.S_IFREG | 0o644, b"/dev/mmcblk0p64 /data auto rw,noatime 0 0\n", 0, 0),
    ])
    for name in ("userdata-policy.sh", "usb-serial.sh", "rescue.sh"):
        entries.append((f"etc/wayne/{name}", stat.S_IFREG | 0o755, (device / name).read_bytes(), 0, 0))
    for name in ("android.fstab", "android.properties", "userdata.blkid"):
        entries.append((f"etc/wayne/{name}", stat.S_IFREG | 0o600,
                        evidence.get(name, b"# MISSING: encryption state unknown; handoff prohibited\n"), 0, 0))
    for applet in APPLETS:
        entries.append((f"bin/{applet}", stat.S_IFLNK | 0o777, b"busybox", 0, 0))
    for name in ("init.wayne.rc", "touch.idc"):
        entries.append((f"etc/device/xiaomi/wayne/{name}", stat.S_IFREG | 0o644,
                        (device / name).read_bytes(), 0, 0))
    data = gzip.compress(newc(sorted(entries)), mtime=0)
    count = check_ramdisk(data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
    print(f"Ramdisk verified: {count} entries; AArch64 static BusyBox + helper; encryption gate + authenticated USB rescue")


def check_kernel(kernel):
    decoder = zlib.decompressobj(31)
    image = decoder.decompress(kernel) + decoder.flush()
    require(decoder.eof and len(image) >= 64 and image[56:60] == b"ARM\x64",
            "Kernel is not a gzip-compressed arm64 Image (do not double-gzip Image.gz-dtb)")
    dtbs = decoder.unused_data
    count = 0
    while dtbs:
        dtbs = dtbs.lstrip(b"\0")
        if not dtbs:
            break
        require(len(dtbs) >= 40 and dtbs[:4] == b"\xd0\x0d\xfe\xed", "Missing/invalid appended DTB")
        size = struct.unpack_from(">I", dtbs, 4)[0]
        require(40 <= size <= len(dtbs), "Truncated appended DTB")
        dtbs = dtbs[size:]
        count += 1
    require(count > 0, "Image.gz alone is NOT a flashable wayne kernel payload; appended DTB required")
    return count


def inspect_boot(data):
    require(1632 <= len(data) <= PARTITION_SIZE and data[:8] == b"ANDROID!", "Invalid/oversized Android boot image")
    ks, ka, rs, ra, ss, sa, tags, page, version, osversion = struct.unpack_from("<10I", data, 8)
    require((ka, ra, tags, page, version, ss) == (0x8000, 0x1000000, 0x100, PAGE, 0, 0),
            "Incorrect boot v0 addresses, page size, or header version")
    require(ks > 0 and rs > 0, "Empty kernel/ramdisk")
    cmdline = data[64:576].split(b"\0", 1)[0] + data[608:1632].split(b"\0", 1)[0]
    require(cmdline.decode() == CMDLINE, "Boot cmdline does not match the verified wayne policy")
    ramdisk_start = PAGE + ((ks + PAGE - 1) // PAGE) * PAGE
    expected_size = ramdisk_start + ((rs + PAGE - 1) // PAGE) * PAGE
    require(len(data) == expected_size, "Truncated image or unexpected appended payload")
    kernel = data[PAGE:PAGE + ks]
    ramdisk = data[ramdisk_start:ramdisk_start + rs]
    dtbs = check_kernel(kernel)
    entries = check_ramdisk(ramdisk)
    return {"header_version": 0, "page_size": PAGE, "kernel_size": ks, "ramdisk_size": rs,
            "kernel_sha256": sha(kernel), "ramdisk_sha256": sha(ramdisk),
            "boot_sha256": sha(data), "dtb_count": dtbs, "ramdisk_entries": entries,
            "cmdline": CMDLINE}


def pack(args):
    check_config(args.config.read_text())
    kernel, ramdisk = args.kernel.read_bytes(), args.ramdisk.read_bytes()
    check_kernel(kernel)
    check_ramdisk(ramdisk)
    args.dist.mkdir(parents=True, exist_ok=True)
    output = args.dist / "boot.img"
    subprocess.run([sys.executable, str(args.mkbootimg), "--header_version", "0", "--kernel", str(args.kernel),
                    "--ramdisk", str(args.ramdisk), "--base", "0x00000000", "--pagesize", str(PAGE),
                    "--kernel_offset", "0x8000", "--ramdisk_offset", "0x1000000", "--tags_offset", "0x100",
                    "--cmdline", CMDLINE, "--board", "wayne", "--output", str(output)], check=True)
    info = inspect_boot(output.read_bytes())
    require(info["kernel_sha256"] == sha(kernel) and info["ramdisk_sha256"] == sha(ramdisk),
            "Pack/unpack round-trip changed a payload")
    (args.dist / "hybris-boot.img").write_bytes(output.read_bytes())
    (args.dist / "kernel.config").write_bytes(args.config.read_bytes())
    info.update({"source_sha": os.environ.get("GITHUB_SHA", "local-test"),
                 "kernel_sha": os.environ.get("KERNEL_SHA", "local-test"),
                 "kernelsu_sha": os.environ.get("KERNELSU_SHA", "local-test"),
                 "rootfs_included": False, "rootfs_path": "/data/.stowaways/sailfishos",
                 "status": "experimental boot-only; not device-boot-tested"})
    (args.dist / "build-info.json").write_text(json.dumps(info, indent=2) + "\n")
    files = sorted(p for p in args.dist.iterdir() if p.is_file() and p.name != "SHA256SUMS")
    require(all(not p.is_symlink() for p in files), "No symlink assets")
    (args.dist / "SHA256SUMS").write_text("".join(f"{sha(p.read_bytes())}  {p.name}\n" for p in files))
    verify(args)


def verify(args):
    dist = args.dist
    checksums = {}
    for line in (dist / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        require(name == Path(name).name and name not in checksums and len(digest) == 64,
                "Invalid/duplicate asset name or checksum")
        require(not (dist / name).is_symlink() and sha((dist / name).read_bytes()) == digest,
                f"Asset hash mismatch: {name}")
        checksums[name] = digest
    required = {"boot.img", "hybris-boot.img", "kernel.config", "build-info.json"}
    require(required <= checksums.keys(), "Missing required release files")
    actual = {p.name for p in dist.iterdir()}
    require(actual == checksums.keys() | {"SHA256SUMS"}, "Unchecksummed asset or directory")
    data = (dist / "boot.img").read_bytes()
    require(data == (dist / "hybris-boot.img").read_bytes(), "boot.img/hybris-boot.img differ")
    check_config((dist / "kernel.config").read_text())
    info = json.loads((dist / "build-info.json").read_text())
    for key, value in inspect_boot(data).items():
        require(info.get(key) == value, f"Build manifest mismatch: {key}")
    if os.environ.get("GITHUB_SHA"):
        require(info["source_sha"] == os.environ["GITHUB_SHA"], "Artifact belongs to a different source commit")
    print(json.dumps({"verified": True, "assets": sorted(checksums), "boot_sha256": sha(data)}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    rd = commands.add_parser("ramdisk")
    rd.add_argument("--busybox", type=Path, required=True)
    rd.add_argument("--early-helper", type=Path, required=True)
    rd.add_argument("--userdata-evidence", type=Path)
    rd.add_argument("--password-hash-file", type=Path)
    rd.add_argument("--device-init", type=Path, default=Path("device/xiaomi/wayne/init"))
    rd.add_argument("--output", type=Path, required=True)
    rd.set_defaults(func=make_ramdisk)
    pk = commands.add_parser("pack")
    for name in ("kernel", "ramdisk", "config", "mkbootimg"):
        pk.add_argument(f"--{name}", type=Path, required=True)
    pk.add_argument("--dist", type=Path, default=Path("dist"))
    pk.set_defaults(func=pack)
    vf = commands.add_parser("verify")
    vf.add_argument("--dist", type=Path, default=Path("dist"))
    vf.set_defaults(func=verify)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
