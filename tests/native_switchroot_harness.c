/* Synthetic syscall harness: NEVER performs a host mount/chroot or device boot. */
#include <setjmp.h>
#include <stdarg.h>
#define main wayne_program_main
#define mount(...) fake_mount(__VA_ARGS__)
#define chdir(...) fake_chdir(__VA_ARGS__)
#define chroot(...) fake_chroot(__VA_ARGS__)
#define stat(...) fake_stat(__VA_ARGS__)
#define statfs(...) fake_statfs(__VA_ARGS__)
#define execl(...) fake_execl(__VA_ARGS__)
#define ioctl(...) fake_ioctl(__VA_ARGS__)
#include "../device/xiaomi/wayne/init/wayne-early.c"
#undef main

static jmp_buf rescued;
static int mount_calls, fail_mount, fail_chroot, same_device, inode_policy;
static char destinations[20][64];
static char rescue_binary[128];

int fake_mount(const char *source, const char *target, const char *type,
               unsigned long flags, const void *data) {
    (void)source; (void)type; (void)flags; (void)data;
    snprintf(destinations[mount_calls], sizeof(destinations[0]), "%s", target);
    if (mount_calls++ == fail_mount) { errno=EIO; return -1; }
    return 0;
}
int fake_chdir(const char *path) { (void)path; return 0; }
int fake_chroot(const char *path) { (void)path; if (fail_chroot) { errno=EPERM; return -1; } return 0; }
int fake_stat(const char *path, struct stat *st) {
    memset(st,0,sizeof(*st)); st->st_dev=(!strcmp(path,"/") || same_device) ? 1 : 2;
    st->st_mode=S_IFDIR|0755; return 0;
}
int fake_statfs(const char *path, struct statfs *fs) {
    (void)path; memset(fs,0,sizeof(*fs)); fs->f_type=0x858458f6UL; return 0;
}
int fake_execl(const char *path, const char *arg, ...) {
    (void)arg; snprintf(rescue_binary,sizeof(rescue_binary),"%s",path); longjmp(rescued,1);
}
int fake_ioctl(int fd, unsigned long request, ...) {
    (void)fd; (void)request;
    va_list ap;va_start(ap,request);long *flags=va_arg(ap,long *);va_end(ap);
    if (inode_policy<0) {errno=ENOTTY;return -1;}
    *flags=inode_policy ? FS_ENCRYPT_FL : 0;return 0;
}
static void reset(void) {
    mount_calls=0; fail_mount=-1; fail_chroot=0; same_device=0;moved_count=0;
    memset(destinations,0,sizeof(destinations));memset(rescue_binary,0,sizeof(rescue_binary));
}
#define CHECK(x) do {if (!(x)) {fprintf(stderr,"assertion failed line %d: %s\n",__LINE__,#x);return 1;}} while (0)
int main(int argc,char **argv) {
    CHECK(argc==2);
    reset(); CHECK(switch_root_native()==0);CHECK(mount_calls==7);CHECK(moved_count==5);
    CHECK(!strcmp(destinations[1],"/newroot/sys"));CHECK(!strcmp(destinations[5],"/newroot/run"));CHECK(!strcmp(destinations[6],"/"));
    for (int failure=0;failure<7;failure++) {
        reset();fail_mount=failure;CHECK(switch_root_native()!=0);
        int completed=(int)moved_count;
        if (!setjmp(rescued)) early_rescue();
        CHECK(moved_count==0); CHECK(!strcmp(rescue_binary,"/bin/busybox"));
        CHECK(mount_calls==failure+1+completed);
        for (int i=0;i<completed;i++) {
            char expected[16];snprintf(expected,sizeof(expected),"/%s",live_mounts[completed-1-i]);
            CHECK(!strcmp(destinations[failure+1+i],expected));
        }
    }
    reset();same_device=1;CHECK(switch_root_native()!=0);CHECK(mount_calls==0);
    reset();fail_chroot=1;
    if (!setjmp(rescued)) {switch_root_native();CHECK(0);}
    CHECK(!strcmp(rescue_binary,"/usr/libexec/wayne/busybox"));
    inode_policy=0;CHECK(probe(argv[1])==0);
    inode_policy=1;CHECK(probe(argv[1])!=0);
    inode_policy=-1;CHECK(probe(argv[1])!=0);
    puts("PASS: synthetic switch-root success, 7 mount-failure rollbacks, same-root guard, post-move rescue, clear/FBE/unknown ioctl branches");
    return 0;
}
