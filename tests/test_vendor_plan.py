"""Offline provenance checks; synthetic fixtures are never device evidence."""
import json
import pathlib
import subprocess
import sys
import copy
import hashlib
import runpy

import pytest

from android_base_fixtures import retired_android10_lock


def api(name):
    assert SCRIPT.is_file(), "Missing offline vendor-prerequisite checker"
    function = runpy.run_path(str(SCRIPT)).get(name)
    assert callable(function), f"Missing vendor-plan behavior: {name}"
    return function

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/audit_vendor_plan"


def cli(*args):
    assert SCRIPT.is_file(), "Missing offline vendor-prerequisite checker"
    result = subprocess.run([sys.executable, "-B", str(SCRIPT), *map(str, args)],
                            cwd=ROOT.parent, capture_output=True, text=True, timeout=5)
    assert result.returncode == 2, result.stderr
    assert not result.stderr
    return json.loads(result.stdout)


def test_no_inputs_stays_blocked_without_changing_locks():
    paths = [ROOT / name for name in ("bsp/source-inputs.lock.json", "rootfs/rootfs.lock.json")]
    before = [p.read_bytes() for p in paths]
    report = cli()
    assert report["ready"] is False
    assert report["network"] == "none"
    assert report["read_only"] is True
    assert report["recipe_inputs_verified"] is False
    assert {"source-cache", "extraction-helper", "vendor-tuple", "firmware-tuple", "kernel-abi"} <= {
        item["id"] for item in report["blockers"]}
    assert before == [p.read_bytes() for p in paths]


def test_legacy_recipe_probe_contract_and_inventory_parser():
    # This parser intentionally understands the preserved shell donor recipe,
    # not the selected A15 Python extraction chain.
    lock = retired_android10_lock()
    required = runpy.run_path(str(SCRIPT)).get("REQUIRED_PROBES")
    assert required, "Missing auditable extraction recipe probe contract"
    assert set(required) <= {(p["role"], p["file"]) for p in lock["probes"]}
    entries = api("parse_blob_list")(
        "# from donor: this is a comment, not provenance\n"
        "-vendor/lib64/a.so:vendor/lib64/b.so|" + "a" * 40 + "|" + "b" * 40 + "\n"
        "vendor/etc/watermark.png\n")
    assert entries == [
        {"source": "vendor/lib64/a.so", "destination": "vendor/lib64/b.so", "package": True,
         "legacy_hashes": ["a" * 40, "b" * 40]},
        {"source": "vendor/etc/watermark.png", "destination": "vendor/etc/watermark.png", "package": False,
         "legacy_hashes": []},
    ]


@pytest.mark.parametrize("text", ["../escape", "vendor/a:/absolute", "vendor/a|not-a-hash",
                                       "vendor/a;UNREVIEWED", "vendor/a vendor/b", "vendor/a:vendor/b:vendor/c"])
def test_blob_parser_fails_closed_on_unknown_or_unsafe_syntax(text):
    with pytest.raises(ValueError):
        api("parse_blob_list")(text)


def test_observed_legacy_certificate_annotation_is_preserved_not_a_destination():
    entries = api("parse_blob_list")(
        "-vendor/app/TimeService/TimeService.apk;:timeservice_app_cert-legacy-um|" + "a" * 40)
    assert entries[0]["source"] == "vendor/app/TimeService/TimeService.apk"
    assert entries[0]["destination"] == entries[0]["source"]
    assert entries[0]["certificate"] == "timeservice_app_cert-legacy-um"


def recipe_fixture(tmp_path):
    """Synthetic source-contract bytes, not copies or evidence of upstream files."""
    files = {key: "# synthetic\n" for key in runpy.run_path(str(SCRIPT))["REQUIRED_PROBES"]}
    for role in ("device_wayne", "device_wayne_common", "device_sdm660"):
        files[role, "proprietary-files.txt"] = "vendor/lib64/" + role + ".so\n"
    files["device_sdm660", "proprietary-files-fm.txt"] = "vendor/lib64/fm.so\n"
    for role, path in [("device_wayne", "device/xiaomi/wayne-common"),
                       ("device_wayne_common", "device/xiaomi/sdm660-common"),
                       ("device_sdm660", "kernel/xiaomi/sdm660")]:
        files[role, "lineage.dependencies"] = json.dumps([{"target_path": path}])
    lock = {"probes": []}
    for (role, name), text in files.items():
        relative = role + "/" + name
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        lock["probes"].append({"role": role, "file": name, "cache_path": relative,
                               "sha256": hashlib.sha256(text.encode()).hexdigest()})
    return lock


def test_recipe_hash_gate_counts_all_lists_and_never_executes(tmp_path):
    inspect = api("inspect_recipe")
    lock = recipe_fixture(tmp_path)
    report = inspect(lock, tmp_path)
    assert report["errors"] == []
    assert report["verified_probes"] == len(lock["probes"])
    assert sum(item["entries"] for item in report["lists"]) == 4
    assert report["cross_list_duplicate_destinations"] == []
    target = tmp_path / "device_wayne/extract-files.sh"
    target.write_text("#!/bin/sh\nexit 99\n")
    assert "SHA256" in " ".join(inspect(lock, tmp_path)["errors"])
    target.unlink()
    assert inspect(lock, tmp_path)["errors"]


@pytest.mark.parametrize("kind", ["traversal", "symlink", "parent-symlink", "fifo", "oversize", "duplicate", "missing-probe"])
def test_recipe_rejects_untrusted_or_unbounded_inputs(tmp_path, kind):
    inspect = api("inspect_recipe")
    lock = recipe_fixture(tmp_path)
    probe = next(p for p in lock["probes"] if p["role"] == "device_wayne" and p["file"] == "extract-files.sh")
    target = tmp_path / probe["cache_path"]
    if kind == "traversal":
        probe["cache_path"] = "../escape"
    elif kind == "symlink":
        target.unlink()
        target.symlink_to(tmp_path / "device_sdm660/extract-files.sh")
    elif kind == "parent-symlink":
        (tmp_path / "redirect").symlink_to(tmp_path / "device_wayne", target_is_directory=True)
        probe["cache_path"] = "redirect/extract-files.sh"
    elif kind == "fifo":
        import os
        target.unlink()
        os.mkfifo(target)
    elif kind == "oversize":
        target.write_bytes(b"x" * (1024 * 1024 + 1))
    elif kind == "duplicate":
        lock["probes"].append(copy.deepcopy(probe))
    else:
        lock["probes"].remove(probe)
    assert inspect(lock, tmp_path)["errors"]


def test_cli_validates_legacy_recipe_bytes_but_never_qualifies_them(tmp_path):
    fixture = recipe_fixture(tmp_path)
    lock = retired_android10_lock()
    replacements = {(p["role"], p["file"]): p for p in fixture["probes"]}
    for probe in lock["probes"]:
        replacement = replacements.get((probe["role"], probe["file"]))
        if replacement:
            probe.update(cache_path=replacement["cache_path"], sha256=replacement["sha256"])
    path = tmp_path / "lock.json"
    path.write_text(json.dumps(lock))
    report = cli("--lock", path, "--source-cache", tmp_path)
    assert report["lock_valid"] is True
    assert report["recipe_inputs_verified"] is True
    assert report["recipe"]["verified_probes"] == len(replacements)
    assert report["ready"] is False
    assert {"vendor-tuple", "firmware-tuple", "kernel-abi"} <= {b["id"] for b in report["blockers"]}


@pytest.mark.parametrize("text", ["{", "[]", '{"sources": [null]}'])
def test_cli_bad_lock_is_json_failure(tmp_path, text):
    path = tmp_path / "bad-lock.json"
    path.write_text(text)
    report = cli("--lock", path)
    assert report["lock_valid"] is False
    assert "input-error" in {b["id"] for b in report["blockers"]}


def packet_fixture(tmp_path):
    """Synthetic receipt documents only; never representative proprietary blobs."""
    roles = ["source-identities", "extraction-receipt", "blob-inventory", "firmware-inventory",
             "generated-makefiles", "compatibility-review", "redistribution-review"]
    packet = {"schema": 1, "device": "wayne", "android_version": "10",
              "vendor_origin": "regenerated-extraction", "partition_map": {
                  "boot": "mmcblk0p58", "recovery": "mmcblk0p59", "vendor": "mmcblk0p62", "userdata": "mmcblk0p64"},
              "artifacts": []}
    for role in roles:
        data = ("SYNTHETIC " + role + "\n").encode()
        (tmp_path / (role + ".txt")).write_bytes(data)
        packet["artifacts"].append({"role": role, "path": role + ".txt", "sha256": hashlib.sha256(data).hexdigest()})
    (tmp_path / "provenance.json").write_text(json.dumps(packet))
    return packet


def test_packet_integrity_is_separate_from_trust_and_bsp_qualification(tmp_path):
    packet_fixture(tmp_path)
    report = cli("--packet-dir", tmp_path)
    assert report["packet_integrity_verified"] is True
    assert report["packet"]["verified_artifacts"] == 7
    assert report["ready"] is False
    assert {"vendor-tuple", "firmware-tuple", "kernel-abi"} <= {b["id"] for b in report["blockers"]}
    (tmp_path / "firmware-inventory.txt").write_text("changed")
    report = cli("--packet-dir", tmp_path)
    assert report["packet_integrity_verified"] is False
    assert "provenance-packet" in {b["id"] for b in report["blockers"]}


@pytest.mark.parametrize("kind", ["android15", "archive16", "donor-map", "wrong-device", "missing", "boolean-schema",
                                       "duplicate", "traversal", "symlink", "empty", "bad-sha"])
def test_packet_refuses_mixed_lanes_and_unverifiable_documents(tmp_path, kind):
    packet = packet_fixture(tmp_path)
    if kind == "android15":
        packet["android_version"] = "15"
    elif kind == "archive16":
        packet["vendor_origin"] = "hybris-16.0-monolithic"
    elif kind == "donor-map":
        packet["partition_map"]["boot"] = "mmcblk0p62"
    elif kind == "wrong-device":
        packet["device"] = "jasmine_sprout"
    elif kind == "boolean-schema":
        packet["schema"] = True
    elif kind == "missing":
        packet["artifacts"].pop()
    elif kind == "duplicate":
        packet["artifacts"].append(copy.deepcopy(packet["artifacts"][0]))
    elif kind == "traversal":
        packet["artifacts"][0]["path"] = "../escape"
    elif kind == "symlink":
        target = tmp_path / packet["artifacts"][0]["path"]
        target.unlink()
        target.symlink_to(tmp_path / packet["artifacts"][1]["path"])
    elif kind == "empty":
        (tmp_path / packet["artifacts"][0]["path"]).write_bytes(b"")
        packet["artifacts"][0]["sha256"] = hashlib.sha256(b"").hexdigest()
    else:
        packet["artifacts"][0]["sha256"] = " " + "a" * 64
    (tmp_path / "provenance.json").write_text(json.dumps(packet))
    report = cli("--packet-dir", tmp_path)
    assert report["packet_integrity_verified"] is False
    assert report["ready"] is False


def test_plan_records_recipe_hazards_and_separates_integrity_from_qualification():
    path = ROOT / "bsp/vendor-provenance.md"
    assert path.is_file(), "Missing auditable vendor/firmware prerequisite plan"
    text = path.read_text()
    for term in ("mmcblk0p58", "mmcblk0p59", "mmcblk0p62", "mmcblk0p64", "Android-15",
                 "hybris-16.0", "SRC=adb", "CLEAN_VENDOR=true", "libgf_ca.so", "patchelf",
                 "proprietary-files-fm.txt", "extract_utils.sh", "VINTF", "VNDK",
                 "raw firmware", "rollback", "Next orchestrator decision"):
        assert term in text, term
    for role in runpy.run_path(str(SCRIPT))["PACKET_ROLES"]:
        assert role in text


def test_checker_has_no_network_subprocess_or_filesystem_write_side_effects():
    guard = '''
import os, runpy, sys
script = sys.argv[1]
def audit(event, args):
    if event.startswith(("socket.", "subprocess.")) or event in ("os.system", "os.remove", "os.rename", "os.mkdir", "os.symlink", "os.chmod"):
        raise AssertionError("Forbidden side effect: " + event)
    if event == "open":
        mode, flags = args[1:3]
        if (isinstance(mode, str) and any(c in mode for c in "wax+")) or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
            raise AssertionError("Forbidden write-open")
sys.addaudithook(audit)
sys.argv = [script]
runpy.run_path(script, run_name="__main__")
'''
    result = subprocess.run([sys.executable, "-B", "-c", guard, str(SCRIPT)],
                            capture_output=True, text=True, timeout=5)
    assert result.returncode == 2, result.stderr
    assert not result.stderr
    assert json.loads(result.stdout)["ready"] is False
