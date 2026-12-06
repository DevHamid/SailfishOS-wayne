"""Offline consistency checks for separately scoped A13 candidate evidence.

These tests do not qualify ELF execution, the installed vendor, or the BSP.
"""
import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
VENDOR = "ee06a2e37993065cda8e2b465ffb718d78affe7f"
DEVICE = "b55f09667e1f5682faaabf7afca8cd076007a0df"
APPENDIX_BASELINE = "f1a06cc65fffa2148d83b7de98644470b872427520df7560f4b83351b53c5d94"


def test_a13_probes_are_append_only_and_separate_from_selected_a15_lane():
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())
    evidence = lock.pop("vendor_a13_evidence", None)
    assert evidence is not None, "Missing immutable A13 candidate probe appendix"
    # Freeze the append-only appendix, not unrelated selected-source decisions.
    canonical = json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode()
    assert hashlib.sha256(canonical).hexdigest() == APPENDIX_BASELINE
    assert evidence["ready"] is False
    assert evidence["qualified_for_wayne"] is False
    assert evidence["status"] == "candidate-evidence-only"
    assert evidence["sources"]["vendor"]["commit"] == VENDOR
    assert evidence["sources"]["device"]["commit"] == DEVICE
    probes = evidence["probes"]
    assert len({p["cache_path"] for p in probes}) == len(probes)
    for probe in probes:
        source = evidence["sources"][probe["role"]]
        assert re.fullmatch(r"[0-9a-f]{40}", source["commit"])
        prefix = source["repository"].replace("https://github.com/", "https://raw.githubusercontent.com/")
        assert probe["url"] == prefix + "/" + source["commit"] + "/" + probe["file"]
        assert re.fullmatch(r"[0-9a-f]{64}", probe["sha256"])
        assert re.fullmatch(r"[0-9a-f]{40}", probe["git_blob"])
        assert probe["size"] > 0
        for name in ("file", "cache_path"):
            assert not probe[name].startswith("/")
            assert not set(probe[name].split("/")) & {"", ".", ".."}
    blobs = [p for p in probes if p["kind"] == "elf-blob"]
    assert 1 <= len(blobs) <= 25
    assert {p["hardware_role"] for p in blobs} == {
        "graphics", "camera", "audio", "sensors", "fingerprint", "IR", "radio"}


def test_a13_report_binds_real_source_snapshots_and_bounded_elf_observations():
    lock = json.loads((ROOT / "bsp/source-inputs.lock.json").read_text())["vendor_a13_evidence"]
    report_path = ROOT / "bsp/vendor-provenance-a13.md"
    assert report_path.exists(), "Missing A13 provenance report"
    report = report_path.read_text()
    sources_path = ROOT / "bsp/evidence/vendor-a13-sources.json"
    elf_path = ROOT / "bsp/evidence/vendor-a13-elf.json"
    assert sources_path.exists() and elf_path.exists(), "Missing offline evidence observations"
    snapshots = json.loads(sources_path.read_text())
    observations = json.loads(elf_path.read_text())
    text_probes = {(p["role"], p["file"]): p for p in lock["probes"] if p["kind"] == "source-text"}
    assert len(text_probes) == len(snapshots["documents"])
    for doc in snapshots["documents"]:
        probe = text_probes[doc["role"], doc["file"]]
        data = doc["text"].encode()
        assert len(data) == probe["size"]
        assert hashlib.sha256(data).hexdigest() == probe["sha256"]
        assert hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == probe["git_blob"]
    blobs = {p["file"]: p for p in lock["probes"] if p["kind"] == "elf-blob"}
    rows = observations["blobs"]
    assert len(rows) == len(blobs) == 20
    assert observations["bytes_fetched"] == sum(p["size"] for p in blobs.values()) == 46851828
    tree = {e["path"]: e for e in snapshots["vendor_tree"]["tree"] if e["type"] == "blob"}
    assert snapshots["vendor_tree"]["truncated"] is False
    for row in rows:
        probe = blobs[row["file"]]
        assert row["sha256"] == probe["sha256"]
        assert tree[row["file"]]["sha"] == probe["git_blob"]
        assert tree[row["file"]]["size"] == probe["size"]
        assert row["needed"] == re.findall(r"\(NEEDED\).*?\[(.*?)\]", row["readelf_output"])
        assert row["symbol_versions"] == sorted(set(re.findall(r"Name: ([A-Za-z0-9_.]+)", row["readelf_output"])))
        note = re.search(r"Android\s+0x00000004.*?description data: ([0-9a-f ]+)", row["readelf_output"], re.S)
        api = int.from_bytes(bytes.fromhex(note.group(1).strip()), "little") if note else None
        assert api == row["android_note_api"]
        assert row["url"] == probe["url"]
        assert row["file"] in report and row["sha256"] in report and row["url"] in report
    assert {row["android_note_api"] for row in rows} == {None, 28, 29, 30, 31}
    assert all(row["android_note_api"] != 33 for row in rows)
    assert report.count("| [bytes](https://raw.githubusercontent.com/") == len(rows)
    assert "## What remains unqualified" in report
    assert "not proven compatible with hybris-20.0" in report
    assert "non-dynamic" in report
