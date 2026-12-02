#!/usr/bin/env python3
"""Wrap a raw overlay .BIN into a minimal ELF32 MIPS file with correct load address.
This lets Ghidra load overlays at their proper runtime addresses."""
import struct, sys, os
from pathlib import Path

# ELF32 MIPS header
EI_MAG0 = 0x7f; EI_MAG1 = ord('E'); EI_MAG2 = ord('L'); EI_MAG3 = ord('F')
EI_CLASS = 1      # 32-bit
EI_DATA = 1       # little-endian
EI_VERSION = 1
EI_OSABI = 0
EI_ABIVERSION = 0
EI_PAD = 0

ET_EXEC = 2
EM_MIPS = 8
EV_CURRENT = 1

PF_R = 4; PF_W = 2; PF_X = 1
PT_LOAD = 1

def make_elf(bin_path, elf_path, load_addr, entry_addr=None):
    data = Path(bin_path).read_bytes()
    if entry_addr is None:
        entry_addr = load_addr

    # e_ident (16 bytes)
    e_ident = bytes([EI_MAG0, EI_MAG1, EI_MAG2, EI_MAG3,
                     EI_CLASS, EI_DATA, EI_VERSION, EI_OSABI,
                     EI_ABIVERSION] + [EI_PAD]*7)

    # ELF header (52 bytes for 32-bit)
    e_type = ET_EXEC
    e_machine = EM_MIPS
    e_version = EV_CURRENT
    e_entry = entry_addr
    e_phoff = 52  # program header offset right after ELF header
    e_shoff = 0   # no section headers
    e_flags = 0
    e_ehsize = 52
    e_phentsize = 32
    e_phnum = 1
    e_shentsize = 0
    e_shnum = 0
    e_shstrndx = 0

    elf_header = struct.pack('<16sHHIIIIIHHHHHH',
        e_ident, e_type, e_machine, e_version, e_entry, e_phoff,
        e_shoff, e_flags, e_ehsize, e_phentsize, e_phnum,
        e_shentsize, e_shnum, e_shstrndx)

    # Program header (32 bytes)
    p_type = PT_LOAD
    p_offset = e_ehsize + e_phentsize * e_phnum  # data right after headers
    p_vaddr = load_addr
    p_paddr = load_addr
    p_filesz = len(data)
    p_memsz = len(data)
    p_flags = PF_R | PF_W | PF_X
    # ELF requires p_offset == p_vaddr (mod p_align); overlay bases are only 64-byte aligned.
    p_align = 4

    phdr = struct.pack('<IIIIIIII',
        p_type, p_offset, p_vaddr, p_paddr,
        p_filesz, p_memsz, p_flags, p_align)

    output = elf_header + phdr + data
    Path(elf_path).write_bytes(output)
    print(f"Created ELF wrapper: {elf_path} (load=0x{load_addr:08X}, entry=0x{entry_addr:08X}, size={len(data)})")

if __name__ == '__main__':
    if len(sys.argv) < 4:
        print("Usage: make_elf_wrapper.py <input.bin> <output.elf> <load_addr_hex> [entry_addr_hex]")
        sys.exit(1)
    bin_path = sys.argv[1]
    elf_path = sys.argv[2]
    load_addr = int(sys.argv[3], 16)
    entry_addr = int(sys.argv[4], 16) if len(sys.argv) > 4 else None
    make_elf(bin_path, elf_path, load_addr, entry_addr)
