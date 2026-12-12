"""World engine: ticks, operations, battles, succession, persistence."""

from __future__ import annotations

import copy
import json
import os
from typing import Any

from .core import (
    CAP_EVENTS, CAP_OPS, CONTROL_CONTESTED, CONTROL_OWNER, OCCUPATION_STRENGTH_COST,
    OCCUPATION_TICKS, OP_MARCH_TICKS,
    SCHEMA_VERSION, Rng, new_state,
)


class World:
    def __init__(self, state: dict[str, Any]) -> None:
        self.s = state

    @property
    def player_region(self) -> str | None:
        return self.s.get("player_region")

    @player_region.setter
    def player_region(self, rid: str | None) -> None:
        self.s["player_region"] = rid  # saved: a reload must not auto-resolve a watched battle

    # ------------------------------------------------------------------ ctor

    @classmethod
    def new(cls, seed: int, data: dict[str, Any]) -> "World":
        w = cls(new_state(seed))
        for f in copy.deepcopy(data["factions"]):
            w.s["factions"][f["id"]] = f
        for r in copy.deepcopy(data["regions"]):
            w.s["regions"][r["id"]] = r
        for c in copy.deepcopy(data["cmds"]):
            w.s["cmds"][c["id"]] = c
        for c in w.s["cmds"].values():
            sup = c["superior"]
            if sup and sup in w.s["cmds"]:
                w.s["cmds"][sup]["subs"].append(c["id"])
        for r in w.s["regions"].values():
            w._recompute(r)
            if r["owner"]:
                r["garrison"] = max(10, r["value"] * 8)
        w.emit("world", "Campaign initialised.", importance=3)
        return w

    # ------------------------------------------------------------------ utils

    def rng(self) -> Rng:
        return Rng(self.s["rng"])

    def _flush(self, r: Rng) -> None:
        self.s["rng"] = r.state

    def f(self, fid: str) -> dict:
        return self.s["factions"][fid]

    def r(self, rid: str) -> dict:
        return self.s["regions"][rid]

    def c(self, cid: str) -> dict:
        return self.s["cmds"][cid]

    def emit(self, etype: str, text: str, region: str | None = None,
             actors: tuple[str, ...] = (), importance: int = 1) -> dict:
        s = self.s
        s["seq"] += 1
        ev = {"seq": s["seq"], "day": round(s["day"], 2), "type": etype,
              "region": region, "actors": list(actors), "text": text,
              "importance": importance}
        s["events"].append(ev)
        if len(s["events"]) > CAP_EVENTS:
            del s["events"][: len(s["events"]) - CAP_EVENTS]
        return ev

    def _recompute(self, reg: dict) -> None:
        ctrl = reg["control"]
        total = sum(ctrl.values())
        if total > 100:
            # control is a share of influence, never an unbounded score (D-008)
            for k in ctrl:
                ctrl[k] = int(round(ctrl[k] * 100.0 / total))
        ranked = sorted(((v, k) for k, v in ctrl.items() if v > 0), reverse=True)
        prev = reg.get("owner")
        if ranked and ranked[0][0] >= CONTROL_OWNER:
            reg["owner"] = ranked[0][1]
        elif prev and ctrl.get(prev, 0) > 0:
            # an occupier keeps the ground until physically displaced (D-007)
            reg["owner"] = prev
        else:
            reg["owner"] = None
        reg["contested"] = len(ranked) >= 2 and ranked[1][0] >= CONTROL_CONTESTED

    def owner_of(self, rid: str) -> str | None:
        return self.r(rid)["owner"]

    def region_commander(self, fid: str, rid: str) -> dict | None:
        best = None
        for c in self.s["cmds"].values():
            if c["faction"] == fid and c["alive"] and c["region"] == rid:
                if best is None or c["tier"] > best["tier"]:
                    best = c
        return best

    # ------------------------------------------------------------------- tick

    def tick(self, n: int = 1) -> None:
        for _ in range(n):
            r = self.rng()
            s = self.s
            s["tick"] += 1
            s["day"] = round(s["tick"] / 4, 2)
            self._supply_phase()
            self._ops_phase(r)
            if s["tick"] % 2 == 0:
                self._ai_phase(r)
            self._flush(r)

    def _supply_phase(self) -> None:
        for f in self.s["factions"].values():
            if not f["alive"]:
                continue
            f["supply"] = min(100, f["supply"] + 4)
            # morale drifts toward 50 slowly
            if f["morale"] > 50:
                f["morale"] -= 0.5
            elif f["morale"] < 50:
                f["morale"] += 0.5
            f["morale"] = round(f["morale"], 1)
            peak = f.get("peak", f["strength"])
            f["strength"] = round(min(peak, f["strength"] + 0.9 * (f["supply"] / 100.0)), 3)
            mp = f.get("manpower_peak", f["manpower"])
            f["manpower"] = min(mp, f["manpower"] + 25)

    def _ops_phase(self, r: Rng) -> None:
        for op in list(self.s["ops"]):
            if op["status"] != "marching":
                continue
            if op["resolve_tick"] > self.s["tick"] or op["region"] == self.player_region:
                continue  # the player's region is fought on screen, not abstractly
            self._resolve(op, r)

    # -------------------------------------------------------------- operations

    def launch(self, attacker: str, defender: str, rid: str,
               strength: float | None = None) -> dict | None:
        s = self.s
        a, d, reg = self.f(attacker), self.f(defender), self.r(rid)
        if not a["alive"] or not d["alive"]:
            return None
        # the garrison belongs to the owner, so only the owner can be assaulted
        if attacker == defender or reg["owner"] != defender or s["tick"] < reg.get("locked_until", 0):
            return None
        if sum(o["status"] == "marching" for o in s["ops"]) >= CAP_OPS:
            return None
        if a["supply"] < 15:
            self.emit("logistics", f"{a['name']} cannot mount an operation: supplies exhausted.",
                      rid, (attacker,), 2)
            return None
        marching = sum(o["committed"] for o in s["ops"]
                       if o["status"] == "marching" and o["attacker"] == attacker)
        commit = strength if strength is not None else a["strength"] * 0.75
        commit = round(min(commit, a["strength"] - marching), 3)
        if commit <= 0:
            return None
        cmd = self.region_commander(attacker, rid)
        op = {
            "id": f"OP-{s['seq'] + 1:05d}", "type": "assault", "attacker": attacker,
            "defender": defender, "region": rid, "committed": commit,
            "commander": cmd["id"] if cmd else None, "status": "marching",
            "issued": s["day"], "resolve_tick": s["tick"] + OP_MARCH_TICKS,
            "result": None, "observed": rid == self.player_region,
        }
        a["supply"] = max(0, a["supply"] - 12)
        s["ops"].append(op)
        self.emit("operation", f"{a['name']} mounts an assault on {reg['name']}.",
                  rid, (attacker, defender), 2)
        return op

    def _resolve(self, op: dict, r: Rng) -> None:
        s = self.s
        a, d = self.f(op["attacker"]), self.f(op["defender"])
        reg = self.r(op["region"])
        if not a["alive"] or not d["alive"] or reg["owner"] != d["id"]:
            op["status"] = "cancelled"  # target changed hands while marching
            return
        if reg["garrison"] <= 0 and reg["owner"]:
            reg["garrison"] = max(8, reg["value"] * 8)

        cmd = s["cmds"].get(op["commander"]) if op["commander"] else None
        cmd_xp = cmd["experience"] if cmd and cmd["alive"] else 40
        atk = (op["committed"]
               * (0.55 + 0.45 * a["morale"] / 100.0)
               * (0.85 + 0.30 * cmd_xp / 100.0)
               * (0.75 + 0.25 * min(a["supply"], 60) / 60.0)
               * r.roll(0.85, 1.15))
        dfn = (max(reg["garrison"], 8)
               * (1.0 + 0.18 * reg["fort"])
               * (0.55 + 0.45 * d["morale"] / 100.0)
               * (0.90 + 0.20 * min(d["supply"], 60) / 60.0)
               * r.roll(0.90, 1.10))

        if atk > dfn:
            margin = min(0.6, (atk - dfn) / max(atk, 1.0))
            loss_a = op["committed"] * r.roll(0.05, 0.12)
            loss_d = reg["garrison"] * r.roll(0.25, 0.45)
            a["strength"] = max(0, a["strength"] - loss_a)
            d["strength"] = max(0, d["strength"] - loss_d)
            a["manpower"] = max(0, a["manpower"] - int(loss_a * 8))
            d["manpower"] = max(0, d["manpower"] - int(loss_d * 8))
            # ground is taken in stages: a single victory advances a front, it does not
            # erase the defender (see MASTER_ARCHITECTURE 5 "conquest requires capacity")
            gain = int(22 + 12 * margin)
            reg["control"][op["attacker"]] = min(100, reg["control"].get(op["attacker"], 0) + gain)
            reg["control"][op["defender"]] = max(
                0, reg["control"].get(op["defender"], 0) - max(6, gain // 2))
            self._recompute(reg)
            if reg["owner"] == op["attacker"]:
                reg["garrison"] = max(10, reg["value"] * 10)
                reg["last_change"] = s["day"]
                reg["locked_until"] = s["tick"] + OCCUPATION_TICKS
                occupation_cost = op["committed"] * OCCUPATION_STRENGTH_COST
                a["strength"] = round(max(0, a["strength"] - occupation_cost), 3)
                text = f"{a['name']} takes {reg['name']}."
                self.emit("conquest", text, reg["id"], (a["id"], d["id"]), 3)
                if cmd:
                    cmd["experience"] = min(100, cmd["experience"] + 8)
            else:
                reg["garrison"] = max(10, int(reg["garrison"] * 0.7))
                self.emit("battle", f"{a['name']} gains ground in {reg['name']}.",
                          reg["id"], (a["id"], d["id"]), 2)
            op["result"] = "attacker_won"
            reg["garrison"] = max(reg["garrison"], 8)
        else:
            loss_a = op["committed"] * r.roll(0.20, 0.35)
            loss_d = reg["garrison"] * r.roll(0.06, 0.15)
            a["strength"] = max(0, a["strength"] - loss_a)
            d["strength"] = max(0, d["strength"] - loss_d)
            a["manpower"] = max(0, a["manpower"] - int(loss_a * 8))
            reg["control"][op["attacker"]] = max(0, reg["control"].get(op["attacker"], 0) - 18)
            reg["control"][op["defender"]] = min(100, reg["control"].get(op["defender"], 0) + 12)
            a["morale"] = max(0, a["morale"] - 4)
            reg["garrison"] = max(8, int(reg["garrison"] * 0.85))
            self._recompute(reg)
            op["result"] = "defender_won"
            self.emit("battle", f"{a['name']} assault on {reg['name']} was repulsed.",
                      reg["id"], (a["id"], d["id"]), 2)

        for side in (a, d):
            if side["manpower"] <= 0 and side["strength"] <= max(1.0, side.get("peak", 100.0) * 0.04):
                side["alive"] = False
                self.emit("collapse", f"{side['name']} has collapsed.", reg["id"], (side["id"],), 3)

        # commander risk
        if cmd and cmd["alive"] and not cmd.get("protected") and r.f() < 0.07:
            self._kill(cmd["id"], r, f"fell at {reg['name']}")

        op["status"] = "done"
        if len(s["ops"]) > 16:
            s["ops"] = [o for o in s["ops"] if o["status"] != "done"][-16:]
        self._flush(r)

    # --------------------------------------------------------------------- AI

    def _ai_phase(self, r: Rng) -> None:
        s = self.s
        majors = [s["factions"][k] for k in sorted(s["factions"])
                  if s["factions"][k]["major"] and s["factions"][k]["alive"]]
        if not majors:
            return
        top = max(f["strength"] for f in majors) or 1.0
        cd = s.setdefault("cooldowns", {})
        for f in majors:
            if f["strength"] < top * 0.45 or f["supply"] < 25:
                continue
            if cd.get(f["id"], 0) > s["tick"]:
                continue
            if r.f() > f.get("aggr", 0.55):
                continue
            est = f["strength"] * 0.75 * (0.55 + 0.45 * f["morale"] / 100.0)
            targets = []
            for reg in (s["regions"][k] for k in sorted(s["regions"])):
                if reg["id"] == self.player_region:
                    continue
                if reg["owner"] == f["id"] or s["tick"] < reg.get("locked_until", 0):
                    continue
                if not reg["control"].get(f["id"], 0) > 0:
                    # only adjacent pressure
                    touch = any(s["regions"][n]["owner"] == f["id"] for n in reg["neighbours"])
                    if not touch:
                        continue
                enemy_owner = reg["owner"]
                if not enemy_owner or enemy_owner == f["id"]:
                    continue
                def_est = max(reg["garrison"], 8) * (1.0 + 0.18 * reg["fort"])
                if est < def_est * 0.85:
                    continue  # not a feasible objective, look for a weaker one
                targets.append((reg["value"] + reg["control"].get(f["id"], 0) / 50.0, reg, enemy_owner))
            if not targets:
                continue
            targets.sort(key=lambda t: t[0], reverse=True)
            _, reg, enemy = targets[0]
            if self.launch(f["id"], enemy, reg["id"]):
                cd[f["id"]] = s["tick"] + 6

    # -------------------------------------------------------------- succession

    def _kill(self, cid: str, r: Rng, cause: str) -> None:
        c = self.c(cid)
        if not c["alive"]:
            return
        c["alive"] = False
        c["history"].append({"day": self.s["day"], "event": f"died: {cause}"})
        self.emit("death", f"{c['name']} ({self.f(c['faction'])['name']}) {cause}.",
                  c["region"], (c["faction"],), 3)
        self._succession(c, r)

    def _succession(self, dead: dict, r: Rng) -> None:
        fid, tier = dead["faction"], dead["tier"]
        pool = [c for c in self.s["cmds"].values()
                if c["alive"] and c["faction"] == fid and c["id"] != dead["id"]
                and c["tier"] <= tier]
        if not pool:
            n = sum(1 for c in self.s["cmds"].values() if c["faction"] == fid) + 1
            cid = f"{fid}-O{n}"
            nc = {"id": cid, "name": f"Officer {n}", "faction": fid,
                  "tier": max(1, tier - 1), "region": dead["region"], "loyalty": 55,
                  "experience": 55, "alive": True, "superior": dead["superior"],
                  "subs": [], "history": [{"day": self.s["day"], "event": "promoted from the ranks"}]}
            self.s["cmds"][cid] = nc
            self._take_post(nc, dead)
            self.emit("succession", f"{nc['name']} takes command of {self.f(fid)['name']} forces.",
                      dead["region"], (fid,), 3)
            return
        scored = sorted(pool, key=lambda c: (c["loyalty"] * 2 + c["experience"]
                                             + (tier - c["tier"]) * 25 + r.f() * 20), reverse=True)
        heir = scored[0]
        self._take_post(heir, dead)
        heir["loyalty"] = min(100, heir["loyalty"] + 5)
        heir["history"].append({"day": self.s["day"], "event": f"succeeded {dead['name']}"})
        if len(heir["history"]) > 8:
            del heir["history"][0]
        self.emit("succession", f"{heir['name']} succeeds {dead['name']}.", dead["region"],
                  (fid,), 3)

    def _take_post(self, heir: dict, dead: dict) -> None:
        cmds = self.s["cmds"]
        old = cmds.get(heir["superior"])
        if old and heir["id"] in old["subs"]:
            old["subs"].remove(heir["id"])
        heir["tier"] = dead["tier"]
        heir["superior"] = dead["superior"] if dead["superior"] != heir["id"] else None
        boss = cmds.get(heir["superior"])
        if boss:
            boss["subs"] = [x for x in boss["subs"] if x not in (dead["id"], heir["id"])] + [heir["id"]]
        for sid in dead["subs"]:
            if sid != heir["id"] and cmds[sid]["alive"]:
                cmds[sid]["superior"] = heir["id"]
                heir["subs"].append(sid)
        dead["subs"] = []

    # ------------------------------------------------------------ persistence

    def save(self, path: str) -> None:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.s, fh, indent=1)
        os.replace(tmp, path)

    @classmethod
    def load(cls, path: str) -> "World":
        with open(path, encoding="utf-8") as fh:
            st = json.load(fh)
        if st.get("schema", 0) > SCHEMA_VERSION:
            raise ValueError(f"save schema {st['schema']} newer than {SCHEMA_VERSION}")
        # migration hook: if st["schema"] < SCHEMA_VERSION: st = migrate(st)
        w = cls(st)
        for reg in st["regions"].values():
            w._recompute(reg)
        return w

    # ------------------------------------------------------------ presentation

    def snapshot(self) -> dict[str, Any]:
        """Read-only view for the UI layer (never mutated)."""
        return {
            "day": self.s["day"],
            "tick": self.s["tick"],
            "regions": [{"id": r["id"], "name": r["name"], "owner": r["owner"],
                         "contested": r["contested"], "control": dict(r["control"]),
                         "value": r["value"], "garrison": r["garrison"]}
                        for r in self.s["regions"].values()],
            "factions": [{"id": f["id"], "name": f["name"], "strength": f["strength"],
                          "supply": f["supply"], "morale": f["morale"], "alive": f["alive"]}
                         for f in self.s["factions"].values()],
            "events": list(self.s["events"][-20:]),
        }

    def report(self) -> str:
        lines = [f"Day {self.s['day']:.2f}  tick {self.s['tick']}  seq {self.s['seq']}", ""]
        lines.append("REGIONS")
        for r in (self.s["regions"][k] for k in sorted(self.s["regions"])):
            owner = self.f(r["owner"])["name"] if r["owner"] else "uncontrolled"
            tag = " [CONTESTED]" if r["contested"] else ""
            ctrl = " ".join(f"{self.f(k)['id'][:3]}={v}" for k, v in r["control"].items() if v > 0)
            lines.append(f"  {r['name']:<22} {owner:<26} g{r['garrison']:<4} {tag} {ctrl}")
        lines.append("")
        lines.append("FACTIONS")
        for f in sorted(self.s["factions"].values(), key=lambda x: (-x["strength"], x["id"])):
            st = "" if f["alive"] else " [DEAD]"
            lines.append(f"  {f['name']:<28} str {f['strength']:6.1f}  sup {f['supply']:3.0f}  "
                         f"mor {f['morale']:5.1f}{st}")
        return "\n".join(lines)
