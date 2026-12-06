#!/usr/bin/env python3
"""Offline provisioning of a real MIC root tree; never touches host accounts."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
from sfos_image import check_elf

REPO=Path(__file__).resolve().parents[2]


def password_hash(path):
    value=Path(path).read_text().strip()
    if not re.fullmatch(r"\$6\$(?:rounds=[0-9]+\$)?[./A-Za-z0-9]{1,16}\$[./A-Za-z0-9]{86}",value):
        raise ValueError("require one nonempty SHA512-crypt hash ($6$), not a password/default/locked account")
    return value


def safe(root,relative):
    p=root/relative
    if not p.parent.resolve().is_relative_to(root) or p.is_symlink():
        raise ValueError(f"refusing redirected provisioning path: {relative}")
    return p


def write(root,relative,text,mode=0o644):
    p=safe(root,relative);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(text);p.chmod(mode)


def link(root,relative,target):
    # Replace ONLY the named symlink/file; never follow /dev/null into the host.
    p=root/relative
    if not p.parent.resolve().is_relative_to(root): raise ValueError("redirected systemd directory")
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.is_symlink() or p.exists(): p.unlink()
    p.symlink_to(target)


def validate_systemd(root):
    # Resolve absolute rootfs symlinks WITHOUT following them into host /usr.
    pending=list(PurePosixPath("sbin/init").parts);parts=[];links=0
    while pending:
        part=pending.pop(0)
        if part in ("", ".", "/"): continue
        if part=="..":
            if not parts: raise ValueError("init symlink escapes rootfs")
            parts.pop();continue
        candidate=root.joinpath(*parts,part)
        if candidate.is_symlink():
            links+=1
            if links>32: raise ValueError("init symlink loop")
            target=PurePosixPath(os.readlink(candidate))
            if target.is_absolute(): parts=[]
            pending=list(target.parts)+pending
        else: parts.append(part)
    relative="/"+"/".join(parts)
    if relative not in ("/lib/systemd/systemd","/usr/lib/systemd/systemd"):
        raise ValueError("rootfs /sbin/init must resolve to real systemd")
    target=root.joinpath(*parts)
    with target.open("rb") as f: header=f.read(20)
    if len(header)!=20 or header[:6]!=b"\x7fELF\x02\x01" or header[18:20]!=b"\xb7\x00" or not target.stat().st_mode & 0o111:
        raise ValueError("systemd must be executable AArch64 ELF64 LE, not a placeholder")


def prepare(root,busybox,early_helper,hash_file):
    root=Path(root).resolve()
    if root==Path("/") or not (root/"etc/os-release").is_file(): raise ValueError("need a staged real rootfs, not host /")
    if not re.search(r'^ID=[\"\']?sailfishos[\"\']?$',(root/"etc/os-release").read_text(),re.M): raise ValueError("not an identified Sailfish OS root")
    validate_systemd(root)
    value=password_hash(hash_file)
    for source in (busybox,early_helper): check_elf(Path(source).read_bytes())
    passwd=safe(root,"etc/passwd").read_text().splitlines()
    shadow=safe(root,"etc/shadow").read_text().splitlines()
    if sum(x.startswith("root:") for x in passwd)!=1 or sum(x.startswith("root:") for x in shadow)!=1: raise ValueError("need exactly one existing root account")
    for name,rows in (("passwd",passwd),("shadow",shadow)):
        for i,row in enumerate(rows):
            if row.startswith("root:"):
                fields=row.split(":")
                if name=="passwd":
                    if len(fields)!=7 or fields[2]!="0": raise ValueError("invalid root passwd record")
                    fields[1]="x";fields[6]="/usr/libexec/wayne-shell"
                else:
                    if len(fields)!=9: raise ValueError("invalid root shadow record")
                    fields[1]=value;fields[2]="1";fields[3]="0";fields[4]="99999";fields[5]="7";fields[6]="";fields[7]=""
                rows[i]=":".join(fields)
    # Native systemd getty must actually be supplied by the chosen base RPM set.
    if not any((root/d/"serial-getty@.service").is_file() for d in ("usr/lib/systemd/system","lib/systemd/system")): raise ValueError("native serial-getty template missing")
    for directory in ("dev","proc","sys","data","run"):
        d=safe(root,directory)
        if d.exists() and not d.is_dir(): raise ValueError(f"/{directory} must be directory")
        d.mkdir(exist_ok=True)
    write(root,"etc/passwd","\n".join(passwd)+"\n")
    write(root,"etc/shadow","\n".join(shadow)+"\n",0o600)
    for source,name in ((busybox,"wayne/busybox"),(early_helper,"wayne-early")):
        dest=safe(root,"usr/libexec/"+name);dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,dest);dest.chmod(0o755)
    for source,name in (("usb-serial.sh","wayne-usb-serial.sh"),("rescue.sh","wayne-rescue.sh")):
        write(root,"usr/libexec/"+name,(REPO/"device/xiaomi/wayne/init"/source).read_text(),0o755)
    write(root,"usr/libexec/wayne-login",'#!/usr/libexec/wayne/busybox sh\nexec /usr/libexec/wayne/busybox login "$@"\n',0o755)
    write(root,"usr/libexec/wayne-shell",'#!/usr/libexec/wayne/busybox sh\nexport PATH=/usr/sbin:/usr/bin:/sbin:/bin\nexec /usr/libexec/wayne/busybox sh "$@"\n',0o755)
    for relative,entry in (("etc/securetty","ttyGS0"),("etc/shells","/usr/libexec/wayne-shell")):
        file=safe(root,relative);text=file.read_text() if file.exists() else ""
        if entry not in text.splitlines(): write(root,relative,text.rstrip()+"\n"+entry+"\n")
    # MIC block-image fstab entries are wrong for a directory on userdata.
    fstab=safe(root,"etc/fstab")
    if fstab.exists():
        lines=[]
        for line in fstab.read_text().splitlines():
            fields=line.split()
            if fields and not fields[0].startswith("#") and len(fields)>1 and fields[1] in ("/","/data"):
                line="# wayne switch_root owns mount: "+line
            lines.append(line)
        write(root,"etc/fstab","\n".join(lines)+"\n")
    write(root,"etc/systemd/system/wayne-usb-serial.service","[Unit]\nDescription=Wayne private-lab authenticated USB serial transport\nBefore=serial-getty@ttyGS0.service\nAfter=local-fs.target\n[Service]\nType=oneshot\nRemainAfterExit=yes\nExecStart=/usr/libexec/wayne/busybox sh /usr/libexec/wayne-usb-serial.sh\n")
    write(root,"etc/systemd/system/serial-getty@ttyGS0.service.d/wayne.conf","[Unit]\nRequires=wayne-usb-serial.service\nAfter=wayne-usb-serial.service\n[Service]\nExecStart=\nExecStart=-/usr/libexec/wayne/busybox getty -L -l /usr/libexec/wayne-login ttyGS0 115200 vt100\n")
    write(root,"etc/systemd/system/wayne-bringup.target","[Unit]\nDescription=Headless wayne bring-up; no graphical/radio dependency\nRequires=basic.target\nAfter=basic.target\nWants=wayne-usb-serial.service serial-getty@ttyGS0.service\nAllowIsolate=yes\n")
    link(root,"etc/systemd/system/default.target","wayne-bringup.target")
    for unit in ("usb-moded.service","droid-hal-init.service","ofono.service"):
        link(root,"etc/systemd/system/"+unit,"/dev/null")
    write(root,"etc/machine-id","")
    write(root,"etc/wayne-bringup.json",json.dumps({"schema":1,"transport":"USB ACM ttyGS0; password-authenticated BusyBox login", "radio":"droid-hal-init and ofono masked until donor/startup-chain review", "device_boot_tested":False},indent=2)+"\n")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("rootfs","busybox","early-helper","password-hash-file"): p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args();prepare(a.rootfs,a.busybox,a.early_helper,a.password_hash_file)
    print("Provisioned staged Sailfish rootfs with authenticated USB serial; device boot NOT tested")

if __name__=="__main__":
    try: main()
    except (ValueError,OSError) as e: print(f"prepare_wayne_rootfs: {e}",file=sys.stderr);sys.exit(1)
