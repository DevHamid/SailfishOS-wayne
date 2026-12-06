"""Base selection is not vendor, build or handset qualification."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "1e982642f81b76b4fb7830baba06d9d8c756454d"


def test_selected_android_base_is_vendor_generation_candidate_not_gsi():
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    assert lock["lane"]["android_version"] == "13"
    assert lock["lane"]["hybris_branch"] == "hybris-20.0"
    base = next(s for s in lock["sources"] if s["role"] == "base_manifest")
    assert base["commit"] == BASE
    assert base["observed_branch"] == "hybris-20.0"
    assert lock["status"] == "reference-only"
    assert lock["qualified_for_wayne"] is False
    # Retained donor pins must not be relabelled as the captured 4.19 kernel.
    assert lock["lane"]["kernel_version"] == "4.4.247"
    assert lock["lane"]["vendor_android_version"] is None
    assert lock["lane"]["firmware_snapshot_sha256"] is None
    manifest = (ROOT / "manifests/wayne.xml").read_text()
    assert BASE in manifest
    assert "Android-13 / hybris-20.0" in manifest
    assert "not build-ready" in manifest


def test_new_base_probes_retain_old_base_evidence_and_bind_observed_hashes():
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    probes = [p for p in lock["probes"] if p["role"] == "base_manifest"]
    assert len(probes) == 4
    expected = {
        "android13/base-default.xml": ("default.xml", "6c1124d513dab5328351bac203de8a74c8377e84e7061fb97731b0ff99a0c6b8"),
        "android13/base-snippets.xml": ("snippets/lineage.xml", "1f597e8e63115a88ad7303c3b113ba7a1034f5736e5b1fad1b47efa96a3ee9fb"),
    }
    for path, (file, digest) in expected.items():
        probe = next(p for p in probes if p["cache_path"] == path)
        assert probe["file"] == file
        assert probe["sha256"] == digest
        assert probe["url"] == f"https://raw.githubusercontent.com/mer-hybris/android/{BASE}/{file}"
    from android_base_fixtures import OLD_BASE
    assert {p["cache_path"] for p in probes if OLD_BASE in p["url"]} == {
        "base-default.xml", "base-snippets.xml"}


def test_selected_mixed_lane_is_rejected_by_unmigrated_auditor():
    import runpy
    import subprocess
    import sys
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    script = ROOT / "scripts/audit_hal_sources"
    errors = runpy.run_path(str(script))["validate_lock"](lock)
    assert errors == [
        "reference lane is Android 10 / hybris-17.1 / 4.4.247 / wayne_defconfig; mixed lanes need a new review",
        "probe must bind repository, immutable commit, file and SHA256",
        "probe must bind repository, immutable commit, file and SHA256",
    ]
    before = (ROOT / "rootfs/rootfs.lock.json").read_bytes()
    result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
    assert result.returncode == 2
    report = json.loads(result.stdout)
    assert report["lock_valid"] is False
    assert report["ready"] is False
    assert report["source_preflight_passed"] is False
    assert report["network"] == "none"
    assert report["verified_probes"] == 0
    assert report["blockers"] == [{"id": "source-lock", "detail": e} for e in errors]
    assert (ROOT / "rootfs/rootfs.lock.json").read_bytes() == before
