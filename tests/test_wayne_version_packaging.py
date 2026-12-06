"""Source contracts only; these checks do not parse/build RPMs or qualify a BSP."""
import json
import pathlib
import re
import runpy
import shutil
import subprocess
import sys

from android_base_fixtures import stage_retired_lock

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = "droid-hal-version-wayne/rpm/droid-hal-version-wayne.spec"
IDENTITY = {
    "device": "wayne",
    "rpm_device": "wayne",
    "vendor": "xiaomi",
    "rpm_vendor": "xiaomi",
    "vendor_pretty": "Xiaomi",
    "device_pretty": "Mi 6X",
}


def active(relative):
    return "\n".join(line for line in (ROOT / relative).read_text().splitlines()
                     if line.strip() and not line.lstrip().startswith("#"))


def test_wayne_version_wrapper_is_identity_only_not_donor_feature_claims():
    text = active(SPEC)
    definitions = re.findall(r"^%define (\w+) (.+)$", text, re.M)
    assert len(definitions) == len(IDENTITY)
    assert dict(definitions) == IDENTITY
    remaining = re.sub(r"^%define \w+ .+\n?", "", text, flags=re.M).strip()
    assert remaining == "%include droid-hal-version/droid-hal-version.inc"


def test_config_and_version_specs_use_the_same_explicit_rpm_identity():
    for relative in (SPEC, "droid-config-wayne/rpm/droid-config-wayne.spec"):
        definitions = dict(re.findall(r"^%define (\w+) (.+)$", active(relative), re.M))
        for name, value in IDENTITY.items():
            assert definitions.get(name) == value, (relative, name)


def test_authored_spec_clears_only_local_absence_not_manifest_staging(tmp_path):
    for directory in ("device", "manifests", "droid-hal-wayne", "droid-config-wayne"):
        shutil.copytree(ROOT / directory, tmp_path / directory, symlinks=True)
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    inspect = runpy.run_path(str(ROOT / "scripts/audit_hal_sources"))["inspect_tree"]
    before = inspect(tmp_path, lock)
    destination = tmp_path / SPEC
    destination.parent.mkdir(parents=True)
    shutil.copyfile(ROOT / SPEC, destination)
    after = inspect(tmp_path, lock)
    assert [finding for finding in before if finding["id"] != "version-spec"] == after
    assert sum(f["id"] == "version-spec" for f in before) == 1
    assert "manifest-version" in {f["id"] for f in after}
    assert any("no Wayne spec is published" in item for item in lock["unresolved"])


def test_version_source_does_not_qualify_or_mutate_locks(tmp_path):
    paths = (ROOT / "bsp/source-inputs.lock.json", ROOT / "rootfs/rootfs.lock.json")
    before = [path.read_bytes() for path in paths]
    result = subprocess.run([sys.executable, str(ROOT / "scripts/audit_hal_sources"),
                             "--lock", str(stage_retired_lock(tmp_path))],
                            text=True, capture_output=True, check=False)
    assert result.returncode == 2, result.stderr
    report = json.loads(result.stdout)
    assert report["ready"] is False
    assert report["source_preflight_passed"] is False
    assert report["lock_valid"] is True
    assert report["network"] == "none"
    ids = {finding["id"] for finding in report["blockers"]}
    assert "version-spec" not in ids
    assert {"manifest-version", "manifest-closure", "kernel-abi", "vendor-tuple",
            "firmware-tuple", "unresolved", "source-cache"} <= ids
    assert [path.read_bytes() for path in paths] == before
