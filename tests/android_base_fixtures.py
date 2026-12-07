"""Retired A10 donor reference fixture (Mi A2 archaeology evidence).

Builds a self-consistent Android 10 / hybris-17.1 donor lock from the current
lock's preserved ``historical_base_evidence``. Never use this projection for
builds: it is reference material proving the donor lane validates as history,
not the selected wayne A15 lane.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD_BASE = "f2ffbb25b3669c957848405688f614a5298f940c"


def retired_android10_lock():
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    overlay = lock["historical_android10_overlay"]
    by_role = {s["role"]: s for s in overlay["sources"]}
    lock["sources"] = [by_role.get(s["role"], s) for s in lock["sources"]]
    lock["probes"] = ([p for p in lock["probes"] if p["role"] not in by_role]
                      + overlay["probes"])
    retired = lock["historical_android13_selection"]
    lock["lane"] = dict(retired["lane"])
    kernel = next(s for s in lock["sources"] if s["role"] == "kernel")
    kernel.clear()
    kernel.update(next(s for s in retired["sources"] if s["role"] == "kernel"))
    lock["probes"] = ([p for p in lock["probes"] if p["role"] != "kernel"]
                      + [p for p in retired["probes"] if p["role"] == "kernel"])
    lock["lane"]["android_version"] = "10"
    lock["lane"]["hybris_branch"] = "hybris-17.1"
    base = next(s for s in lock["sources"] if s["role"] == "base_manifest")
    base.update(commit=OLD_BASE, observed_branch="hybris-17.1")
    historical = lock.get("historical_base_evidence", {}).get("probes", [])
    current = [p for p in lock["probes"] if p["role"] != "base_manifest"]
    lock["probes"] = [p for p in historical if p["role"] == "base_manifest"] + current
    lock.pop("historical_base_evidence", None)
    return lock


def stage_retired_lock(tmp_path):
    path = tmp_path / "retired-android10.lock.json"
    path.write_text(json.dumps(retired_android10_lock()))
    return path
