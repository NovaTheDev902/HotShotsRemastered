"""Copy a little-endian ELF and mark named embedded-code sections executable."""
import argparse
import struct
from pathlib import Path


def mark_executable(source: Path, output: Path, section_names: set[str]) -> None:
    if source.resolve() == output.resolve():
        raise ValueError("Output must be a separate ELF copy")
    data = bytearray(source.read_bytes())
    if data[:6] != b"\x7fELF\x01\x01":
        raise ValueError("Expected a little-endian ELF32 input")
    shoff = struct.unpack_from("<I", data, 32)[0]
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 46)
    if shentsize < 40 or shstrndx >= shnum:
        raise ValueError("Invalid ELF section table")
    shstr = struct.unpack_from("<10I", data, shoff + shstrndx * shentsize)
    names = data[shstr[4]:shstr[4] + shstr[5]]
    found = set()
    for index in range(shnum):
        header = shoff + index * shentsize
        name_offset = struct.unpack_from("<I", data, header)[0]
        end = names.find(b"\0", name_offset)
        name = names[name_offset:end].decode("ascii")
        if name in section_names:
            flags = struct.unpack_from("<I", data, header + 8)[0]
            struct.pack_into("<I", data, header + 8, flags | 0x4)  # SHF_EXECINSTR
            found.add(name)
    missing = section_names - found
    if missing:
        raise ValueError(f"ELF sections not found: {', '.join(sorted(missing))}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    print(f"Marked {', '.join(sorted(found))} executable in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("sections", nargs="+", help="ELF section names containing embedded code")
    args = parser.parse_args()
    mark_executable(args.source, args.output, set(args.sections))
