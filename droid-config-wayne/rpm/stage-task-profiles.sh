#!/bin/sh
# Pre-package source staging only; never read the host /system or write /etc.
set -eu

fail() {
    printf '%s\n' "$*" >&2
    exit 1
}

[ "$#" -eq 1 ] || fail "Usage: sh $0 /absolute/path/to/reviewed/android-system-tree"
case "$1" in
    /*) system_tree=$1 ;;
    *) fail "Android system tree must be an explicit absolute path" ;;
esac
[ "$system_tree" != / ] || fail "Refusing the host root as Android input"
source_json=$system_tree/etc/task_profiles.json
[ -f "$source_json" ] || fail "Missing Android input: $source_json"
[ -d "$system_tree/etc/task_profiles" ] || fail "Missing Android input: $system_tree/etc/task_profiles"

config_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
destination=$config_dir/sparse/etc/task_profiles.json
link=$config_dir/sparse/etc/task_profiles
# The tracked sparse symlink is owned automatically by the common RPM helper.
[ -L "$link" ] || fail "Missing packaged task_profiles symlink: $link"
[ "$(readlink "$link")" = /system/etc/task_profiles ] || fail "Unexpected task_profiles link target"
[ ! -L "$destination" ] || fail "Refusing a symlink destination: $destination"
[ ! -e "$destination" ] || [ -f "$destination" ] || fail "Destination is not a regular file"

# Atomic replacement preserves the exact supplied bytes; input provenance and
# Android/vendor compatibility remain the caller's separate qualification gate.
temporary=$(mktemp "$config_dir/sparse/etc/.task_profiles.json.XXXXXX")
trap 'rm -f -- "$temporary"' EXIT HUP INT TERM
cp -- "$source_json" "$temporary"
chmod 0644 "$temporary"
mv -f -- "$temporary" "$destination"
printf '%s\n' "Staged $destination (source packaging only; not runtime verification)"
