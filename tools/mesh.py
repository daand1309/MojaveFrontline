"""Read model geometry from the player's own game: Fallout - Meshes.bsa and its NIF 20.2.0.7 files.

Only what a still picture needs: node transforms and triangle meshes. Nothing is copied into the repo.
"""
import struct
import zlib
from functools import lru_cache

import numpy as np

from atlas import DEFAULT_GAME

DATA = DEFAULT_GAME / "Data"


@lru_cache(maxsize=1)
def index() -> dict:
    """{lower-case path: (archive, offset, size, compressed)} for every mesh archive."""
    out = {}
    for bsa in sorted(DATA.glob("*Meshes.bsa")) + sorted(DATA.glob("* - Main.bsa")) + [DATA / "Update.bsa"]:
        if not bsa.exists():
            continue
        with open(bsa, "rb") as fh:
            _, _, off, flags, folders, files, _, namelen, _ = struct.unpack("<4sIIIIIIII", fh.read(36))
            fh.seek(off)
            counts = [struct.unpack("<QII", fh.read(16))[1] for _ in range(folders)]
            entries = []
            for count in counts:
                folder = fh.read(fh.read(1)[0])[:-1].decode("latin1")
                entries += [(folder, *struct.unpack("<QII", fh.read(16))[1:]) for _ in range(count)]
            names = fh.read(namelen).split(b"\0")
        for (folder, size, offset), name in zip(entries, names):
            packed = bool(flags & 4) != bool(size & 0x40000000)
            out[f"{folder}\\{name.decode('latin1')}".lower()] = (bsa, offset, size & 0x3FFFFFFF, packed, flags & 0x100)
    return out


def read(path: str) -> bytes:
    bsa, offset, size, packed, named = index()[path]
    with open(bsa, "rb") as fh:
        fh.seek(offset)
        data = fh.read(size)
    if named:
        data = data[1 + data[0]:]
    return zlib.decompress(data[4:]) if packed else data


class Cursor:
    def __init__(self, data):
        self.data, self.i = data, 0

    def get(self, fmt):
        out = struct.unpack_from("<" + fmt, self.data, self.i)
        self.i += struct.calcsize("<" + fmt)
        return out

    def array(self, dtype, count):
        out = np.frombuffer(self.data, dtype, count, self.i)
        self.i += out.nbytes
        return out


def blocks(data: bytes):
    c = Cursor(data)
    c.i = data.index(b"\n") + 1
    _, _, _, count, bs = c.get("IBIII")
    for _ in range(3):
        c.i += 1 + data[c.i]
    types = [c.array("S1", c.get("I")[0]).tobytes().decode() for _ in range(c.get("H")[0])]
    kinds = c.array("<u2", count)
    sizes = c.array("<u4", count)
    strings = []
    n, _ = c.get("II")
    for _ in range(n):
        strings.append(c.array("S1", c.get("I")[0]).tobytes().decode("latin1"))
    groups = c.get("I")[0]               # not "c.i += ... c.get()": that would lose the bytes get() read
    c.i += 4 * groups
    out = []
    for kind, size in zip(kinds, sizes):
        out.append((types[kind & 0x7FFF], c.data[c.i:c.i + int(size)]))
        c.i += int(size)
    return out, strings


def av_object(c):
    name, extra = c.get("iI")
    c.i += 4 * extra + 4
    flags = c.get("I")[0]
    t = np.array(c.get("3f"))
    r = np.array(c.get("9f")).reshape(3, 3)
    s = c.get("f")[0]
    properties = c.get("I")[0]
    c.i += 4 * properties + 4             # properties, collision
    return name, flags, r * s, t


def geometry(kind: str, data: bytes):
    c = Cursor(data)
    _, n, _, _, has = c.get("iHBBB")
    verts = c.array("<f4", 3 * n).reshape(-1, 3) if has else np.zeros((0, 3))
    flags, normals = c.get("HB")
    if normals:
        c.i += 12 * n * (3 if flags & 0x1000 else 1)
    c.i += 16
    if c.get("B")[0]:
        c.i += 16 * n
    c.i += 8 * n * (flags & 1) + 6
    c.i += 2                              # triangle count
    if kind.startswith("NiTriShape"):
        points, has = c.get("IB")
        tris = c.array("<u2", points).reshape(-1, 3) if has else []
    else:
        lengths = c.array("<u2", c.get("H")[0])
        tris = []
        if c.get("B")[0]:
            for length in lengths:
                strip = c.array("<u2", int(length))
                tris += [strip[i:i + 3] for i in range(len(strip) - 2) if len(set(strip[i:i + 3])) == 3]
    return verts, np.array(tris, dtype=np.int64).reshape(-1, 3)


@lru_cache(maxsize=None)
def model(path: str):
    """(n, 3, 3) triangles in the model's own space, or an empty array if it cannot be read."""
    path = "meshes\\" + path.lower()
    if path not in index():
        return np.zeros((0, 3, 3))
    found, strings = blocks(read(path))
    out = []

    def walk(i, rot, pos):
        kind, data = found[i]
        shape = kind in ("NiTriShape", "NiTriStrips", "BSSegmentedTriShape")
        if not (shape or kind.endswith("Node")):
            return
        c = Cursor(data)
        name, flags, r, t = av_object(c)
        label = strings[name] if 0 <= name < len(strings) else ""
        if flags & 1 or label.lower().startswith("editormarker"):
            return
        rot, pos = rot @ r, rot @ t + pos
        if shape:
            ref = c.get("i")[0]
            if ref >= 0:
                verts, tris = geometry(found[ref][0], found[ref][1])
                if len(tris):
                    out.append((verts @ rot.T + pos)[tris])
        else:
            for child in c.array("<i4", c.get("I")[0]):
                if child >= 0:
                    walk(int(child), rot, pos)

    walk(0, np.eye(3), np.zeros(3))
    return np.concatenate(out) if out else np.zeros((0, 3, 3))
