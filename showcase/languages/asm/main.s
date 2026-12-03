.section .rodata
message:
    .asciz "BuildAPK Assembly showcase"
.section .text
.globl _start
_start:
    # Minimal GNU assembler example for Linux x86-64.
    mov $60, %rax
    xor %rdi, %rdi
    syscall
