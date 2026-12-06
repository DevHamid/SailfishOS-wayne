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

    def test_kickstart_uses_metadata_confirmed_release_package(self):
        packages=(ROOT/"rootfs/wayne-headless.ks.in").read_text().splitlines()
        lock=json.loads((ROOT/"rootfs/rootfs.lock.json").read_text())
        self.assertIn("sailfish-version",packages)
        self.assertNotIn("sailfish-release",packages)
        self.assertIn("sailfish-version",lock["required_packages"])
        self.assertIn("gnu-bash",packages)

    def test_dry_run_reports_citable_candidates_without_unlocking(self):
        r=subprocess.run(["python3",str(ROOT/"scripts/build_sailfish_rootfs"),"--dry-run"],
                         capture_output=True,text=True,cwd=ROOT)
        self.assertEqual(r.returncode,0,r.stderr)
        plan=json.loads(r.stdout)
        findings=plan.get("upstream_findings",{})
        self.assertEqual(findings.get("report"),"rootfs/upstream-sources.json")
        self.assertIsNone(findings["device_hal_rpm_repository"])
        self.assertEqual(findings["donor_prerelease"]["status"],"non-booting")
        self.assertIn("5.1.0.11",[s["platform_version"] for s in findings["sdk_candidates"]])
        self.assertTrue(plan["unblock_requirements"])
        lock=json.loads((ROOT/"rootfs/rootfs.lock.json").read_text())
        self.assertIsNone(plan["release"])
        self.assertIsNone(lock["sdk"]["sha256"])
        self.assertFalse(plan["ready"])

    def test_unlocked_build_fails_before_invoking_mic(self):
        r=subprocess.run(["python3",str(ROOT/"scripts/build_sailfish_rootfs")],capture_output=True,text=True,cwd=ROOT)
        self.assertNotEqual(r.returncode,0)
        self.assertIn("provenance",r.stderr.lower())

class CoordinateGateTests(unittest.TestCase):
    def setUp(self):
        self.recipe=runpy.run_path(str(ROOT/"scripts/build_sailfish_rootfs"))
        self.ks=ROOT/"rootfs/wayne-headless.ks.in"
        # Synthetic metadata exercises only validation; never a build input.
        self.lock=json.loads((ROOT/"rootfs/rootfs.lock.json").read_text())
        self.lock.update(status="locked",release="5.1.0.11")
        self.lock["sdk"]={"url":"https://example.invalid/sdk","sha256":"a"*64}
        self.lock["files"]={p:"a"*64 for p in (
            "repo/repodata/repomd.xml","RPM-GPG-KEY-wayne","provenance.json")}
        self.lock["tuple"].update(
            android_manifest_sha256="a"*64,kernel_commit="b"*40,
            vendor_snapshot_sha256="c"*64,firmware_snapshot_sha256="d"*64,
            droid_hal_nevra="droid-hal-wayne-0:1-1.aarch64")

    def test_generic_hashes_do_not_qualify_an_unknown_bsp_or_rpm_source(self):
        errors=self.recipe["blockers"](self.lock,self.ks)
        for field in ("sdk.version","repositories.base","repositories.adaptation",
                      "tuple.android_version","tuple.hybris_branch",
                      "tuple.android_manifest_url","tuple.kernel_repo",
                      "tuple.kernel_version","tuple.kernel_config_sha256",
                      "tuple.vendor_source","tuple.firmware_source",
                      "tuple.droid_config_nevra","tuple.droid_hal_version_nevra"):
            with self.subTest(field=field):
                self.assertTrue(any(field in e for e in errors),errors)
        self.lock["sdk"]["version"]="5.1.0.11"
        self.lock["repositories"]=[
            {"role":role,"url":"https://example.invalid/"+role+"/",
             "repomd_sha256":"e"*64} for role in ("base","adaptation")]
        self.lock["tuple"].update(
            android_version="10",hybris_branch="hybris-17.1",
            android_manifest_url="https://example.invalid/resolved.xml",
            kernel_repo="https://example.invalid/kernel",kernel_version="4.19.325",
            kernel_config_sha256="f"*64,vendor_source="synthetic-vendor-capture",
            firmware_source="synthetic-firmware-capture",
            droid_config_nevra="droid-config-wayne-0:1-1.aarch64",
            droid_hal_version_nevra="droid-hal-version-wayne-0:1-1.noarch")
        self.assertEqual(self.recipe["blockers"](self.lock,self.ks),[])
        for bad in ("droid-config-jasmine_sprout-0:1-1.aarch64",
                    "droid-config-wayne-guessed", "droid-config-wayne-0:1-1.armv7hl"):
            self.lock["tuple"]["droid_config_nevra"]=bad
            self.assertTrue(any("tuple.droid_config_nevra" in e for e in
                                self.recipe["blockers"](self.lock,self.ks)))
        self.lock["repositories"][1]["repomd_sha256"]=None
        self.assertTrue(any("repositories.adaptation" in e for e in
                            self.recipe["blockers"](self.lock,self.ks)))

    def test_installed_config_and_version_must_match_reviewed_nevras(self):
        verify=self.recipe.get("verify_adaptation_tuple")
        self.assertIsNotNone(verify,"installed config/version identities are not verified")
        self.lock["tuple"].update(
            droid_config_nevra="droid-config-wayne-0:1-1.aarch64",
            droid_hal_version_nevra="droid-hal-version-wayne-0:1-1.noarch")
        exact={self.lock["tuple"][key] for key in
               ("droid_hal_nevra","droid_config_nevra","droid_hal_version_nevra")}
        verify(self.lock,exact)
        for key in ("droid_hal_nevra","droid_config_nevra","droid_hal_version_nevra"):
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError,key):
                    verify(self.lock,exact-{self.lock["tuple"][key]})

    def test_snapshot_binds_original_repository_metadata_to_lock(self):
        with tempfile.TemporaryDirectory() as d:
            d=pathlib.Path(d);(d/"repo").mkdir()
            package=d/"repo/synthetic-not-an-rpm.rpm";package.write_bytes(b"parser fixture")
            sha=hashlib.sha256(package.read_bytes()).hexdigest()
            self.lock["repositories"]=[{"role":"adaptation","url":"https://example.invalid/repo/",
                                        "repomd_sha256":"e"*64}]
            origin={"release":self.lock["release"],"tuple":self.lock["tuple"],
                    "repositories":[],"rpm_origins":{"repo/synthetic-not-an-rpm.rpm":{
                        "url":"https://example.invalid/synthetic.rpm","sha256":sha}}}
            (d/"provenance.json").write_text(json.dumps(origin))
            self.lock["files"]={p.relative_to(d).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in d.rglob("*") if p.is_file()}
            with self.assertRaisesRegex(ValueError,"repositories"):
                self.recipe["verify_inputs"](self.lock,d)
            origin["repositories"]=self.lock["repositories"]
            (d/"provenance.json").write_text(json.dumps(origin))
            self.lock["files"]["provenance.json"]=hashlib.sha256((d/"provenance.json").read_bytes()).hexdigest()
            self.recipe["verify_inputs"](self.lock,d)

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

