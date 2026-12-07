"""A coherent selected overlay is not a materialized or ABI-qualified closure."""
import hashlib
import json
from pathlib import Path
import runpy
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "device/xiaomi/wayne": ("lineageos-sdm660/android_device_xiaomi_wayne", "3aa96d1e1a5f3c12fdbda93b653d2e30159966e1"),
    "device/xiaomi/wayne-common": ("lineageos-sdm660/android_device_xiaomi_wayne-common", "42032a22249180fa88ac93ea68d73f3550c217cb"),
    "device/xiaomi/sdm660-common": ("lineageos-sdm660/android_device_xiaomi_sdm660-common", "a1be222f513e198aa7603ab09071a1152fbfb6ae"),
    "vendor/xiaomi/wayne": ("lineageos-sdm660/proprietary_vendor_xiaomi_wayne", "d31c6f6243085d0fea6947d10f1d178ced2d2512"),
    "vendor/xiaomi/wayne-common": ("lineageos-sdm660/proprietary_vendor_xiaomi_wayne-common", "7d6fe29148fb8567fe6f1e6a05b12b8cb2b62cb0"),
    "vendor/xiaomi/sdm660-common": ("lineageos-sdm660/proprietary_vendor_xiaomi_sdm660-common", "1d5bcb7a1460c9c924fa36c053a0ba08c5cb97b9"),
    "kernel/xiaomi/sdm660": ("lineageos-sdm660/android_kernel_xiaomi_sdm660", "0eaf76b319b586a7974036cbcdd1c1e8f35364bd"),
    "external/droidmedia": ("sailfishos/droidmedia", "f045c162b469a7a3b052023b11f8a37ea54d9e93"),
    "rpm/dhd": ("mer-hybris/droid-hal-device", "775f6c05123ca7e58422df1fcfd51943eb56920f"),
}


def test_manifest_and_lock_select_verified_a15_source_family():
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    projects = {p.get("path"): p for p in ET.parse(ROOT / "manifests/wayne.xml").getroot()
                if p.tag in {"project", "extend-project"}}
    sources = {s["android_path"]: s for s in lock["sources"]}
    for path, (name, commit) in PINS.items():
        project = projects[path]
        assert (project.get("name"), project.get("revision")) == (name, commit)
        assert project.get("remote") == (None if project.tag == "extend-project" else "wayne-github")
        assert (sources[path]["repository"], sources[path]["commit"]) == ("https://github.com/" + name, commit)
    assert not any("SailfishOS-MI-A2" in p.get("name", "") for path, p in projects.items()
                   if (path or "").startswith(("device/", "vendor/")))
    validate = runpy.run_path(str(ROOT / "scripts/audit_hal_sources"))["validate_lock"]
    assert validate(lock) == []
    missing_vendor = dict(lock, sources=[s for s in lock["sources"] if s["role"] != "vendor_wayne"])
    assert validate(missing_vendor)  # The newly locked vendor input cannot disappear.
    assert lock["qualified_for_wayne"] is False
    assert lock["lane"]["vendor_android_version"] is None
    assert lock["lane"]["firmware_snapshot_sha256"] is None


def test_selected_probes_are_real_bytes_not_relabelled_donor_hashes():
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    evidence = json.loads((ROOT / "bsp/evidence/android15-manifest-selection.json").read_text())
    assert evidence["ready"] is False
    assert evidence["closure_materialized"] is False
    assert {v["path"] for v in evidence["pin_reverification"]} == set(PINS)
    for verification in evidence["pin_reverification"]:
        assert verification["errors"] == []
        assert verification["commit"] == PINS[verification["path"]][1]
        checks = verification["checks"] + verification.get("retries", [])
        assert all(any(c["url"] == verification["repository"].replace(
            "https://github.com/", "https://api.github.com/repos/") + suffix
            and c["http_status"] == 200 for c in checks)
            for suffix in ("", "/commits/" + verification["commit"], "/branches/" + verification["branch"]))
    for doc in evidence["documents"]:
        assert hashlib.sha256(doc["text"].encode()).hexdigest() == doc["sha256"]
        assert any(p["url"] == doc["url"] and p["sha256"] == doc["sha256"] for p in lock["probes"])
    texts = {d["file"]: d["text"] for d in evidence["documents"]}
    assert '#if ANDROID_MAJOR == 15\n#include "services_15_0_0.h"' in texts["services/services.h"]
    assert '#if ANDROID_MAJOR == 15\n#include "audiopolicy_15_0_0.h"' in texts["services/audiopolicy/audiopolicy.h"]
    assert 'if [ $android_version_major -ge "15" ]; then' in texts["droid-hal-device.inc"]
    assert "#include <android/api-level.h>" in texts["droid-hal-device.inc"]
    historical = lock["historical_android10_overlay"]
    assert historical["sources"]
    assert historical["probes"]


def test_a15_python_recipe_is_not_accepted_as_legacy_shell_recipe(tmp_path):
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    evidence = json.loads((ROOT / "bsp/evidence/android15-manifest-selection.json").read_text())
    for doc in evidence["documents"]:
        target = tmp_path / doc["cache_path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(doc["text"])
    inspect = runpy.run_path(str(ROOT / "scripts/audit_vendor_plan"))["inspect_recipe"]
    report = inspect(lock, tmp_path)
    assert report["errors"]
    assert any("device_wayne_common/extract-files.sh" in error for error in report["errors"])
    assert any("device_sdm660/extract-files.sh" in error for error in report["errors"])
