import argparse
import gzip
import importlib.util
import pathlib
import stat
import struct
import sys
import tempfile
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/".github/scripts"))
import sfos_image


def synthetic_elf():
    # Deliberately synthetic parser fixture: NOT a runnable AArch64 executable.
    b=bytearray(120);b[:6]=b"\x7fELF\x02\x01";struct.pack_into("<H",b,18,183)
    struct.pack_into("<Q",b,32,64);struct.pack_into("<HH",b,54,56,1)
    struct.pack_into("<I",b,64,1)
    return bytes(b)

class RamdiskBringup(unittest.TestCase):
    def test_rescue_helper_policy_and_locked_default_account_are_packaged(self):
        with tempfile.TemporaryDirectory() as d:
            d=pathlib.Path(d);binary=d/"fake-elf";binary.write_bytes(synthetic_elf())
            args=argparse.Namespace(busybox=binary,early_helper=binary,device_init=ROOT/"device/xiaomi/wayne/init",output=d/"ramdisk.gz",userdata_evidence=None,password_hash_file=None)
            sfos_image.make_ramdisk(args)
            entries=sfos_image.read_newc(gzip.decompress(args.output.read_bytes()))
            for path in ("bin/wayne-early","etc/wayne/userdata-policy.sh","etc/wayne/usb-serial.sh","etc/wayne/rescue.sh","etc/shadow","run"):
                self.assertIn(path,entries)
            self.assertTrue(entries["etc/shadow"]["data"].startswith(b"root:!:"))
            self.assertEqual(stat.S_IMODE(entries["etc/shadow"]["mode"]),0o600)
            self.assertIn(b"switch-root \"$@\"",entries["init"]["data"])

if __name__=="__main__":unittest.main()
