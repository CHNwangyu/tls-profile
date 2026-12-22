"""Reject mislabeled architecture or glibc requirements before building a wheel."""
from __future__ import annotations

import re
import struct
from pathlib import Path


# manylinux2014: the tag and native verifier must use the same baseline.
LINUX_GLIBC = (2, 17)
LINUX_POLICY = "manylinux_" + "_".join(map(str, LINUX_GLIBC))


# CPython 3.15 checks the full internal ABI of the private _ssl extension.
CP315_PATCHES = (0, 1, 2, 3)
BRIDGE_ABIS = tuple(f"cp3{m}" for m in range(10, 15)) + tuple(
    f"cp315_{micro}" for micro in CP315_PATCHES
)


def verify_native(path: Path, target: str) -> dict[str, object]:
    data = path.read_bytes()
    if target.startswith("macos-"):
        expected = 0x0100000C if target == "macos-arm64" else 0x01000007
        if data[:4] != b"\xcf\xfa\xed\xfe" or struct.unpack_from("<I", data, 4)[0] != expected:
            raise RuntimeError(f"Wrong Mach-O architecture for {target}: {path}")
        count, command_bytes = struct.unpack_from("<II", data, 16)
        offset, minimum = 32, None
        for _ in range(count):
            command, size = struct.unpack_from("<II", data, offset)
            if size < 8 or offset + size > 32 + command_bytes:
                raise RuntimeError(f"Invalid Mach-O load command: {path}")
            if command == 0x32:  # LC_BUILD_VERSION
                platform, version = struct.unpack_from("<II", data, offset + 8)
                if platform != 1:
                    raise RuntimeError(f"Expected a macOS binary: {path}")
                minimum = (version >> 16, (version >> 8) & 255, version & 255)
            elif command == 0x24:  # LC_VERSION_MIN_MACOSX
                version = struct.unpack_from("<I", data, offset + 8)[0]
                minimum = (version >> 16, (version >> 8) & 255, version & 255)
            offset += size
        if minimum is None or minimum > (11, 0, 0):
            raise RuntimeError(f"{path} requires macOS {minimum}; wheel target is 11.0")
        return {"file": path.name, "architecture": target.removeprefix("macos-"), "minimum_macos": ".".join(map(str, minimum))}
    if target == "windows":
        if data[:2] != b"MZ":
            raise RuntimeError(f"Not a PE binary: {path}")
        offset = struct.unpack_from("<I", data, 0x3C)[0]
        if data[offset:offset + 4] != b"PE\0\0" or struct.unpack_from("<H", data, offset + 4)[0] != 0x8664:
            raise RuntimeError(f"Expected an AMD64 PE binary: {path}")
        return {"file": path.name, "architecture": "AMD64"}
    expected = 183 if target == "linux-aarch64" else 62
    if data[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<H", data, 18)[0] != expected:
        raise RuntimeError(f"Wrong ELF architecture for {target}: {path}")
    versions = {tuple(map(int, match.split(b"."))) for match in re.findall(rb"GLIBC_(\d+\.\d+(?:\.\d+)?)\x00", data)}
    maximum = max(versions, default=(0, 0))
    if maximum > LINUX_GLIBC or b"GLIBC_PRIVATE\0" in data:
        raise RuntimeError(f"{path} requires glibc {'.'.join(map(str, maximum))}; target is {LINUX_GLIBC[0]}.{LINUX_GLIBC[1]}")
    return {"file": path.name, "architecture": "AArch64" if expected == 183 else "x86_64", "maximum_glibc": ".".join(map(str, maximum))}
