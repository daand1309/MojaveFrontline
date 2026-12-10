"""Minimal read-only TES4-format (FalloutNV.esm) record reader.

usage: python3 tools/esm.py <FalloutNV.esm> FACT [REPU ...]   -> formid, editor id, name
"""
import struct
import sys
import zlib


def subrecords(data):
    i, big = 0, 0
    while i < len(data):
        tag, size = data[i:i + 4], struct.unpack_from("<H", data, i + 4)[0]
        i += 6
        if tag == b"XXXX":
            big = struct.unpack_from("<I", data, i)[0]
            i += size
            continue
        size, big = big or size, 0
        yield tag.decode("latin1"), data[i:i + size]
        i += size


def records(path, types):
    """Yield (type, formid, {subtag: [bytes]}) for every record inside the given top-level groups."""
    with open(path, "rb") as fh:
        while header := fh.read(24):
            tag, size, label = header[:4], *struct.unpack_from("<I4s", header, 4)
            if tag != b"GRUP":
                fh.seek(size, 1)
                continue
            if label.decode("latin1") not in types:
                fh.seek(size - 24, 1)
                continue
            body, i = fh.read(size - 24), 0
            while i < len(body):
                rtype, rsize, flags, formid = struct.unpack_from("<4sIII", body, i)
                if rtype == b"GRUP":
                    i += 24  # nested group: its records follow its header
                    continue
                data = body[i + 24:i + 24 + rsize]
                i += 24 + rsize
                if flags & 0x40000:
                    data = zlib.decompressobj(-15).decompress(data[6:])  # some vanilla checksums are bad
                subs = {}
                for k, v in subrecords(data):
                    subs.setdefault(k, []).append(v)
                yield rtype.decode("latin1"), formid, subs


def text(subs, tag):
    return subs.get(tag, [b""])[0].rstrip(b"\0").decode("cp1252", "replace")


if __name__ == "__main__":
    for rtype, formid, subs in records(sys.argv[1], set(sys.argv[2:])):
        print(f"{rtype} 0x{formid:08X} {text(subs, 'EDID')} | {text(subs, 'FULL')}")
