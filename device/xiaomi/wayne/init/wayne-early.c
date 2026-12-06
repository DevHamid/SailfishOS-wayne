/* SPDX-License-Identifier: MIT
 * Small static early-boot helper. No keys, decryption, repair or dm ioctls.
 */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/mount.h>
#include <sys/vfs.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
/* Kernel UAPI header LAST: it must not precede the libc headers above, or on some
 * glibc versions its macros expand to numeric constants inside <sys/mount.h>'s
 * mount-flag enum ("expected identifier before numeric constant"). Ordering all
 * libc headers before the kernel header keeps the host-test build portable. */
#include <linux/fs.h>
#ifndef FS_ENCRYPT_FL
#define FS_ENCRYPT_FL 0x00000800
#endif

/* Mount flags used by this helper. We deliberately do NOT use the MS_* names from
 * <sys/mount.h>: glibc declares an UNCONDITIONAL self-referential macro (e.g.
 * "#define MS_MOVE MS_MOVE") while gating the enum that gives it a numeric value
 * behind __USE_MISC. Depending on the toolchain/feature macros that value may be
 * absent even though "#ifdef MS_MOVE" is true, so "#ifndef MS_MOVE" cannot be used
 * to supply it (the macro already exists) and using MS_MOVE can be "undeclared".
 * These private constants hold the fixed Linux UAPI values
 * (include/uapi/linux/mount.h) that never change, so they compile identically on
 * the host test harness (any glibc/clang/gcc) and the aarch64 device build. */
#define WAYNE_MS_MOVE    8192
#define WAYNE_MS_REC     16384
#define WAYNE_MS_PRIVATE 262144
#define WAYNE_MS_BIND    4096

static int probe(const char *path) {
    int fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_DIRECTORY);
    long flags = 0;
    if (fd < 0) { perror(path); return 1; }
    if (ioctl(fd, FS_IOC_GETFLAGS, &flags) < 0) {
        fprintf(stderr, "encryption unknown: %s: %s\n", path, strerror(errno));
        close(fd); return 1;
    }
    close(fd);
    if (flags & FS_ENCRYPT_FL) {
        fprintf(stderr, "FBE policy detected at %s; no decryption available\n", path);
        return 1;
    }
    printf("no fscrypt inode flag: %s\n", path);
    return 0;
}

static int verify_init(void) {
    char *resolved = realpath("/sbin/init", NULL);
    unsigned char elf[20];
    int fd, ok;
    if (!resolved) { perror("/sbin/init"); return 1; }
    ok = !strcmp(resolved, "/usr/lib/systemd/systemd") || !strcmp(resolved, "/lib/systemd/systemd");
    if (!ok) fprintf(stderr, "init is not the real systemd: %s\n", resolved);
    free(resolved);
    if (!ok) return 1;
    fd = open("/sbin/init", O_RDONLY | O_CLOEXEC);
    if (fd < 0) { perror("open systemd"); return 1; }
    ok = read(fd, elf, sizeof(elf)) == sizeof(elf) &&
        !memcmp(elf, "\177ELF\002\001", 6) && elf[18] == 183 && elf[19] == 0 &&
        access("/sbin/init", X_OK) == 0;
    close(fd);
    if (!ok) fprintf(stderr, "systemd is not executable AArch64 ELF64 LE\n");
    return !ok;
}

static void note(const char *message) {
    fprintf(stderr, "sfos-wayne: %s\n", message);
    dprintf(3, "sfos-wayne: %s\n", message);
    dprintf(4, "<3>sfos-wayne: %s\n", message);
    dprintf(5, "sfos-wayne: %s\n", message);
}

static const char *live_mounts[] = {"sys", "proc", "data", "dev", "run"};
static unsigned moved_count;

static void early_rescue(void) {
    char source[64], target[16];
    /* glibc marks chdir warn_unused_result and the build uses -Werror, so check it.
       Returning to the initramfs root before rolling back live mounts is expected to
       succeed; if it does not, surface why the rollback may be partial rather than
       silently ignoring the result. Either way we continue into the rescue. */
    if (chdir("/") != 0) perror("chdir /");
    while (moved_count) {
        const char *dir = live_mounts[--moved_count];
        snprintf(source, sizeof(source), "/newroot/%s", dir);
        snprintf(target, sizeof(target), "/%s", dir);
        if (mount(source, target, NULL, WAYNE_MS_MOVE, NULL)) perror("restore mount");
    }
    note("native switch_root failed; rollback attempted, entering authenticated rescue");
    execl("/bin/busybox", "busybox", "sh", "/etc/wayne/rescue.sh", (char *)NULL);
    for (;;) { while (waitpid(-1, NULL, WNOHANG) > 0) {} sleep(1); }
}

static int switch_root_native(void) {
    struct stat old, new;
    struct statfs fs;
    if (stat("/", &old) || stat("/newroot", &new) || statfs("/", &fs)) return -1;
    /* Only an initramfs -> distinct mounted backing filesystem transition. */
    if ((unsigned long)fs.f_type != 0x858458f6UL && (unsigned long)fs.f_type != 0x01021994UL) {
        errno = EINVAL; return -1;
    }
    if (old.st_dev == new.st_dev || !S_ISDIR(new.st_mode)) { errno = EINVAL; return -1; }
    if (mount(NULL, "/", NULL, WAYNE_MS_REC | WAYNE_MS_PRIVATE, NULL)) return -1;
    for (unsigned i = 0; i < sizeof(live_mounts)/sizeof(live_mounts[0]); i++) {
        char source[16], target[64], message[128];
        snprintf(source, sizeof(source), "/%s", live_mounts[i]);
        snprintf(target, sizeof(target), "/newroot/%s", live_mounts[i]);
        snprintf(message, sizeof(message), "MS_MOVE %s -> %s", source, target);
        note(message);
        if (mount(source, target, NULL, WAYNE_MS_MOVE, NULL)) return -1;
        moved_count++;
    }
    if (chdir("/newroot")) return -1;
    if (mount(".", "/", NULL, WAYNE_MS_MOVE, NULL)) return -1;
    /* No recursive ramdisk deletion: keep the small ramdisk recoverable in this lab path.
     * Moving the mounted root to / BEFORE chroot is a real switch_root, not
     * a process merely chrooted beneath an unchanged initramfs root mount.
     */
    if (chroot(".") || chdir("/")) {
        note("root namespace failure after MS_MOVE; attempting static rescue before hardware recovery");
        execl("/usr/libexec/wayne/busybox", "busybox", "sh",
              "/usr/libexec/wayne-rescue.sh", (char *)NULL);
        execl("/bin/busybox", "busybox", "sh", "/etc/wayne/rescue.sh", (char *)NULL);
        for (;;) { while (waitpid(-1, NULL, WNOHANG) > 0) {} sleep(1); }
    }
    note("native switch_root: new userdata-backed / active; handing PID1 to systemd");
    return 0;
}

int main(int argc, char **argv) {
    if (argc >= 3 && !strcmp(argv[1], "probe")) {
        for (int i = 2; i < argc; i++) if (probe(argv[i])) return 1;
        return 0;
    }
    if (argc == 2 && !strcmp(argv[1], "verify-init")) return verify_init();
    if (argc >= 2 && !strcmp(argv[1], "switch-root")) {
        if (getpid() != 1) { fprintf(stderr, "switch-root requires PID 1\n"); return 1; }
        if (switch_root_native()) { perror("native switch_root"); early_rescue(); }
        argv[1] = "handoff";
    }
    if (argc >= 2 && !strcmp(argv[1], "handoff")) {
        if (getpid() != 1) { fprintf(stderr, "handoff requires PID 1\n"); return 1; }
        if (!verify_init()) {
            /* Kernel init argv is preserved, not rebuilt from /proc/cmdline. */
            argv[1] = "/sbin/init";
            note("exec /sbin/init; preserving kernel init argv and /proc/cmdline");
            for (int fd = 3; fd < 16; fd++) fcntl(fd, F_SETFD, FD_CLOEXEC);
            execv(argv[1], argv + 1);
            perror("systemd exec failed");
            note("systemd exec failed; entering authenticated USB rescue");
        }
        execl("/usr/libexec/wayne/busybox", "busybox", "sh",
              "/usr/libexec/wayne-rescue.sh", (char *)NULL);
        perror("static rescue exec failed; use hardware recovery");
        for (;;) { while (waitpid(-1, NULL, WNOHANG) > 0) {} sleep(1); }
    }
    fprintf(stderr, "usage: wayne-early probe DIR... | verify-init | switch-root | handoff [INIT_ARGS...]\n");
    return 2;
}
