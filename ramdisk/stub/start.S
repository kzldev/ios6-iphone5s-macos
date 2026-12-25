  .syntax unified
  .section .start,"ax"
  .arm
  .globl stub_start, dyld_resume
stub_start:                     @ entered from __dyld_start; sp = kernel's argument block
  mov r8, sp
  mov r0, sp
  sub sp, sp, #64
  bic sp, sp, #7
  blx stub_main
  mov sp, r8                    @ r8 = sp is also the instruction this replaced
  b dyld_resume
