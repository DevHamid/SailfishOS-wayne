"""Retired A10 reference fixture for the unchanged A10-only audit contract.

Never use this projection for builds: the selected A13 lock is deliberately
rejected until a separately reviewed audit/schema and full BSP migration.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD_BASE = "f2ffbb25b3669c957848405688f614a5298f940c"


def retired_android10_lock():
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    lock["lane"]["android_version"] = "10"
    lock["lane"]["hybris_branch"] = "hybris-17.1"
    base = next(s for s in lock["sources"] if s["role"] == "base_manifest")
    base.update(commit=OLD_BASE, observed_branch="hybris-17.1")
    lock["probes"] = [p for p in lock["probes"]
                      if not p["cache_path"].startswith("android13/")]
    return lock


def stage_retired_lock(tmp_path):
    path = tmp_path / "retired-android10.lock.json"
    path.write_text(json.dumps(retired_android10_lock()))
    return path
