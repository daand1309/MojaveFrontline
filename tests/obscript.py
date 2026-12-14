"""Run the generated war scripts outside the game, for the subset of ObScript the war uses.

It checks the rules the scripts implement, not that the game compiles them. Unknown lines raise, so a new
construct cannot slip past untested.
"""
import random
import re

import gen_runtime as g

TERM = re.compile(r'AuxVarGetFlt "([^"]+)" 0 player|GetRandomPercent|GetDeadCount (\w+)|GetQuestCompleted (\w+)|(\w+)\.GetDead\b')
SKIP = re.compile(r'(MessageExAlt|WriteStringToFile|r[MA]\.SetMapMarker|rM\.SetMapMarker)')


def expression(text: str) -> str:
    def term(m):
        if m[1]:
            return f"aux.get({m[1]!r}, 0)"
        if m[2]:
            return f"(v.get({m[2]!r}) in dead)"
        if m[4]:
            return f"(v.get({m[4]!r}) in dead)"
        return "False" if m[3] else "rand()"
    return TERM.sub(term, text).replace("&&", " and ").replace("||", " or ")


def translate(source: str) -> str:
    out, depth, names = [], 0, []
    for raw in source.splitlines():
        line = raw.split(";")[0].strip() if '"' not in raw else raw.strip()
        if not line or line.startswith((";", "begin function")) or line == "end":
            continue
        line = re.sub(r"== player\b", "== PLAYER", line)
        line = re.sub(r"player\.GetInWorldspace \w+", "1", re.sub(r"player\.GetDistance \w+", "9999", line))
        word = line.split()[0]
        if word in ("float", "int", "ref"):
            out.append(f"v[{line.split()[1]!r}] = 0")
            continue
        pad = "    " * depth
        if word == "if":
            out.append(f"{pad}if {names_to_v(expression(line[3:]))}:")
            depth += 1
        elif word == "elseif":
            out.append(f"{pad[4:]}elif {names_to_v(expression(line[7:]))}:")
        elif word == "else":
            out.append(f"{pad[4:]}else:")
        elif word == "endif":
            depth -= 1
            continue
        elif m := re.fullmatch(r'let (\w+) := CompileScript "mf\\(\w+)\.txt"', line):
            out.append(f"{pad}v[{m[1]!r}] = {m[2]!r}")
        elif m := re.fullmatch(r"call (\w+)", line):
            out.append(f"{pad}run(v[{m[1]!r}])")
        elif m := re.fullmatch(r'set (\w+) to GetFormFromMod "[^"]+" "(\w+)"', line):
            out.append(f"{pad}v[{m[1]!r}] = {m[2]!r}")
        elif m := re.fullmatch(r'set (\w+) to AuxVarGetRef "([^"]+)" 0 player', line):
            out.append(f"{pad}v[{m[1]!r}] = aux.get({m[2]!r}, 0)")     # nobody is placed unless a test says so
        elif m := re.fullmatch(r"set (\w+) to (\w+)\.GetKiller", line):
            out.append(f"{pad}v[{m[1]!r}] = killers.get(v.get({m[2]!r}), 0)")
        elif re.fullmatch(r"\w+\.(Kill|Resurrect)", line):
            out.append(f"{pad}pass")
        elif m := re.fullmatch(r"set (\w+) to (.+)", line):
            out.append(f"{pad}v[{m[1]!r}] = {names_to_v(expression(m[2]))}")
        elif m := re.fullmatch(r'AuxVarSetFlt "([^"]+)" (.+) 0 player', line):
            out.append(f"{pad}aux[{m[1]!r}] = {names_to_v(expression(m[2]))}")
        elif SKIP.match(line):
            if line.startswith("WriteStringToFile"):
                text, args = line.split('"')[3].replace("%r", ""), line.split('"')[4].split()
                values = "".join(f"v.get({a!r}, 0), " for a in args)
                out.append(f"{pad}log.append({text!r} % ({values}))" if args else f"{pad}log.append({text!r})")
            else:
                out.append(f"{pad}pass")
        else:
            raise ValueError(f"unknown script line: {line}")
        if word == "if" or word in ("elseif", "else"):
            out.append("    " * depth + "pass")
    return "\n".join(out)


def names_to_v(py: str) -> str:
    """Script variables become v[...]; quoted keys and Python words are left alone."""
    def one(m):
        word = m[0]
        if word.startswith(("'", '"')) or word in ("and", "or", "not", "False", "rand", "dead", "in", "PLAYER"):
            return word
        if word in ("aux", "v") or m.string[m.end():m.end() + 1] in ("(", "."):
            return word
        return f"v[{word!r}]"
    return re.sub(r"'[^']*'|\b[A-Za-z_]\w*\b", one, py)


class Game:
    def __init__(self, seed: int = 1, phase: int = 2) -> None:
        self.aux, self.log, self.dead, self.killers = {}, [], set(), {}
        self.random = random.Random(seed)
        self.code = {}
        self.aux["*_MF_Force"] = phase + 1
        for n in range(len(g.chunks())):
            self.run(f"init_{n}")
        self.tick = 0

    def run(self, name: str) -> None:
        if name not in self.code:
            source = g.SCRIPTS[f"user_defined_functions/mf/{name}.txt"]()
            self.code[name] = compile(translate(source), name, "exec")
        exec(self.code[name], {"v": {}, "aux": self.aux, "log": self.log, "dead": self.dead, "run": self.run, "killers": self.killers, "PLAYER": "player",
                               "rand": lambda: self.random.randrange(100)})

    def step(self) -> None:
        self.tick += 1
        self.aux["_MF_Tick"] = self.tick
        self.run("courier")
        self.run("routes")
        self.run("sites")
        self.run("families")
        for n in range(len(g.chunks())):
            self.run(f"supply_{n}")
        for n in range(len(g.chunks())):
            self.run(f"tick_{n}")
        for n in range(len(g.chunks())):
            self.run(f"strike_{n}")
        for n in range(len(g.chunks())):
            self.run(f"build_{n}")
        for n in range(len(g.chunks())):
            self.run(f"intel_{n}")
        for name in g.HUNT_PARTS:
            self.run(name)
        for name in g.MEMORY_PARTS:
            self.run(name)
        for name in g.SUCCESSION_PARTS:
            self.run(name)
        self.run("loyalty")
        self.run("cmd_hq")
        for f in g.FACTIONS:
            self.aux[f"*_MF_C{f}"] = len(self.held(f))

    def play(self, days: int) -> "Game":
        for f in g.FACTIONS:
            self.aux[f"*_MF_C{f}"] = len(self.held(f))
        for _ in range(days * 4):
            self.step()
        return self

    def held(self, faction: int) -> list:
        return [r["name"] for i, r in enumerate(g.REGIONS) if self.aux[f"_MF_O{i}"] == faction]

    def said(self, text: str) -> int:
        return sum(text in line for line in self.log)
