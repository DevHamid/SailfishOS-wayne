#!/bin/sh
# Pure, side-effect-free policy shared by early init and host-side tests.
# Arguments: captured Android fstab, getprop, captured blkid, live raw blkid.
# Never source an Android property file or evaluate a kernel command line.
sfos_data_policy() {
    for evidence in "$@"; do
        [ -s "$evidence" ] || { echo "unknown: missing evidence $evidence" >&2; return 1; }
    done
    policy=$(awk '
        /^[[:space:]]*#/ || NF == 0 { next }
        $2 == "/data" {
            seen++
            if ($1 !~ /^\/dev\/(block\/)?mmcblk0p64$/ &&
                $1 !~ /^\/dev\/block\/(bootdevice\/|platform\/[^[:space:]]*c0c4000.sdhci\/|)by-name\/userdata$/) bad=1
            if (NF != 5 || ($3 != "ext4" && $3 != "f2fs")) bad=1
            n=split($5, flags, ",")
            for (i=1;i<=n;i++) {
                if (flags[i] ~ /^(fileencryption|forcefdeorfbe)(=|$)/) fbe=1
                if (flags[i] ~ /^forceencrypt(=|$)/) fde=1
                if (flags[i] ~ /^(metadata_encryption|keydirectory)(=|$)/) metadata=1
            }
        }
        END {
            if (metadata) print "encrypted-metadata"
            else if (fbe) print "encrypted-fbe"
            else if (fde) print "encrypted-fde"
            else if (!seen || bad) print "unknown"
            else print "candidate"
        }' "$1") || return 1
    [ "$policy" = candidate ] || { echo "$policy: Android /data fstab policy" >&2; return 1; }
    state=$(sfos_prop_value "$2" ro.crypto.state)
    [ "$state" = unencrypted ] || { echo "encrypted-or-unknown: ro.crypto.state=$state" >&2; return 1; }
    crypto_type=$(sfos_prop_value "$2" ro.crypto.type)
    [ -z "$crypto_type" ] || { echo "encrypted-or-unknown: ro.crypto.type=$crypto_type" >&2; return 1; }
    old_uuid=$(sfos_blkid_uuid "$3")
    new_uuid=$(sfos_blkid_uuid "$4")
    if [ -z "$old_uuid" ] || [ "$old_uuid" != "$new_uuid" ]; then
        echo 'unknown: userdata UUID absent or changed since Android capture' >&2; return 1
    fi
    printf 'unencrypted\n'
}

# Extract a single getprop-style value from a captured Android properties snapshot.
# Expected line shape: "[<name>]: [<value>]". Deliberately POSIX-portable awk using only
# index/substr (NO "\[" escapes, NO -F alternation) so it behaves identically on gawk, the
# runner's mawk and busybox awk. A missing OR duplicated property yields "unknown" (not
# empty) so every caller fails closed.
sfos_prop_value() {
    awk -v key="$2" '
        index($0, "[" key "]:") == 1 {
            count++
            i = index($0, "]: [")
            if (i > 0) {
                v = substr($0, i + 4)
                sub(/[ \t]+$/, "", v)
                n = length(v)
                if (n > 0 && substr(v, n, 1) == "]") v = substr(v, 1, n - 1)
            } else v = ""
            val = v
        }
        END { if (count == 1) print val; else print "unknown" }
    ' "$1"
}

sfos_blkid_uuid() {
    awk '{ for (i=1;i<=NF;i++) if ($i ~ /^UUID="[A-Za-z0-9-]+"$/) {
        uuid=$i; sub(/^UUID="/, "", uuid); sub(/"$/, "", uuid); n++
    }} END { if (n==1) print uuid }' "$1"
}
