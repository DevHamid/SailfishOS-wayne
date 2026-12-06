"""Base selection is not vendor, build or handset qualification."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "1e982642f81b76b4fb7830baba06d9d8c756454d"
OLD_BASE = "f2ffbb25b3669c957848405688f614a5298f940c"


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
    # Only the selected A13 base is a live probe; retired A10 donor base is
    # preserved separately as historical evidence, not as a live probe.
    assert len(probes) == 2
    expected = {
        "android13/base-default.xml": ("default.xml", "6c1124d513dab5328351bac203de8a74c8377e84e7061fb97731b0ff99a0c6b8"),
        "android13/base-snippets.xml": ("snippets/lineage.xml", "1f597e8e63115a88ad7303c3b113ba7a1034f5736e5b1fad1b47efa96a3ee9fb"),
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


def test_selected_lane_is_accepted_by_migrated_auditor():
    import runpy
    import subprocess
    import sys
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    script = ROOT / "scripts/audit_hal_sources"
    # The migrated auditor accepts any single declared lane; the selected A13
    # lock must therefore be structurally valid (not rejected as mixed).
    assert runpy.run_path(str(script))["validate_lock"](lock) == []
    before = (ROOT / "rootfs/rootfs.lock.json").read_bytes()
    result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
    assert result.returncode == 2
    report = json.loads(result.stdout)
    # Still fails closed, but on qualification gaps -- not on a stale lane string.
    assert report["ready"] is False
    assert report["network"] == "none"
    assert all(b["id"] != "source-lock" or "lane" not in b["detail"].lower()
               for b in report["blockers"])
    assert (ROOT / "rootfs/rootfs.lock.json").read_bytes() == before
