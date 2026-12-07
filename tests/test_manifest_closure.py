"""Offline source resolution evidence is not sync/build or BSP qualification."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "bsp/evidence/manifest-closure.json"


def load_evidence():
    assert EVIDENCE.is_file(), "Full manifest inventory and resolution evidence are missing"
    return json.loads(EVIDENCE.read_text())


def projects(evidence):
    return [p for group in evidence["projects_by_role"].values() for p in group]


def test_manifest_closure_evidence_is_explicit_and_fail_closed():
    evidence = load_evidence()
    assert evidence["schema"] == 1
    assert evidence["ready"] is False
    assert evidence["qualified_for_wayne"] is False
    assert evidence["lane"] == {
        "android_version": "15", "hybris_branch": "hybris-22.2",
        "lineage_branch": "lineage-22.2", "kernel_version": "4.19.325",
        "vendor_binding": "lineageos-sdm660 lineage-22.2 tree",
    }
    assert set(evidence["projects_by_role"]) == {
        "platform", "device", "vendor", "kernel", "config-layer", "tooling"}
    required = projects(evidence)
    assert required
    assert len({p["id"] for p in required}) == len(required)
    gaps = evidence["unresolved_gaps"]
    unresolved_ids = [g["project_id"] for g in gaps if g.get("project_id")]
    assert len(unresolved_ids) == len(set(unresolved_ids))
    unresolved = set(unresolved_ids)
    verified = 0
    for project in required:
        assert project["required"] is True
        assert project["repo"].startswith("https://")
        assert project["requested_revision"]
        assert type(project["verified"]) is bool
        assert project["resolution"]["method"]
        checks = project["resolution"]["checks"]
        assert checks, project["id"]
        for check in checks:
            assert check["url"].startswith("https://")
            assert type(check["http_status"]) is int
            assert re.fullmatch(r"[0-9a-f]{64}", check["sha256"])
            assert check["observed_at"]
        if project["verified"]:
            verified += 1
            assert re.fullmatch(r"[0-9a-f]{40}", project["revision"])
            assert all(c["http_status"] == 200 for c in checks)
            assert project["id"] not in unresolved
            if project["repo"].startswith("https://github.com/"):
                api = project["repo"].replace("https://github.com/", "https://api.github.com/repos/")
                assert [c["url"] for c in checks] == [
                    api, api + "/commits/" + project["requested_revision"]]
            else:
                assert [c["url"] for c in checks] == [
                    project["repo"] + "/+/" + project["requested_revision"] + "?format=JSON"]
            if re.fullmatch(r"[0-9a-f]{40}", project["requested_revision"]):
                assert project["revision"] == project["requested_revision"]
        else:
            assert project["revision"] is None
            assert project["reason"]
            assert project["id"] in unresolved, project["id"]
    assert evidence["counts"]["total_required"] == len(required)
    assert evidence["counts"]["verified_resolving"] == verified
    assert evidence["counts"]["unresolved"] == len(required) - verified == len(unresolved)
    assert evidence["counts"]["unresolved_gaps"] == len(gaps)
    for role, group in evidence["projects_by_role"].items():
        assert all(p["role"] == role for p in group)
        assert evidence["counts"]["by_role"][role] == {
            "total_required": len(group),
            "verified_resolving": sum(p["verified"] for p in group),
            "unresolved": sum(not p["verified"] for p in group),
        }
    assert evidence["closure_complete"] is False
    assert any(g["kind"] == "integration" for g in gaps)


def test_every_inherited_checkout_is_enumerated_not_hidden_behind_base_pin():
    evidence = load_evidence()
    docs = evidence["base_manifest"]["documents"]
    assert {d["file"]: d["project_count"] for d in docs} == {
        "default.xml": 974, "snippets/lineage.xml": 167, "snippets/pixel.xml": 0}
    base = {d["file"]: ET.fromstring(d["text"]) for d in docs}
    assert {p.get("name") for p in base["default.xml"].findall("include")} == {
        "snippets/lineage.xml", "snippets/pixel.xml"}
    declared = {p.get("path") for doc in base.values() for p in doc.findall("project")}
    assert len(declared) == 1141
    extra = {
        ".repo/manifests", "device/xiaomi/wayne", "device/xiaomi/wayne-common",
        "device/xiaomi/sdm660-common", "vendor/xiaomi/wayne", "vendor/xiaomi/wayne-common",
        "vendor/xiaomi/sdm660-common", "kernel/xiaomi/sdm660", "hardware/xiaomi", "rpm/dhd",
        "hybris/droid-configs/droid-configs-device",
        "hybris/droid-hal-version-wayne/droid-hal-version", "adaptation/wayne",
        "external/libhybris", "external/libhybris/libhybris",
    }
    assert {p["path"] for p in projects(evidence)} == declared | extra
    for doc in docs + evidence["documents"] + [evidence["dependency_owner_observation"]]:
        assert doc["http_status"] == 200
        assert hashlib.sha256(doc["text"].encode()).hexdigest() == doc["sha256"]
    owner = evidence["dependency_owner_observation"]
    assert '"name": "LineageOS/%s" % repo_name' in owner["text"]
    required_paths = {p["path"] for p in projects(evidence)}
    dependencies = [d for d in evidence["documents"] if d["url"].endswith("/lineage.dependencies")]
    assert len(dependencies) == 3
    for doc in dependencies:
        assert {d["target_path"] for d in json.loads(doc["text"])} <= required_paths


def test_verified_additions_extend_inherited_tooling_without_duplicate_paths():
    evidence = load_evidence()
    required = {p["path"]: p for p in projects(evidence)}
    manifest = ET.parse(ROOT / "manifests/wayne.xml").getroot()
    declarations = [p for p in manifest if p.tag in {"project", "extend-project"}]
    assert len({p.get("path") for p in declarations}) == len(declarations)
    assert evidence["manifest_updates"] == [
        "vendor/xiaomi/wayne", "hardware/xiaomi", "tools/extract-utils", "prebuilts/extract-tools"]
    inherited = {p.get("path") for d in evidence["base_manifest"]["documents"]
                 for p in ET.fromstring(d["text"]).findall("project")}
    for path in evidence["manifest_updates"]:
        p = next(p for p in declarations if p.get("path") == path)
        expected = required[path]
        assert expected["verified"] is True
        assert p.get("revision") == expected["revision"]
        assert p.get("name") == expected["repo"].removeprefix("https://github.com/")
        assert p.tag == ("extend-project" if path in inherited else "project")
    # The historical HTTP inventory predates the coherent A15 selection.
    manifest_text = (ROOT / "manifests/wayne.xml").read_text()
    assert "DO NOT sync/build" in manifest_text
    assert "Closure is NOT materialized (no repo sync)" in manifest_text
    assert "not build-ready or ABI-qualified" in manifest_text
    libhybris = manifest.find("project[@path='external/libhybris']")
    assert libhybris is not None
    assert libhybris.get("sync-s") == "true"
    child = required["external/libhybris/libhybris"]
    assert child["verified"] is True
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    assert child["revision"] == lock["submodules"][0]["gitlink"]


def test_nonexistent_config_paths_and_missing_droidmedia_branch_are_not_invented():
    evidence = load_evidence()
    discovery = evidence["config_discovery"]
    assert discovery["tree_observation"]["http_status"] == 200
    assert discovery["tree_truncated"] is False
    assert not any(p.startswith("variants/") or "wayne" in p or "sdm660" in p
                   for p in discovery["tree_paths"])
    assert "droid-configs.inc" in discovery["tree_paths"]
    assert all(p["http_status"] == 404 for p in discovery["negative_path_probes"])
    droidmedia = next(p for p in projects(evidence) if p["path"] == "external/droidmedia")
    assert droidmedia["requested_revision"] == "android15"
    assert droidmedia["revision"] is None
    assert droidmedia["verified"] is False
    assert droidmedia["resolution"]["checks"][-1]["http_status"] == 422
    assert not any(b["name"] == "android15" for b in evidence["droidmedia_discovery"]["branches"])
    deferred = [p for p in projects(evidence) if "NOT ATTEMPTED" in p.get("reason", "")]
    assert deferred
    assert all("manifest declaration only" in p["resolution"]["method"] for p in deferred)
    assert all("raw.githubusercontent.com/mer-hybris/android/" in p["resolution"]["checks"][0]["url"]
               for p in deferred)


def test_real_auditors_retain_closure_and_qualification_blockers():
    evidence = load_evidence()
    assert evidence["auditor_gate"]["manifest_closure_blocker_retained"] is True
    for script, args in [
        ("audit_hal_sources", []),
        ("audit_vendor_plan", ["--lock", str(ROOT / "bsp/source-inputs.lock.json")]),
    ]:
        result = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *args],
                                capture_output=True, text=True)
        assert result.returncode == 2, result.stderr
        report = json.loads(result.stdout)
        assert report["lock_valid"] is True
        assert report["ready"] is False
        ids = {b["id"] for b in report["blockers"]}
        assert {"kernel-abi", "vendor-tuple", "firmware-tuple"} <= ids
        if script == "audit_hal_sources":
            assert "manifest-closure" in ids
        else:
            assert {"extraction-helper", "provenance-packet"} <= ids
