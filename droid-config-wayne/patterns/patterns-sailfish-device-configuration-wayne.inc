%package -n patterns-sailfish-device-configuration-wayne
Summary: Jolla Configuration wayne (Xiaomi Mi 6X)
Requires: patterns-sailfish-device-configuration-common-wayne
Requires: patterns-sailfish-device-adaptation-wayne
# wayne has a cellular modem (pocket-modem finish line) -> keep cellular apps:
Requires: patterns-sailfish-cellular-apps

# Early stages of porting benefit from these:
Requires: patterns-sailfish-rnd
Requires: jolla-developer-mode
Requires: strace
Requires: gdb
Requires: gdb-gdbserver
Requires: vim-enhanced
Requires: less
Requires: valgrind
Requires: lipstick-qt5-tools
Requires: libhybris-tests
Requires: busybox-static
Requires: openssh-server
Requires: zypper

# busybox pidof/bash break login profile; use real tools:
Requires: gnu-bash
Requires: psmisc-tools

Requires: sailfish-content-graphics-z%{icon_res}

# Adapted from patterns-sailfish-device-configuration-jasmine_sprout.inc@hybris-17.1.
# The developer/bring-up tooling (strace, gdb, openssh-server, libhybris-tests) is kept ON
# deliberately — early wayne bring-up needs USB SSH + libhybris tests to debug on device.
