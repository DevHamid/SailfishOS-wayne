"""Pinned manifest declarations, not a sync/build/ABI qualification."""
import json
import pathlib
import re
import xml.etree.ElementTree as ET

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_candidate_manifest_binds_every_declared_source_and_packaging_link():
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    manifest = ET.parse(ROOT / "manifests/wayne.xml").getroot()
    projects = {p.get("path"): p for p in manifest if p.tag in ("project", "extend-project")}
    for source in lock["sources"]:
        path = source["android_path"]
        if path is None:
            continue
        assert path in projects, source["role"]
        project = projects[path]
        assert project.get("name") == source["repository"].removeprefix("https://github.com/")
        assert project.get("revision") == source["commit"]
        assert re.fullmatch("[0-9a-f]{40}", project.get("revision", ""))
    assert {"hybris_patches", "hybris_boot", "droidmedia", "libhybris", "packaging", "sepolicy_legacy_um"} <= {s["role"] for s in lock["sources"]}
    assert "rpm" not in projects
    packaging = next(s for s in lock["sources"] if s["role"] == "packaging")
    links = {(p.get("src"), p.get("dest")) for p in projects[packaging["android_path"]].findall("linkfile")}
    assert ("droid-hal-wayne/droid-hal-wayne.spec", "rpm/droid-hal-wayne.spec") in links
    for directory in ("rpm", "sparse", "patterns", "installroot"):
        assert (f"droid-config-wayne/{directory}", f"hybris/droid-configs/{directory}") in links
    assert not any("droid-hal-version-wayne.spec" in (dest or "") for _, dest in links)
    assert lock["qualified_for_wayne"] is False


def test_every_source_requires_a_content_probe():
    import runpy
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    lock["probes"] = [p for p in lock["probes"] if p["role"] != "hybris_patches"]
    assert runpy.run_path(str(ROOT / "scripts/audit_hal_sources"))["validate_lock"](lock)


def test_shared_project_cannot_substitute_another_immutable_commit(tmp_path):
    import runpy
    import shutil
    for directory in ("device", "manifests", "droid-hal-wayne", "droid-config-wayne"):
        shutil.copytree(ROOT / directory, tmp_path / directory)
    path = tmp_path / "manifests/wayne.xml"
    tree = ET.parse(path)
    project = tree.find("extend-project[@path='hybris/hybris-boot']")
    assert project is not None
    project.set("revision", "a" * 40)
    tree.write(path)
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    findings = runpy.run_path(str(ROOT / "scripts/audit_hal_sources"))["inspect_tree"](tmp_path, lock)
    assert "manifest-source" in {f["id"] for f in findings}


def test_libhybris_gitlink_must_equal_the_pinned_child_source():
    import runpy
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    lock["submodules"][0]["gitlink"] = "a" * 40
    assert runpy.run_path(str(ROOT / "scripts/audit_hal_sources"))["validate_lock"](lock)


@pytest.mark.parametrize("role", ["dhd", "droid_configs", "droid_hal_version", "packaging"])
def test_helper_and_packaging_destinations_cannot_drift(role):
    import runpy
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    next(s for s in lock["sources"] if s["role"] == role)["android_path"] = "wrong/location"
    assert runpy.run_path(str(ROOT / "scripts/audit_hal_sources"))["validate_lock"](lock)


@pytest.mark.parametrize("mutation,expected", [
    ("remote", "manifest-remote"),
    ("submodule", "manifest-submodule"),
    ("duplicate", "manifest-duplicate"),
])
def test_manifest_transport_recursion_and_unique_paths_fail_closed(tmp_path, mutation, expected):
    import runpy
    import shutil
    for directory in ("device", "manifests", "droid-hal-wayne", "droid-config-wayne"):
        shutil.copytree(ROOT / directory, tmp_path / directory)
    path = tmp_path / "manifests/wayne.xml"
    tree = ET.parse(path)
    manifest = tree.getroot()
    if mutation == "remote":
        remote = manifest.find("remote")
        assert remote is not None
        remote.set("fetch", "https://example.invalid/")
    elif mutation == "submodule":
        project = manifest.find("project[@path='external/libhybris']")
        assert project is not None
        project.set("sync-s", "false")
    else:
        import copy
        project = manifest.find("project")
        assert project is not None
        manifest.append(copy.deepcopy(project))
    tree.write(path)
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    findings = runpy.run_path(str(ROOT / "scripts/audit_hal_sources"))["inspect_tree"](tmp_path, lock)
    assert expected in {f["id"] for f in findings}


def test_verified_selected_product_replaces_local_scaffold_source_checks(tmp_path):
    """Synthetic parser bytes test selection only, not upstream qualification."""
    import hashlib
    import runpy
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    fixtures = {
        "BoardConfig.mk": "include device/xiaomi/wayne-common/BoardConfigCommon.mk\n",
        "device.mk": "$(call inherit-product, device/xiaomi/wayne-common/wayne.mk)\n",
        "lineage_wayne.mk": "$(call inherit-product, device/xiaomi/wayne/device.mk)\n",
        "rootdir/etc/fstab.qcom": "/dev/block/by-name/userdata /data ext4 nosuid wait,fileencryption=ice\n",
    }
    lock["probes"] = []
    for file, text in fixtures.items():
        path = tmp_path / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        lock["probes"].append({"role": "device_wayne", "file": file,
                               "cache_path": file, "sha256": hashlib.sha256(text.encode()).hexdigest()})
    inspect = runpy.run_path(str(ROOT / "scripts/audit_hal_sources"))["inspect_tree"]
    findings = inspect(ROOT, lock, source_cache=tmp_path)
    assert not {"board-inheritance", "product-base", "android-fstab"} & {f["id"] for f in findings}
    fstab = tmp_path / "rootdir/etc/fstab.qcom"
    fstab.write_text(fstab.read_text().replace("wait,fileencryption", "wait,slotselect,fileencryption"))
    next(p for p in lock["probes"] if p["file"] == "rootdir/etc/fstab.qcom")["sha256"] = hashlib.sha256(fstab.read_bytes()).hexdigest()
    findings = inspect(ROOT, lock, source_cache=tmp_path)
    assert "a-only" in {f["id"] for f in findings}
    (tmp_path / "BoardConfig.mk").write_text("changed after probe capture")
    findings = inspect(ROOT, lock, source_cache=tmp_path)
    assert {"board-inheritance", "product-base", "android-fstab"} <= {f["id"] for f in findings}
