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
    state=$(awk -F '\]: \[|\]:? *$' '
        /^\[ro.crypto.state\]:/ { count++; state=$2 }
        END { if (count == 1) print state; else print "unknown" }' "$2")
    [ "$state" = unencrypted ] || { echo "encrypted-or-unknown: ro.crypto.state=$state" >&2; return 1; }
    crypto_type=$(awk -F '\]: \[|\]:? *$' '
        /^\[ro.crypto.type\]:/ { count++; type=$2 }
        END { if (count==1) print type; else print "unknown" }' "$2")
    [ -z "$crypto_type" ] || { echo "encrypted-or-unknown: ro.crypto.type=$crypto_type" >&2; return 1; }
    old_uuid=$(sfos_blkid_uuid "$3")
    new_uuid=$(sfos_blkid_uuid "$4")
    if [ -z "$old_uuid" ] || [ "$old_uuid" != "$new_uuid" ]; then
        echo 'unknown: userdata UUID absent or changed since Android capture' >&2; return 1
    fi
    printf 'unencrypted\n'
}

sfos_blkid_uuid() {
    awk '{ for (i=1;i<=NF;i++) if ($i ~ /^UUID="[A-Za-z0-9-]+"$/) {
        uuid=$i; sub(/^UUID="/, "", uuid); sub(/"$/, "", uuid); n++
    }} END { if (n==1) print uuid }' "$1"
}
