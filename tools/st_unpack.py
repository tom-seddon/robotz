"""Unpack orig/robotz/ROBOTZ.TOS, by running its own unpacker on an emulated 68000 (Unicorn).

Usage: st_unpack.py OUT [TEXT]

ROBOTZ.TOS is a packed program: its unpacker rebuilds the original in place, relocates it, and jumps to it. OUT gets
the original's text and data, as they are the moment it makes its first system call. TEXT is the address the
program is loaded at (hex, default 10100): every address in docs/st-original.md and tools/stgfx.py is for 10100.
"""
import struct
import sys
from pathlib import Path

from unicorn import UC_ARCH_M68K, UC_HOOK_INTR, UC_HOOK_MEM_INVALID, UC_MODE_BIG_ENDIAN, Uc
from unicorn.m68k_const import UC_CPU_M68K_M68000, UC_M68K_REG_A7, UC_M68K_REG_PC

Program = Path(__file__).resolve().parent.parent / 'orig/robotz/ROBOTZ.TOS'
RamSize, StackTop = 0x100000, 0xF8000
Text = 0x10100                       # the default load address
Length = 0x2B44 + 0x2B344            # the original's text and data (Hatari's `info basepage`, once it's running)


def unpack(text=Text):
    raw = Program.read_bytes()
    magic, textlen, datalen, bsslen, symlen = struct.unpack('>HIIII', raw[:18])
    assert magic == 0x601A, 'not a TOS program'
    size = textlen + datalen
    image = bytearray(raw[28:28 + size])
    where, steps = struct.unpack_from('>I', raw, 28 + size + symlen)[0], raw[28 + size + symlen + 4:]
    if where:
        struct.pack_into('>I', image, where, struct.unpack_from('>I', image, where)[0] + text)
        for step in steps:
            if step == 0:
                break
            if step == 1:
                where += 254
                continue
            where += step
            struct.pack_into('>I', image, where, struct.unpack_from('>I', image, where)[0] + text)

    cpu = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
    cpu.ctl_set_cpu_model(UC_CPU_M68K_M68000)
    cpu.mem_map(0, RamSize)
    cpu.mem_map(0xFF0000, 0x10000)   # the hardware's addresses: written by nothing before the first system call
    cpu.mem_write(text, bytes(image))
    basepage = text - 0x100
    cpu.mem_write(basepage, struct.pack('>8I', basepage, StackTop, text, textlen, text + textlen, datalen,
                                        text + size, bsslen))
    cpu.mem_write(StackTop - 8, struct.pack('>II', 0, basepage))
    cpu.reg_write(UC_M68K_REG_A7, StackTop - 8)

    trapped = []

    def interrupt(cpu, number, _):
        trapped.append((number, cpu.reg_read(UC_M68K_REG_PC)))
        cpu.emu_stop()

    def invalid(cpu, _kind, address, *_):
        sys.exit(f'st_unpack: a bad access to {address:x} at {cpu.reg_read(UC_M68K_REG_PC):x}')

    cpu.hook_add(UC_HOOK_INTR, interrupt)
    cpu.hook_add(UC_HOOK_MEM_INVALID, invalid)
    cpu.emu_start(text, 0xFFFFFE, timeout=60_000_000)
    # TRAP #1 (33), 6 bytes in: Super(0), the original's first call
    assert trapped == [(33, text + 6)], f'stopped somewhere else: {trapped}'
    return bytes(cpu.mem_read(text, Length))


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(unpack(int(sys.argv[2], 16) if len(sys.argv) > 2 else Text))
