"""Offline source-preflight tests; fixtures never qualify Android or a handset."""
import json
import pathlib
import copy
import runpy

import pytest
import subprocess
import sys

from android_base_fixtures import retired_android10_lock, stage_retired_lock

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/audit_hal_sources"
LOCK = ROOT / "bsp/source-inputs.lock.json"


def api(name):
    function = runpy.run_path(str(SCRIPT)).get(name)
    assert callable(function), f"Missing source-preflight behavior: {name}"
    return function


def test_retired_reference_lock_has_immutable_consistent_sources():
    lock = retired_android10_lock()
    assert api("validate_lock")(lock) == []


@pytest.mark.parametrize("mutation", [
    lambda lock: lock.update(schema=2),
    lambda lock: lock["sources"][0].update(commit="hybris-17.1"),
    lambda lock: lock["sources"][0].update(commit=" " + "a" * 40),
    lambda lock: lock["sources"][0].update(repository="file:///unsafe"),
    lambda lock: lock["sources"].append(copy.deepcopy(lock["sources"][0])),
    lambda lock: lock["sources"].pop(),
    lambda lock: lock["probes"][0].update(cache_path="../escape"),
    lambda lock: lock["probes"][0].update(file="/absolute"),
    lambda lock: lock["probes"][0].update(sha256="not-a-digest"),
    lambda lock: lock["probes"][0].update(url="https://example.invalid/mismatched"),
    lambda lock: lock.update(qualified_for_wayne=True),
    lambda lock: lock["lane"].update(android_version="15"),
    lambda lock: lock["lane"].update(kernel_version="4.19.325"),
    lambda lock: lock["partition_map"].update(boot="mmcblk0p62"),
])
def test_bad_source_lock_is_rejected_without_normalizing_values(mutation):
    lock = retired_android10_lock()
    mutation(lock)
    assert api("validate_lock")(lock)


def test_cache_verifies_bytes_and_rejects_missing_changed_or_escaped_files(tmp_path):
    import hashlib
    cache = tmp_path / "cache"
    cache.mkdir()
    source = cache / "source.mk"
    source.write_bytes(b"synthetic parser fixture, not Android source")
    lock = {"probes": [{"cache_path": "source.mk", "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}]}
    verify = api("verify_cache")
    assert verify(lock, cache) == ([], 1)
    source.write_bytes(b"changed")
    assert verify(lock, cache)[0]
    source.unlink()
    assert verify(lock, cache)[0]
    outside = tmp_path / "outside"
    outside.write_text("do not consume")
    source.symlink_to(outside)
    assert verify(lock, cache)[0]
    lock["probes"][0]["cache_path"] = "../outside"
    assert verify(lock, cache)[0]


def test_cli_rejects_nonregular_probe_without_hanging(tmp_path):
    import os
    cache = tmp_path / "cache"
    cache.mkdir()
    os.mkfifo(cache / "base-default.xml")
    result = subprocess.run([sys.executable, str(SCRIPT), "--lock", str(stage_retired_lock(tmp_path)),
                             "--source-cache", str(cache)],
                            capture_output=True, text=True, timeout=2)
    assert result.returncode == 2
    report = json.loads(result.stdout)
    assert any("regular file" in b["detail"] for b in report["blockers"])


def test_actual_tree_reports_source_and_packaging_blockers():
    findings = api("inspect_tree")(ROOT, json.loads(LOCK.read_text()))
    ids = {item["id"] for item in findings}
    assert {"manifest-version", "board-inheritance", "product-base",
            "android-fstab"} <= ids
    assert "version-spec" not in ids  # Authored locally; publication/staging is separate.
    assert not {"manifest-floating", "manifest-device", "manifest-configs",
                "manifest-rpm-layout", "kernel-lane", "hal-helper", "configs-helper",
                "board-kernel-source", "product-boardconfig", "product-rpm",
                "copy-source", "installer-unreviewed"} & ids


@pytest.mark.parametrize("relative,invalid_line,expected", [
    ("device/xiaomi/wayne/BoardConfig.mk", "TARGET_KERNEL_SOURCE := https://example.invalid/kernel", "board-kernel-source"),
    ("device/xiaomi/wayne/device.mk", "$(call inherit-product, device/xiaomi/wayne/BoardConfig.mk)", "product-boardconfig"),
    ("device/xiaomi/wayne/wayne.mk", "$(call inherit-product-if-exists, droid-hal-wayne/droid-hal-wayne.spec)", "product-rpm"),
    ("device/xiaomi/wayne/device.mk", "PRODUCT_COPY_FILES += device/xiaomi/wayne/kernel-modules:root/lib/modules", "copy-source"),
])
def test_repaired_constructs_still_fail_audit_if_reintroduced(tmp_path, relative, invalid_line, expected):
    import shutil
    for directory in ("device", "manifests", "droid-hal-wayne", "droid-config-wayne"):
        shutil.copytree(ROOT / directory, tmp_path / directory, symlinks=True)
    target = tmp_path / relative
    target.write_text(target.read_text() + "\n" + invalid_line + "\n")
    findings = api("inspect_tree")(tmp_path, json.loads(LOCK.read_text()))
    assert expected in {item["id"] for item in findings}


@pytest.mark.parametrize("value", ["0", "false", "1"])
def test_installer_guard_uses_rpm_macro_existence_not_boolean(tmp_path, value):
    import shutil
    for directory in ("device", "manifests", "droid-hal-wayne", "droid-config-wayne"):
        shutil.copytree(ROOT / directory, tmp_path / directory, symlinks=True)
    spec = tmp_path / "droid-hal-wayne/droid-hal-wayne.spec"
    # Inject a bad definition explicitly; the real spec now leaves it undefined.
    spec.write_text(spec.read_text() + f"\n%define installable_zip {value}\n")
    findings = api("inspect_tree")(tmp_path, json.loads(LOCK.read_text()))
    assert "installer-unreviewed" in {item["id"] for item in findings}


def test_a_only_guard_rejects_real_flags_but_not_comments(tmp_path):
    import shutil
    for directory in ("device", "manifests", "droid-hal-wayne", "droid-config-wayne"):
        shutil.copytree(ROOT / directory, tmp_path / directory, symlinks=True)
    inspect = api("inspect_tree")
    lock = json.loads(LOCK.read_text())
    board = tmp_path / "device/xiaomi/wayne/BoardConfig.mk"
    with board.open("a") as stream:
        stream.write("\n# BOARD_USES_RECOVERY_AS_BOOT := true\n")
    assert "a-only" not in {f["id"] for f in inspect(tmp_path, lock)}
    with board.open("a") as stream:
        stream.write("BOARD_USES_RECOVERY_AS_BOOT := true\n")
    assert "a-only" in {f["id"] for f in inspect(tmp_path, lock)}
    board.write_text(board.read_text().replace("BOARD_USES_RECOVERY_AS_BOOT := true", "BOARD_USES_RECOVERY_AS_BOOT := false"))
    fstab = tmp_path / "device/xiaomi/wayne/rootdir/etc/fstab.qcom"
    fstab.parent.mkdir(parents=True)
    fstab.write_text("/dev/block/bootdevice/by-name/vendor /vendor ext4 ro wait,slotselect\n")
    assert "a-only" in {f["id"] for f in inspect(tmp_path, lock)}


@pytest.mark.parametrize("bad_text", ['{', '[]', '{"schema": 1, "sources": [null]}'])
def test_cli_malformed_lock_is_json_failure_not_traceback(tmp_path, bad_text):
    lock = tmp_path / "bad.json"
    lock.write_text(bad_text)
    result = subprocess.run([sys.executable, str(SCRIPT), "--lock", str(lock)],
                            capture_output=True, text=True)
    assert result.returncode == 2
    assert json.loads(result.stdout)["blockers"][0]["id"] == "input-error"
    assert "Traceback" not in result.stderr


def test_retired_cli_reports_blockers_and_keeps_rootfs_lock_untouched(tmp_path):
    before = (ROOT / "rootfs/rootfs.lock.json").read_bytes()
    result = subprocess.run([sys.executable, str(SCRIPT), "--root", str(ROOT),
                             "--lock", str(stage_retired_lock(tmp_path))],
                            cwd=ROOT.parent, capture_output=True, text=True)
    assert result.returncode == 2
    report = json.loads(result.stdout)
    assert report["lock_valid"] is True
    assert report["verified_probes"] == 0
    assert {"source-cache", "vendor-tuple", "firmware-tuple", "kernel-abi", "manifest-closure", "product-base"} <= {f["id"] for f in report["blockers"]}
    assert (ROOT / "rootfs/rootfs.lock.json").read_bytes() == before


def test_current_checkout_fails_closed_without_network_or_builds():
    result = subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT,
                            text=True, capture_output=True)
    assert result.returncode == 2, result.stderr
    report = json.loads(result.stdout)
    assert report["ready"] is False
    assert report["source_preflight_passed"] is False
    assert report["network"] == "none"
    assert report["blockers"]
    assert report["qualification"] == "source audit only; no build, RPM, rootfs or device qualification"
