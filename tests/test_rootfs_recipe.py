import importlib.util
import json
import hashlib
import runpy
import tempfile
import sys
import pathlib
import subprocess
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]

class RecipeTests(unittest.TestCase):
    def test_dry_run_is_offline_and_reports_unresolved_provenance(self):
        r=subprocess.run(["python3",str(ROOT/"scripts/build_sailfish_rootfs"),"--dry-run"],capture_output=True,text=True,cwd=ROOT)
        self.assertEqual(r.returncode,0,r.stderr)
        p=json.loads(r.stdout)
        self.assertFalse(p["ready"])
        self.assertTrue(p["blockers"])
        self.assertIn("mic create fs",p["recipe"])
        self.assertEqual(p["network"],"none; pre-staged PC downloads only")

    def test_unlocked_build_fails_before_invoking_mic(self):
        r=subprocess.run(["python3",str(ROOT/"scripts/build_sailfish_rootfs")],capture_output=True,text=True,cwd=ROOT)
        self.assertNotEqual(r.returncode,0)
        self.assertIn("provenance",r.stderr.lower())

class ProvisioningTests(unittest.TestCase):
    def test_real_staging_provisioning_and_no_autologin(self):
        sys.path.insert(0,str(ROOT/".github/scripts"))
        from prepare_wayne_rootfs import prepare
        from test_ramdisk_bringup import synthetic_elf
        with tempfile.TemporaryDirectory() as d:
            d=pathlib.Path(d);root=d/"root";root.mkdir()
            for relative,text in {
                "etc/os-release":"ID=sailfishos\n",
                "etc/passwd":"root:x:0:0:root:/root:/bin/bash\n",
                "etc/shadow":"root:!:0:0:99999:7:::\n",
                "etc/fstab":"UUID=fake / ext4 defaults 0 0\n/dev/fake /data ext4 defaults 0 0\n",
                "usr/lib/systemd/system/serial-getty@.service":"[Service]\n",
            }.items():
                p=root/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
            # Header-only fixtures exercise parsers, never booted/executed.
            systemd=root/"usr/lib/systemd/systemd";systemd.write_bytes(synthetic_elf());systemd.chmod(0o755)
            (root/"sbin").mkdir();(root/"sbin/init").symlink_to("/usr/lib/systemd/systemd")
            binary=d/"synthetic-not-runnable-elf";binary.write_bytes(synthetic_elf())
            secret=d/"hash";secret.write_text("$6$synthetic$"+"A"*86)
            prepare(root,binary,binary,secret)
            self.assertIn("root:$6$synthetic$",(root/"etc/shadow").read_text())
            self.assertIn("/usr/libexec/wayne-shell",(root/"etc/passwd").read_text())
            self.assertEqual((root/"etc/systemd/system/default.target").readlink().as_posix(),"wayne-bringup.target")
            self.assertEqual((root/"etc/systemd/system/usb-moded.service").readlink().as_posix(),"/dev/null")
            unit=(root/"etc/systemd/system/serial-getty@ttyGS0.service.d/wayne.conf").read_text()
            self.assertIn("wayne-login ttyGS0",unit)
            self.assertNotIn("--autologin",unit)
            self.assertTrue(all(line.startswith("#") for line in (root/"etc/fstab").read_text().splitlines()))
            self.assertEqual((root/"etc/shadow").stat().st_mode & 0o777,0o600)
            self.assertTrue((root/"etc/wayne-bringup.json").is_file())
            # BusyBox multicall dispatch must see basename busybox, including shebangs.
            self.assertTrue((root/"usr/libexec/wayne/busybox").is_file())
            self.assertTrue((root/"usr/libexec/wayne-shell").read_text().startswith("#!/usr/libexec/wayne/busybox sh\n"))

    def test_placeholder_root_is_not_a_systemd_source(self):
        sys.path.insert(0,str(ROOT/".github/scripts"))
        import prepare_wayne_rootfs as module
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);(root/"sbin").mkdir();(root/"sbin/init").write_text("#!/bin/sh\n")
            self.assertTrue(hasattr(module,"validate_systemd"),"real systemd validation is missing")
            with self.assertRaises(ValueError): module.validate_systemd(root)

    def test_provisioning_path_cannot_redirect_to_host(self):
        sys.path.insert(0,str(ROOT/".github/scripts"))
        from prepare_wayne_rootfs import safe,password_hash
        with tempfile.TemporaryDirectory() as d:
            d=pathlib.Path(d);root=d/"root";root.mkdir();(root/"etc").symlink_to("/etc")
            with self.assertRaises(ValueError): safe(root,"etc/passwd")
            bad=d/"bad";bad.write_text("plain-text-is-not-a-hash")
            with self.assertRaises(ValueError): password_hash(bad)

    def test_snapshot_manifest_detects_extra_or_changed_bytes(self):
        mod=runpy.run_path(str(ROOT/"scripts/build_sailfish_rootfs"))
        with tempfile.TemporaryDirectory() as d:
            d=pathlib.Path(d);file=d/"one";file.write_text("original")
            lock={"files":{"one":hashlib.sha256(file.read_bytes()).hexdigest()}}
            file.write_text("tampered")
            with self.assertRaisesRegex(ValueError,"SHA256 mismatch"): mod["verify_inputs"](lock,d)

if __name__ == "__main__": unittest.main()

