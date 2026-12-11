"""Regression: the native pad adapter must emit the raw IOP packet byte order.

SYSTEM 0x230938 is the game's packet-read wrapper.  SYSTEM 0x29CAF0 decodes
the packet's button word at 0x29CCF0-0x29CD08 as

    active_low = ~((packet[2] << 8) | packet[3]) & 0xffff

so packet[2] is the high byte.  PSPadBackend::readState returns the u16 in EE
little-endian; copying it unchanged byte-swaps the button word and the guest
sees the paired button instead (CROSS -> DOWN, RIGHT -> CIRCLE, and so on).
"""
from pathlib import Path

BUTTONS = {
    "select": 0xFFFE,
    "l3": 0xFFFD,
    "r3": 0xFFFB,
    "start": 0xFFF7,
    "up": 0xFFEF,
    "right": 0xFFDF,
    "down": 0xFFBF,
    "left": 0xFF7F,
    "l2": 0xFEFF,
    "r2": 0xFDFF,
    "l1": 0xFBFF,
    "r1": 0xF7FF,
    "triangle": 0xEFFF,
    "circle": 0xDFFF,
    "cross": 0xBFFF,
    "square": 0x7FFF,
}


def backend_packet(buttons):
    """Bytes PSPadBackend::readState writes for the u16 btns field."""
    return bytes((0, 0, buttons & 0xFF, buttons >> 8))


def adapter_packet(buttons):
    """The same bytes after the adapter's high-byte-first conversion."""
    packet = bytearray(backend_packet(buttons))
    packet[2], packet[3] = packet[3], packet[2]
    return bytes(packet)


def guest_button_state(packet):
    """The active-high decode at SYSTEM 0x29CCF0-0x29CD08."""
    return (~((packet[2] << 8) | packet[3])) & 0xFFFF


def main():
    for name, buttons in BUTTONS.items():
        expected = (~buttons) & 0xFFFF
        assert guest_button_state(adapter_packet(buttons)) == expected, name
        assert guest_button_state(backend_packet(buttons)) != expected, name

    # The adapter's conversion is generated into the staged dispatch by this tool.
    source = (Path(__file__).with_name("install_native_movie.py")).read_text(encoding="utf-8")
    for line in (
        "const uint8_t buttonLowByte = pad[2];",
        "pad[2] = pad[3];",
        "pad[3] = buttonLowByte;",
    ):
        assert line in source, line
    print("Pad packet byte-order regression passed")


if __name__ == "__main__":
    main()
