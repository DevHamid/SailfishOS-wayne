#!/usr/bin/env bash
# Called ONLY inside the workflow's private mount+network namespaces.
set -euo pipefail
sdk=${1:?SDK root required}
[[ ${GITHUB_ACTIONS:-} == true && $EUID == 0 ]]
[[ "$sdk" == "$RUNNER_TEMP"/sailfishos/sdks/sfossdk ]]
[[ -f "$sdk/probe/sdk_probe.py" && -f "$sdk/probe/hello-aarch64" ]]
mkdir -p "$sdk/proc" "$sdk/dev"
mount -t proc proc "$sdk/proc"
# Minimal device files; do not expose host disks, home or a checkout to the SDK.
for device in null zero random urandom; do
    touch "$sdk/dev/$device"
    mount --bind "/dev/$device" "$sdk/dev/$device"
done
# No sdk-chroot helper invocation: deliberately no broad /parentroot/home binds.
# This is an engine-tool check, not SDK target setup or a MIC image build.
chroot "$sdk" /usr/bin/env -i GITHUB_ACTIONS=true HOME=/root \
    PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C \
    python3 /probe/sdk_probe.py runtime
