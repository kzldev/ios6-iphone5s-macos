SECTIONS { . = 0x2fe20740; dyld_resume = 0x2fe0102c; .text : { *(.start) *(.text*) *(.rodata*) } /DISCARD/ : { *(.ARM*) *(.comment) *(.note*) } .bad : { *(.data*) *(.bss*) *(.got) } .gotplt : { *(.got.plt) }
 ASSERT(SIZEOF(.bad) == 0, "absolute data or GOT entries are not allowed") }
