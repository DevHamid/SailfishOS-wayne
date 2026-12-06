#!/bin/sh
# Invoked by early PID 1 or the static post-switch_root handoff helper.
# No telnet, adb root, getty -n, login -f, or empty-password fallback.
if [ -x /usr/libexec/wayne/busybox ]; then
    BB=/usr/libexec/wayne/busybox
    USB=/usr/libexec/wayne-usb-serial.sh
    LOGIN=/usr/libexec/wayne-login
else
    BB=/bin/busybox
    USB=/etc/wayne/usb-serial.sh
    LOGIN=/bin/login
fi
export PATH=/bin:/sbin:/usr/bin:/usr/sbin
printf '\nsfos-wayne: BOOT STOPPED. Authenticated USB serial rescue only.\n'
"$BB" sh "$USB" || printf 'sfos-wayne: USB setup failed; use console/pstore and hardware recovery.\n'
# Always keep PID 1 alive and reap getty/login children, including failed logins.
while :; do
    if [ ! -c /dev/ttyGS0 ]; then
        "$BB" sh "$USB" || :
        "$BB" mdev -s || :
    fi
    if [ -c /dev/ttyGS0 ]; then
        "$BB" getty -L -l "$LOGIN" ttyGS0 115200 vt100 &
        child=$!
        wait "$child" || :
    fi
    "$BB" sleep 2
done
