"""Source packaging checks only; no RPM build or handset qualification."""
from pathlib import Path
import re
import json
import os
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "droid-config-wayne"
SPEC = CONFIG / "rpm/droid-config-wayne.spec"


def test_config_selects_android13_before_shared_helper():
    spec = SPEC.read_text()
    assert re.findall(r"^%define android_version_major (\d+)$", spec, re.M) == ["13"]
    assert spec.index("%define android_version_major 13") < spec.index(
        "%include droid-configs-device/droid-configs.inc")
    assert "%define rpm_device wayne" in spec
    assert "%define rpm_vendor xiaomi" in spec
    version = (ROOT / "droid-hal-version-wayne/rpm/droid-hal-version-wayne.spec").read_text()
    assert "%define rpm_device wayne" in version
    assert "%define rpm_vendor xiaomi" in version


def active_entries(name):
    return [line.strip() for line in (CONFIG / name).read_text().splitlines()
            if line.strip() and not line.lstrip().startswith("#")]


def test_task_profile_payload_is_mandatory_and_owned_once():
    # The shared helper scans sparse, removes packaged-in-main-spec entries,
    # then appends extra-files. This keeps the generated copy mandatory even
    # if the pre-packaging stager was skipped, without duplicate ownership.
    assert active_entries("extra-files.files") == ["/etc/task_profiles.json"]
    assert active_entries("packaged-in-main-spec.files") == ["/etc/task_profiles.json"]
    link = CONFIG / "sparse/etc/task_profiles"
    assert link.is_symlink()
    assert os.readlink(link) == "/system/etc/task_profiles"
    assert not (CONFIG / "sparse/etc/task_profiles.json").exists()
    assert "/sparse/etc/task_profiles.json" in (CONFIG / ".gitignore").read_text().splitlines()


@pytest.mark.parametrize("missing", [None, "json", "directory"])
def test_task_profile_staging_uses_only_explicit_offline_system_tree(tmp_path, missing):
    config = tmp_path / "config"
    shutil.copytree(CONFIG, config, symlinks=True)
    system = tmp_path / "offline-system"
    (system / "etc/task_profiles").mkdir(parents=True)
    # Deliberately synthetic bytes, never a device profile or approved input.
    payload = b'{"SyntheticPackagingFixture": true}\n'
    source = system / "etc/task_profiles.json"
    source.write_bytes(payload)
    if missing == "json":
        source.unlink()
    elif missing == "directory":
        (system / "etc/task_profiles").rmdir()
    result = subprocess.run(["sh", str(config / "rpm/stage-task-profiles.sh"), str(system)],
                            capture_output=True, text=True, cwd=tmp_path)
    destination = config / "sparse/etc/task_profiles.json"
    if missing:
        assert result.returncode != 0
        assert "Missing Android input:" in result.stderr
        assert not destination.exists()
    else:
        assert result.returncode == 0, result.stderr
        assert destination.is_file() and not destination.is_symlink()
        assert destination.read_bytes() == source.read_bytes() == payload
        assert destination.stat().st_mode & 0o777 == 0o644
        assert os.readlink(config / "sparse/etc/task_profiles") == "/system/etc/task_profiles"
        # Repeat staging is deterministic and writes no runtime/post script.
        repeat = subprocess.run(["sh", str(config / "rpm/stage-task-profiles.sh"), str(system)],
                                capture_output=True, text=True, cwd=tmp_path)
        assert repeat.returncode == 0, repeat.stderr
        assert destination.read_bytes() == payload


def test_task_profile_stager_has_no_implicit_host_system_source(tmp_path):
    result = subprocess.run(["sh", str(CONFIG / "rpm/stage-task-profiles.sh")],
                            capture_output=True, text=True, cwd=tmp_path)
    assert result.returncode != 0
    assert "Usage:" in result.stderr


@pytest.mark.parametrize("unsafe", ["relative", "host-root", "destination-link", "wrong-link"])
def test_task_profile_staging_refuses_unsafe_paths(tmp_path, unsafe):
    config = tmp_path / "config"
    shutil.copytree(CONFIG, config, symlinks=True)
    system = tmp_path / "offline-system"
    (system / "etc/task_profiles").mkdir(parents=True)
    (system / "etc/task_profiles.json").write_bytes(b"synthetic-profile\n")
    sentinel = tmp_path / "must-not-change"
    sentinel.write_bytes(b"sentinel\n")
    argument = str(system)
    if unsafe == "relative":
        argument = "offline-system"
    elif unsafe == "host-root":
        argument = "/"
    elif unsafe == "destination-link":
        (config / "sparse/etc/task_profiles.json").symlink_to(sentinel)
    else:
        link = config / "sparse/etc/task_profiles"
        link.unlink()
        link.symlink_to(sentinel)
    result = subprocess.run(["sh", str(config / "rpm/stage-task-profiles.sh"), argument],
                            capture_output=True, text=True, cwd=tmp_path)
    assert result.returncode != 0
    assert sentinel.read_bytes() == b"sentinel\n"


def test_config_work_does_not_relabel_the_retired_android10_donor():
    from android_base_fixtures import retired_android10_lock

    retired = retired_android10_lock()
    assert retired["lane"]["android_version"] == "10"
    assert retired["lane"]["hybris_branch"] == "hybris-17.1"
    assert retired["lane"]["kernel_version"] == "4.4.247"
    assert retired["status"] == "reference-only"
    assert retired["qualified_for_wayne"] is False
    historical = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())["historical_base_evidence"]
    assert historical["commit"] == "f2ffbb25b3669c957848405688f614a5298f940c"
    donor_spec = (ROOT / "droid-hal-wayne/droid-hal-wayne.spec").read_text()
    assert re.findall(r"^%define android_version_major (\d+)$", donor_spec, re.M) == ["10"]


def test_config_prerequisites_leave_every_readiness_gate_closed():
    paths = sorted(ROOT.glob("**/*.lock.json"))
    assert ROOT / "bsp/source-inputs.lock.json" in paths
    assert ROOT / "rootfs/rootfs.lock.json" in paths
    before = {path: path.read_bytes() for path in paths}
    source = json.loads(before[ROOT / "bsp/source-inputs.lock.json"])
    assert source["qualified_for_wayne"] is False
    rootfs = json.loads(before[ROOT / "rootfs/rootfs.lock.json"])
    assert rootfs["status"] == "blocked-unresolved-inputs"
    assert rootfs["sdk"]["sha256"] is None
    assert all(value is None for value in rootfs["tuple"].values())
    commands = [
        (["scripts/audit_hal_sources"], 2),
        (["scripts/audit_vendor_plan", "--lock", "bsp/source-inputs.lock.json"], 2),
        (["scripts/build_sailfish_rootfs", "--dry-run"], 0),
    ]
    for arguments, expected in commands:
        result = subprocess.run([sys.executable, *arguments], cwd=ROOT,
                                capture_output=True, text=True)
        assert result.returncode == expected, result.stderr
        report = json.loads(result.stdout)
        assert report["ready"] is False
        if arguments[0].startswith("scripts/audit_"):
            assert report["lock_valid"] is True
            assert report["network"] == "none"
    assert {path: path.read_bytes() for path in paths} == before


def test_build_prerequisites_are_documented_not_claimed_complete():
    note = (ROOT / "docs/wayne-android13-config.md").read_text()
    assert "libui_compat_layer" in note
    assert "HABUILD" in note
    assert "not executed" in note
    assert "stage-task-profiles.sh" in note
    assert "hybris-20 WIP" in note
    assert "c8280ec75ca7e2fe412918089be066555f87fb4c" in note
    assert "8|9|10" in note
    assert "ready=false" in note
