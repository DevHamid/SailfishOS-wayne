"""Foundation CI qualifies tooling only, never Wayne adaptation readiness."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
IMAGE = ("coderus/sailfishos-platform-sdk:5.2.0.15@sha256:"
         "e7c4379393b17ee63d7f7443ce9930c315a61fdb2e732016346ccbe8c934435e")


def test_foundation_smoke_is_manual_bounded_and_tooling_only():
    path = ROOT / ".github/workflows/foundation-smoke.yml"
    assert path.is_file()
    text = path.read_text()
    # BaseLoader preserves GitHub's YAML 'on' instead of YAML 1.1's True.
    workflow = yaml.load(text, Loader=yaml.BaseLoader)
    assert set(workflow["on"]) == {"workflow_dispatch"}
    assert workflow["permissions"] == {"contents": "read"}
    job = workflow["jobs"]["foundation"]
    assert job["runs-on"] == "ubuntu-latest"
    assert int(job["timeout-minutes"]) == 40
    assert IMAGE in text
    assert "repo sync" not in text
    assert "sailfishos/sdk-build" not in text
    assert "NOT a wayne hybris-hal build" in text
    assert "4a43daf7abbd3913efb45b8b8772f8549d074f25" in text
    assert "repo init" in text and "repo manifest -o" in text
    assert ".repo/local_manifests/wayne.xml" in text
    assert "mb2 -t SailfishOS-5.2.0.15-aarch64 build" in text
    for step in job["steps"]:
        if "run" in step:
            assert "set -euo pipefail" in step["run"]
    uploads = [s for s in job["steps"] if s.get("uses") == "actions/upload-artifact@v4"]
    assert len(uploads) == 2
    assert all(s["with"]["if-no-files-found"] == "error" for s in uploads)
