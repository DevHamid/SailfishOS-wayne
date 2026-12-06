#!/bin/sh
# Lab-only configfs ACM gadget; never unbind another gadget or export storage.
set -eu
G=/sys/kernel/config/usb_gadget/wayne-bringup
[ -d /sys/kernel/config ] || exit 1
if ! mountpoint -q /sys/kernel/config; then
    mount -t configfs configfs /sys/kernel/config
fi
# Leave an already-configured, bound instance untouched across switch_root.
if [ -f "$G/UDC" ] && [ -n "$(cat "$G/UDC")" ]; then
    echo 'wayne USB: existing ACM gadget retained'
    exit 0
fi
set -- /sys/class/udc/*
if [ "$#" -ne 1 ] || [ ! -d "$1" ]; then echo 'wayne USB: need exactly one UDC' >&2; exit 1; fi
UDC=${1##*/}
case "$UDC" in *a800000*) ;; *) echo "wayne USB: unexpected UDC $UDC" >&2; exit 1 ;; esac
for gadget in /sys/kernel/config/usb_gadget/*; do
    [ -f "$gadget/UDC" ] || continue
    [ -z "$(cat "$gadget/UDC")" ] || { echo "wayne USB: UDC owned by $gadget" >&2; exit 1; }
done
mkdir -p "$G"
# Linux Foundation composite example IDs: PRIVATE LAB ONLY, not a shipping VID.
printf '0x1d6b' > "$G/idVendor"
printf '0x0104' > "$G/idProduct"
mkdir -p "$G/strings/0x409" "$G/configs/c.1/strings/0x409"
printf 'wayne-lab' > "$G/strings/0x409/serialnumber"
printf 'wayne bring-up' > "$G/strings/0x409/manufacturer"
printf 'Authenticated serial rescue' > "$G/strings/0x409/product"
printf 'ACM only; no block exports' > "$G/configs/c.1/strings/0x409/configuration"
mkdir -p "$G/functions/acm.usb0"
[ -L "$G/configs/c.1/acm.usb0" ] || ln -s "$G/functions/acm.usb0" "$G/configs/c.1/acm.usb0"
printf '%s' "$UDC" > "$G/UDC"
echo "wayne USB: ACM bound to $UDC; PC should enumerate ttyACM*"
