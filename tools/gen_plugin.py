"""Build runtime/Data/MojaveFrontlines.esp, the added officers:  python3 tools/gen_plugin.py  (needs the game)

Each officer is a copy of one self-contained vanilla NCR trooper (no template, no script) with a new editor
id and name. The plugin only defines them; the war scripts place them in the world.
"""
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from army_group import NEW_OFFICERS, PLUGIN    # noqa: E402
from atlas import DEFAULT_GAME                 # noqa: E402
from esm import subrecords                     # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "runtime/Data" / PLUGIN
BASE = 0x0A46E8                                # NCRTrooperAAMMelee
VERSION = 15                                   # record form version used by New Vegas


def calm(aidt: bytes) -> bytes:
    """AI data: aggression 1 attacks enemies only. The base soldier has 2, which also shoots neutrals - the
    player included - and an aggro radius that does the same."""
    out = bytearray(aidt)
    out[0] = 1
    if len(out) > 14:
        out[14] = 0      # no aggro-radius behaviour
    return bytes(out)


def base_record(esm: Path) -> list:
    """The base NPC's subrecords, in file order."""
    with open(esm, "rb") as fh:
        while header := fh.read(24):
            size, label = struct.unpack_from("<I4s", header, 4)
            if header[:4] == b"GRUP" and label == b"NPC_":
                body, i = fh.read(size - 24), 0
                while i < len(body):
                    rsize, flags, formid = struct.unpack_from("<III", body, i + 4)
                    if formid == BASE:
                        data = body[i + 24:i + 24 + rsize]
                        if flags & 0x40000:      # same handling as esm.records
                            data = zlib.decompressobj(-15).decompress(data[6:])
                        return list(subrecords(data))
                    i += 24 + rsize
            else:
                fh.seek(size - 24 if header[:4] == b"GRUP" else size, 1)
    raise SystemExit("base NPC not found")


def sub(tag: str, data: bytes) -> bytes:
    return tag.encode() + struct.pack("<H", len(data)) + data


def record(rtype: str, formid: int, body: bytes) -> bytes:
    return rtype.encode() + struct.pack("<IIIIHH", len(body), 0, formid, 0, VERSION, 0) + body


def build(esm: Path = DEFAULT_GAME / "Data/FalloutNV.esm") -> bytes:
    base = base_record(esm)
    npcs = b""
    for n, (name, _) in enumerate(NEW_OFFICERS):
        new = {"EDID": f"MFOfficer{n}\0".encode(), "FULL": name.encode("cp1252") + b"\0"}
        npcs += record("NPC_", 0x01000800 + n,
                       b"".join(sub(t, calm(d) if t == "AIDT" else new.get(t, d)) for t, d in base))
    group = b"GRUP" + struct.pack("<I4sIII", len(npcs) + 24, b"NPC_", 0, 0, 0) + npcs
    head = (sub("HEDR", struct.pack("<fiI", 1.34, len(NEW_OFFICERS) + 1, 0x800 + len(NEW_OFFICERS)))
            + sub("CNAM", b"Mojave Frontlines\0") + sub("MAST", b"FalloutNV.esm\0") + sub("DATA", bytes(8)))
    return record("TES4", 0, head) + group


if __name__ == "__main__":
    OUT.write_bytes(build())
    print(OUT, OUT.stat().st_size, "bytes,", len(NEW_OFFICERS), "officers")
