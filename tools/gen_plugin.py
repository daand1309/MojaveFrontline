"""Build runtime/Data/MojaveFrontlines.esp, the added officers:  python3 tools/gen_plugin.py  (needs the game)

Each officer is a copy of one self-contained vanilla NCR trooper (no template, no script) with a new editor
id and name. The plugin only defines them; the war scripts place them in the world.
"""
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from army_group import CASINO_GUARDS, LEGION_DECANI, NEW_OFFICERS, PATROLS, PLUGIN, SOLDIERS    # noqa: E402
from atlas import DEFAULT_GAME                 # noqa: E402
from esm import subrecords                     # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "runtime/Data" / PLUGIN
BASE = 0x0A46E8                                # NCRTrooperAAMMelee
# vanilla DefaultSandboxCurrentLocation256NoSleepNoWander: idle animations, sitting, smoking, close to the post
IDLE_PACKAGE = 0x129114
# vanilla DefaultPatrolCasualLinkedRef: walks the markers linked from the actor (the war scripts link them)
PATROL_PACKAGE = 0x17153E
# vanilla DefaultStayAtCurrentLocation: stands where it was put, so company staff and guards do not sit about
STAND_PACKAGE = 0x003939
DECANUS_BASE = 0x16580D                       # VLegionaryWastelandDecanusT2: Legion gear and faction, no script
TROOPER = 0xB00                                # one record for every guard; FormID fixed, garrison.json names it
WALKERS = {name for team in PATROLS.values() for name in team}
VERSION = 15                                   # record form version used by New Vegas


def calm(aidt: bytes) -> bytes:
    """AI data: aggression 1 attacks enemies only. The base soldier has 2, which also shoots neutrals - the
    player included - and an aggro radius that does the same."""
    out = bytearray(aidt)
    out[0] = 1
    if len(out) > 14:
        out[14] = 0      # no aggro-radius behaviour
    return bytes(out)


# clothing by rank, copied from what the game's own NCR officers carry (ARMO / levelled item forms)
TROOPER_GEAR = {0x0F1B10, 0x0F1B11}                    # the base soldier's armour and helmet
BERET, OFFICER_ARMOUR = 0x0CD270, 0x0F827D             # Col. Hsu
GEAR = {"Colonel": [OFFICER_ARMOUR, BERET], "Major": [OFFICER_ARMOUR, BERET], "Captain": [OFFICER_ARMOUR, BERET],
        "Lieutenant": [0x0F8299, BERET],               # Lt. Monroe, Lt. Hayes
        "Sergeant": [0x0EE691, 0x0EE68F]}              # First Sgt. Astor: bandoleer armour, helmet


def routine(name: str) -> int:
    officer = name in {n for n, _ in NEW_OFFICERS}
    if name in WALKERS or officer and name.startswith("Lieutenant"):
        return PATROL_PACKAGE
    if name.startswith("Decanus ") or name.endswith(" Guard") or name == "NCR Trooper" or officer and name.startswith(("Colonel", "Captain", "Sergeant")) and name != "Captain Jinx":
        return STAND_PACKAGE
    return IDLE_PACKAGE


def dress(base: list, name: str) -> list:
    """The base record with the rank's clothing; an unlisted rank keeps the trooper's."""
    base = [(t, d) for t, d in base if t != "PKID"]     # replace the trooper's routines with idling at the post
    after = next(i for i, (t, _) in enumerate(base) if t == "AIDT") + 1
    base.insert(after, ("PKID", struct.pack("<I", routine(name))))
    gear = GEAR.get(name.split()[0])
    if not gear:
        return base
    kept = [(t, d) for t, d in base if not (t == "CNTO" and struct.unpack_from("<I", d)[0] in TROOPER_GEAR)]
    at = next(i for i, (t, _) in enumerate(kept) if t == "CNTO")
    return kept[:at] + [("CNTO", struct.pack("<Ii", form, 1)) for form in gear] + kept[at:]


def base_record(esm: Path, wanted: int = BASE) -> list:
    """The base NPC's subrecords, in file order."""
    with open(esm, "rb") as fh:
        while header := fh.read(24):
            size, label = struct.unpack_from("<I4s", header, 4)
            if header[:4] == b"GRUP" and label == b"NPC_":
                body, i = fh.read(size - 24), 0
                while i < len(body):
                    rsize, flags, formid = struct.unpack_from("<III", body, i + 4)
                    if formid == wanted:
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
    people = [(0x800 + n, f"MFOfficer{n}", name) for n, (name, _) in enumerate(NEW_OFFICERS)]
    people += [(0xA00 + n, f"MFSoldier{n}", name) for n, name in enumerate(SOLDIERS)]
    people += [(TROOPER, "MFTrooper", "NCR Trooper")]
    for formid, edid, name in people:
        new = {"EDID": f"{edid}\0".encode(), "FULL": name.encode("cp1252") + b"\0"}
        npcs += record("NPC_", 0x01000000 + formid,
                       b"".join(sub(t, calm(d) if t == "AIDT" else new.get(t, d)) for t, d in dress(base, name)))
    decanus = base_record(esm, DECANUS_BASE)
    for n, (name, _) in enumerate(LEGION_DECANI):
        new = {"EDID": f"MFDecanus{n}\0".encode(), "FULL": name.encode("cp1252") + b"\0"}
        own = [(t, d) for t, d in decanus if t != "PKID"]               # their routines are replaced by standing
        at = next(i for i, (t, _) in enumerate(own) if t == "AIDT") + 1
        own.insert(at, ("PKID", struct.pack("<I", STAND_PACKAGE)))
        npcs += record("NPC_", 0x01000C10 + n,
                       b"".join(sub(t, calm(d) if t == "AIDT" else new.get(t, d)) for t, d in own))
    for formid, name, source, faction in CASINO_GUARDS:                 # generic guards that join their family's faction
        new = {"EDID": f"MFGuard{formid:X}\0".encode(), "FULL": name.encode("cp1252") + b"\0"}
        own = [(tag, d) for tag, d in base_record(esm, source) if tag not in ("PKID", "SNAM")]
        at = next(i for i, (tag, _) in enumerate(own) if tag == "AIDT") + 1
        own[at:at] = [("PKID", struct.pack("<I", STAND_PACKAGE)), ("SNAM", struct.pack("<IB3x", faction, 0))]
        npcs += record("NPC_", 0x01000000 + formid,
                       b"".join(sub(tag, calm(d) if tag == "AIDT" else new.get(tag, d)) for tag, d in own))
    group = b"GRUP" + struct.pack("<I4sIII", len(npcs) + 24, b"NPC_", 0, 0, 0) + npcs
    item = record("MISC", 0x01000C00,       # our name in the Mod Configuration Menu's list; never placed
                  sub("EDID", b"MFMenuEntry\0") + sub("OBND", bytes(12)) + sub("FULL", b"Mojave Frontlines\0")
                  + sub("DATA", struct.pack("<if", 0, 0.0)))
    group += b"GRUP" + struct.pack("<I4sIII", len(item) + 24, b"MISC", 0, 0, 0) + item
    head = (sub("HEDR", struct.pack("<fiI", 1.34, len(people) + len(LEGION_DECANI) + len(CASINO_GUARDS) + 3, 0xC25))
            + sub("CNAM", b"Mojave Frontlines\0") + sub("MAST", b"FalloutNV.esm\0") + sub("DATA", bytes(8)))
    return record("TES4", 0, head) + group


if __name__ == "__main__":
    OUT.write_bytes(build())
    print(OUT, OUT.stat().st_size, "bytes,", len(NEW_OFFICERS), "officers,", len(SOLDIERS), "soldier types")
