/* Tiny static Linux AArch64 execution fixture, NOT a kernel/HAL/rootfs. */
.section .text
.global _start
_start:
    mov x0, #1
    adr x1, message
    mov x2, #message_end-message
    mov x8, #64
    svc #0
    cmp x0, #message_end-message
    b.ne failed
    mov x0, #0
    b exit
failed:
    mov x0, #1
exit:
    mov x8, #93
    svc #0
.section .rodata
message:
    .ascii "wayne-sdk-aarch64-probe\n"
message_end:
.section .note.GNU-stack,"",%progbits
