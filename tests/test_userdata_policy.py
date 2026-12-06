import pathlib
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
LIB = ROOT / "device/xiaomi/wayne/init/userdata-policy.sh"

class UserdataPolicy(unittest.TestCase):
    def policy(self, fstab, props="[ro.crypto.state]: [unencrypted]\n[ro.crypto.type]: []\n", live='UUID="abc" TYPE="ext4"', expected='UUID="abc" TYPE="ext4"'):
        with tempfile.TemporaryDirectory() as d:
            paths=[]
            for name, text in zip(("fstab", "props", "expected", "live"), (fstab,props,expected,live)):
                p=pathlib.Path(d)/name;p.write_text(text+"\n");paths.append(str(p))
            return subprocess.run(["sh", "-c", '. "$1"; shift; sfos_data_policy "$@"', "test", str(LIB), *paths], text=True, capture_output=True)

    def test_android_userdata_is_selected_not_verity_system(self):
        r=self.policy("/dev/block/mmcblk0p61 /system ext4 ro wait,verify\n/dev/block/bootdevice/by-name/userdata /data ext4 noatime wait,check")
        self.assertEqual((r.returncode,r.stdout.strip()),(0,"unencrypted"),r.stderr)

    def test_fail_closed_matrix(self):
        good="/dev/block/bootdevice/by-name/userdata /data ext4 noatime wait,check"
        cases={
            "fbe": (good+",fileencryption=aes-256-xts", None),
            "metadata": (good+",metadata_encryption=aes-256-xts", None),
            "fde": (good+",forceencrypt=footer", None),
            "mixed_fde_fbe": (good+",forcefdeorfbe=footer", None),
            "wrong_partition": (good.replace("userdata", "system"), None),
            "dm_userdata": (good.replace("/dev/block/bootdevice/by-name/userdata", "/dev/block/dm-0"), None),
            "wrong_number": (good.replace("/dev/block/bootdevice/by-name/userdata", "/dev/mmcblk0p61"), None),
            "recovery_format": ("/data ext4 /dev/block/mmcblk0p64", None),
            "linux_format": ("/dev/mmcblk0p64 /data auto rw,noatime 0 0", None),
            "missing_data": ("# userdata /data ext4 rw fileencryption=aes", None),
            "duplicate_ambiguous": (good+"\n/dev/block/system /data ext4 rw wait", None),
            "encrypted_state": (good, "[ro.crypto.state]: [encrypted]\n[ro.crypto.type]: [file]"),
            "missing_state": (good, "[ro.crypto.type]: []"),
            "missing_type_record": (good, "[ro.crypto.state]: [unencrypted]"),
            "duplicate_type_record": (good, "[ro.crypto.state]: [unencrypted]\n[ro.crypto.type]: []\n[ro.crypto.type]: []"),
            "inconsistent_type": (good, "[ro.crypto.state]: [unencrypted]\n[ro.crypto.type]: [file]"),
            "duplicate_state": (good, "[ro.crypto.state]: [unencrypted]\n[ro.crypto.state]: [encrypted]"),
        }
        for name,(fstab,props) in cases.items():
            with self.subTest(name=name):
                r=self.policy(fstab,**({"props":props} if props is not None else {}))
                self.assertNotEqual(r.returncode,0,r.stdout)
                self.assertTrue(r.stderr)

    def test_optional_encryption_requires_current_unencrypted_evidence(self):
        r=self.policy("/dev/block/mmcblk0p64 /data f2fs noatime wait,encryptable=footer")
        self.assertEqual(r.returncode,0,r.stderr)

    def test_uuid_change_is_not_an_encryption_bypass(self):
        r=self.policy("/dev/mmcblk0p64 /data ext4 rw wait",live='UUID="changed" TYPE="ext4"')
        self.assertNotEqual(r.returncode,0)

    def test_alternate_fs_rows_are_allowed_for_same_raw_userdata(self):
        r=self.policy("/dev/block/platform/soc/c0c4000.sdhci/by-name/userdata /data ext4 rw wait\n/dev/block/platform/soc/c0c4000.sdhci/by-name/userdata /data f2fs rw wait")
        self.assertEqual(r.returncode,0,r.stderr)

    def test_configfs_zero_size_attribute_is_read_not_treated_as_empty(self):
        # proc/sysfs attributes can report st_size=0 despite readable content.
        with tempfile.TemporaryDirectory() as d:
            d=pathlib.Path(d);sysroot=d/"sys";sysroot.mkdir()
            gadget=sysroot/"kernel/config/usb_gadget/wayne-bringup";gadget.mkdir(parents=True)
            (gadget/"UDC").symlink_to("/proc/version")
            udc=sysroot/"class/udc/a800000.dwc3";udc.mkdir(parents=True)
            script=(ROOT/"device/xiaomi/wayne/init/usb-serial.sh").read_text().replace("/sys",str(sysroot))
            file=d/"usb.sh";file.write_text(script)
            r=subprocess.run(["sh","-c",'mountpoint() { return 0; }; . "$1"',"test",str(file)],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertIn("retained",r.stdout)

    def test_native_switchroot_and_fscrypt_branches_with_synthetic_syscalls(self):
        with tempfile.TemporaryDirectory() as d:
            binary=pathlib.Path(d)/"switchroot-harness"
            subprocess.run(["cc","-D_GNU_SOURCE","-std=c11","-Wall","-Wextra","-Werror",str(ROOT/"tests/native_switchroot_harness.c"),"-o",str(binary)],check=True)
            r=subprocess.run([str(binary),d],capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertIn("PASS:",r.stdout)

    def test_native_helper_fails_closed_outside_pid1(self):
        # Compile host architecture ONLY to exercise guards, not a device build.
        with tempfile.TemporaryDirectory() as d:
            binary=pathlib.Path(d)/"wayne-early-host-test"
            subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror",str(ROOT/"device/xiaomi/wayne/init/wayne-early.c"),"-o",str(binary)],check=True)
            for command in (["handoff"],["switch-root"],["probe","/definitely-missing"]):
                r=subprocess.run([str(binary),*command],capture_output=True,text=True)
                self.assertNotEqual(r.returncode,0)
                self.assertTrue(r.stderr)
                if command[0] != "probe": self.assertIn("requires PID 1",r.stderr)

if __name__ == "__main__": unittest.main()

