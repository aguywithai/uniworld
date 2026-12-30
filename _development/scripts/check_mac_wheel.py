"""Checks a Mac wheel without a Mac: python3 check_mac_wheel.py uniworld-*.whl (needs: pip install lief)

Fails unless the wheel holds an Intel and an Apple chip version, each for the macOS version its
file name promises, linked only to macOS system libraries, with Python's functions looked up in the
running Python, and with a valid signature on the Apple chip version (macOS refuses to load it
without one). It does not run the library: the "Mac tests" job does that.
"""

import hashlib
import struct
import sys
import zipfile

import lief


def signature_problem(raw):
    """Checks every page hash of the embedded signature. Returns None if all is well."""
    count, offset = struct.unpack_from("<I", raw, 16)[0], 32
    for _ in range(count):
        command, size = struct.unpack_from("<II", raw, offset)
        if command == 0x1D:  # LC_CODE_SIGNATURE
            break
        offset += size
    else:
        return "not signed"
    start, length = struct.unpack_from("<II", raw, offset + 8)
    blob = raw[start : start + length]
    for i in range(struct.unpack_from(">I", blob, 8)[0]):
        at = struct.unpack_from(">I", blob, 16 + 8 * i)[0]
        if struct.unpack_from(">I", blob, at)[0] == 0xFADE0C02:  # code directory
            break
    else:
        return "signature has no code directory"
    hashes, _, _, slots, limit = struct.unpack_from(">5I", blob, at + 16)
    hash_size, hash_type, _, page_bits = struct.unpack_from("4B", blob, at + 36)
    if hash_type != 2 or limit != start:
        return "signature does not cover the file with SHA-256"
    for i in range(slots):
        page = raw[i << page_bits : min((i + 1) << page_bits, limit)]
        want = blob[at + hashes + i * hash_size :][:hash_size]
        if hashlib.sha256(page).digest() != want:
            return f"page {i} does not match the signature"
    return None


def main(wheel):
    archive = zipfile.ZipFile(wheel)
    data = archive.read("uniworld/uniworld.abi3.so")
    if data[:4] != b"\xca\xfe\xba\xbe":
        sys.exit("not a universal library")
    problems, chips = [], set()
    for i in range(struct.unpack_from(">I", data, 4)[0]):
        _, _, start, size, _ = struct.unpack_from(">5I", data, 8 + 20 * i)
        raw = data[start : start + size]
        library = lief.MachO.parse(list(raw)).at(0)
        chip = library.header.cpu_type.name
        chips.add(chip)
        version = library.build_version.minos if library.has_build_version else library.version_min.version
        tag = {"X86_64": "macosx_10_12_x86_64", "ARM64": "macosx_11_0_arm64"}[chip]
        links = [l.name for l in library.libraries if l.command != lief.MachO.LoadCommand.TYPE.ID_DYLIB]
        lookups = {b.library_ordinal for b in library.bindings if b.has_symbol and b.symbol.name.startswith(("_Py", "__Py"))}
        signature = signature_problem(raw)
        if tag not in wheel or list(version)[:2] != [int(n) for n in tag.split("_")[1:3]]:
            problems.append(f"{chip}: needs macOS {version}, which the file name does not say")
        if any(not l.startswith(("/usr/lib/", "/System/")) for l in links):
            problems.append(f"{chip}: links to a library that is not part of macOS")
        if lookups != {-2}:
            problems.append(f"{chip}: Python's functions are not looked up in the running Python")
        if chip == "ARM64" and signature:
            problems.append(f"{chip}: {signature}")
        print(f"{chip}: macOS {'.'.join(map(str, version))}, links {links}, signature: {signature or 'valid'}")
    if chips != {"X86_64", "ARM64"}:
        problems.append(f"holds only {sorted(chips)}")
    if problems:
        sys.exit("\n".join(problems))


main(sys.argv[1])
