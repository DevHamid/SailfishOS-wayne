"""Bounded upstream helper checks; never extraction, RPM build or phone access."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import xml.etree.ElementTree as ET

import pytest

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "bsp/evidence/android15-helper-observations.json"
CONFIG_COMMIT = "9dbdf14a36c784df1e0a2c4bba09b5bfe4768d75"
PATCH = ROOT / "patches/device-wayne/0001-use-python-extraction.patch"


def documents():
    result = json.loads(EVIDENCE.read_text())["documents"]
    for doc in result:
        assert hashlib.sha256(doc["text"].encode()).hexdigest() == doc["sha256"]
        assert doc["url"] == (doc["repository"].replace(
            "https://github.com/", "https://raw.githubusercontent.com/")
            + "/" + doc["commit"] + "/" + doc["file"])
    return result


@pytest.mark.parametrize("mode", ["extract", "setup"])
def test_wayne_shell_delegates_to_python_from_common_directory(tmp_path, mode):
    assert PATCH.is_file(), "The A15 shell-to-Python delegation patch must exist"
    wayne = tmp_path / "device/xiaomi/wayne"
    common = wayne.parent / "wayne-common"
    wayne.mkdir(parents=True)
    common.mkdir()
    for doc in documents():
        if doc["file"].endswith(".sh"):
            (wayne / doc["file"]).write_text(doc["text"])
    apply = subprocess.run(["git", "apply", str(PATCH)], cwd=wayne,
                           capture_output=True, text=True)
    assert apply.returncode == 0, apply.stderr
    # Synthetic argv recorder: no extract_utils, real blobs, ADB or USB involved.
    (common / "extract-files.py").write_text(
        "import json, os, sys\n"
        "print(json.dumps(dict(argv=sys.argv[1:], cwd=os.getcwd(), "
        "pythonpath=os.environ.get('PYTHONPATH'))))\n")
    offline = tmp_path / "offline source"
    offline.mkdir()
    script = "extract-files.sh" if mode == "extract" else "setup-makefiles.sh"
    args = [str(offline), "--section", "synthetic"] if mode == "extract" else []
    result = subprocess.run(["bash", str(wayne / script), *args], cwd=tmp_path,
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["cwd"] == str(common)
    assert report["pythonpath"] == "../../../tools/extract-utils"
    assert report["argv"] == (args if mode == "extract" else ["--regenerate_makefiles"])


def test_delegation_fix_does_not_clear_unreviewed_tool_closure():
    audit = runpy.run_path(str(ROOT / "scripts/audit_vendor_plan"))["audit"]
    report = audit(ROOT / "bsp/source-inputs.lock.json")
    assert report["lock_valid"] is True
    assert report["ready"] is False
    blockers = {item["id"]: item["detail"] for item in report["blockers"]}
    assert {"extraction-helper", "vendor-tuple", "kernel-abi", "firmware-tuple"} <= blockers.keys()
    assert "tools/extract-utils" in blockers["extraction-helper"]


def test_config_manifest_and_probe_bind_android15_capable_helper():
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    source = next(s for s in lock["sources"] if s["role"] == "droid_configs")
    assert source["commit"] == CONFIG_COMMIT
    doc = next(d for d in documents() if d["file"] == "droid-configs.inc")
    probe = next(p for p in lock["probes"] if p["role"] == "droid_configs")
    assert probe["url"] == doc["url"]
    assert probe["sha256"] == doc["sha256"]
    project = ET.parse(ROOT / "manifests/wayne.xml").find(
        "project[@path='hybris/droid-configs/droid-configs-device']")
    assert project.get("revision") == CONFIG_COMMIT


@pytest.mark.parametrize("major", [8, 9, 10, 11, 13, 14, 15, 16, 7, 12, 99])
def test_pinned_config_helper_guard_fails_closed(major):
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    probe = next(p for p in lock["probes"] if p["role"] == "droid_configs")
    doc = next(d for d in documents() if d["url"] == probe["url"])
    guard = re.search(r"^case %\{android_version_major\} in .*esac$", doc["text"], re.M)
    assert guard is not None
    result = subprocess.run(["sh", "-c", guard.group().replace(
        "%{android_version_major}", str(major))], capture_output=True, text=True)
    assert result.returncode == (0 if major in {8, 9, 10, 11, 13, 14, 15, 16} else 1)
    if result.returncode:
        assert "unsupported android_version_major" in result.stdout
