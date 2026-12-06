"""Base selection is not vendor, build or handset qualification."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "4a43daf7abbd3913efb45b8b8772f8549d074f25"
OLD_BASE = "f2ffbb25b3669c957848405688f614a5298f940c"


def test_selected_android_base_is_vendor_generation_candidate_not_gsi():
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    assert lock["lane"]["android_version"] == "15"
    assert lock["lane"]["hybris_branch"] == "hybris-22.2"
    base = next(s for s in lock["sources"] if s["role"] == "base_manifest")
    assert base["commit"] == BASE
    assert base["observed_branch"] == "hybris-22.2"
    assert lock["status"] == "reference-only"
    assert lock["qualified_for_wayne"] is False
    # Selected kernel source is independently observed; runtime identity is unqualified.
    assert lock["lane"]["kernel_version"] == "4.19.325"
    assert lock["lane"]["vendor_android_version"] is None
    assert lock["lane"]["firmware_snapshot_sha256"] is None
    manifest = (ROOT / "manifests/wayne.xml").read_text()
    assert BASE in manifest
    assert "Android-15 / hybris-22.2" in manifest
    assert "not build-ready" in manifest


def test_new_base_probes_retain_old_base_evidence_and_bind_observed_hashes():
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    probes = [p for p in lock["probes"] if p["role"] == "base_manifest"]
    # Only the selected A15 base is a live probe; retired A10/A13 base is
    # preserved separately as historical evidence, not as a live probe.
    assert len(probes) == 2
    expected = {
        "android15/base-default.xml": ("default.xml", "bf38234a836c8922d7de75d8b12927e90cc5ec2c0e57631a197a4be7753a9d4b"),
        "android15/base-snippets.xml": ("snippets/lineage.xml", "8baa5952994dbe68114f4d1a030f418f5c90073ffbb57559d986e3044c395764"),
    }
    for path, (file, digest) in expected.items():
        probe = next(p for p in probes if p["cache_path"] == path)
        assert probe["file"] == file
        assert probe["sha256"] == digest
        assert probe["url"] == f"https://raw.githubusercontent.com/mer-hybris/android/{BASE}/{file}"
    historical = lock["historical_base_evidence"]
    assert {p["cache_path"] for p in historical["probes"]} == {
        "base-default.xml", "base-snippets.xml"}
    assert historical["commit"] == OLD_BASE


def test_android15_canonical_lane_keeps_kernel_and_branch_checks_load_bearing():
    import copy
    import runpy

    validate = runpy.run_path(str(ROOT / "scripts/audit_hal_sources"))["validate_lock"]
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    lock["lane"].update(android_version="15", hybris_branch="hybris-22.2",
                        kernel_version="4.19.325")
    kernel = next(s for s in lock["sources"] if s["role"] == "kernel")
    kernel["observed_kernel_version"] = "4.19.325"
    assert validate(lock) == []
    for mutation, message in [({"hybris_branch": "hybris-20.0"}, "canonical"),
                              ({"kernel_version": "4.4.247"}, "pinned kernel")]:
        invalid = copy.deepcopy(lock)
        invalid["lane"].update(mutation)
        assert any(message in error for error in validate(invalid))


def test_selected_lane_is_accepted_by_migrated_auditor():
    import runpy
    import subprocess
    import sys
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    script = ROOT / "scripts/audit_hal_sources"
    # The migrated auditor accepts any single declared lane; the selected A15
    # lock must therefore be structurally valid (not rejected as mixed).
    assert runpy.run_path(str(script))["validate_lock"](lock) == []
    before = (ROOT / "rootfs/rootfs.lock.json").read_bytes()
    result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
    assert result.returncode == 2
    report = json.loads(result.stdout)
    # Still fails closed, but on qualification gaps -- not on a stale lane string.
    assert report["ready"] is False
    assert report["lock_valid"] is True
    assert "Android-15" in next(b["detail"] for b in report["blockers"] if b["id"] == "vendor-tuple")
    assert "4.19.325" in next(b["detail"] for b in report["blockers"] if b["id"] == "kernel-abi")
    vendor_result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/audit_vendor_plan"), "--lock", str(ROOT / "bsp/source-inputs.lock.json")],
        capture_output=True, text=True)
    assert vendor_result.returncode == 2
    vendor_report = json.loads(vendor_result.stdout)
    assert vendor_report["lock_valid"] is True and vendor_report["ready"] is False
    assert "Android-15" in next(b["detail"] for b in vendor_report["blockers"] if b["id"] == "vendor-tuple")
    assert "4.19.325" in next(b["detail"] for b in vendor_report["blockers"] if b["id"] == "kernel-abi")
    assert report["network"] == "none"
    assert all(b["id"] != "source-lock" or "lane" not in b["detail"].lower()
               for b in report["blockers"])
    assert (ROOT / "rootfs/rootfs.lock.json").read_bytes() == before

def test_selected_a15_lane_binds_installed_vendor_notes_and_observed_source_bytes():
    import hashlib
    import re
    import xml.etree.ElementTree as ET

    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    evidence = json.loads((ROOT / "bsp/evidence/vendor-installed-identity.json").read_text())
    notes = evidence["per_blob_android_note_audit"]
    assert (lock["lane"]["android_version"], lock["lane"]["hybris_branch"]) == ("15", "hybris-22.2")
    kernel = next(s for s in lock["sources"] if s["role"] == "kernel")
    assert kernel["observed_branch"] == "lineage-22.2"
    assert kernel["observed_kernel_version"] == lock["lane"]["kernel_version"] == "4.19.325"
    assert notes["max_android_note_api"] == 35
    assert notes["api_counts"] == {"28": 3, "29": 5, "30": 9, "33": 1, "35": 40, "no_android_note": 1}
    assert sum(notes["api_counts"].values()) == notes["total_elfs"] == 59
    assert notes["critical_hybris_blobs_api35"]
    assert evidence["vendor_image_build_prop_observed"]["ro.vendor.build.version.sdk"] == "35"
    observations = json.loads((ROOT / "bsp/evidence/android15-source-observations.json").read_text())
    assert observations["ready"] is False
    documents = observations["documents"]
    for doc in documents:
        assert hashlib.sha256(doc["text"].encode()).hexdigest() == doc["sha256"]
        if doc["role"] in {"base_manifest", "kernel"}:
            source = next(s for s in lock["sources"] if s["role"] == doc["role"])
            assert (doc["commit"], doc["repository"]) == (source["commit"], source["repository"])
            assert any(p["url"] == doc["url"] and p["sha256"] == doc["sha256"] for p in lock["probes"])
    default = ET.fromstring(next(d["text"] for d in documents if d["file"] == "default.xml"))
    default_settings = default.find("default")
    assert default_settings is not None
    assert default_settings.get("revision") == "refs/heads/lineage-22.2"
    makefile = next(d["text"] for d in documents if d["role"] == "kernel")
    versions = [re.search(r"^" + name + r" = (\d+)$", makefile, re.M)
                for name in ("VERSION", "PATCHLEVEL", "SUBLEVEL")]
    assert all(versions)
    assert ".".join(match[1] for match in versions if match) == kernel["observed_kernel_version"]
    assert lock["lane"]["kernel_config"] == "vendor/sdm660-perf_defconfig vendor/xiaomi/sdm660.config"
