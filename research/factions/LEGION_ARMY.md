# Caesar's Legion

Chart: [legion.mermaid](legion.mermaid). Region map: `python3 tools/region_map.py`. The names are characters in the
game; who commands whom beyond what the game shows is design.

## Two armies

- **The main host** under Legate Lanius stays at The Fort (120 men, 80 at the Legate's Camp). It takes no part in
  the Mojave fighting: it is waiting to attack the Dam.
- **The Mojave detachment** is small, led by veterans and filled with recruits. This is the army that fights.

## Regions

| Region | Commander | Where they operate from |
|---|---|---|
| Across the river | Legate Lanius | The Fort (the main host, no orders) |
| Southern raiding ground | Aurelius of Phoenix | Cottonwood Cove, Legion Raid Camp, Nipton |
| Colorado front | Dead Sea | Nelson, Techatticup Mine |
| Behind NCR lines | Vulpes Inculta | no ground; agents on the NCR supply road |

## How it fights

| | Strength | Weakness |
|---|---|---|
| Orders | Good officers who rarely sit on an order | No radios: runners are slow, and some never arrive |
| Men | Throws manpower at a problem; takes captives | Recruits fight badly, and Legion arms are inferior |
| War | Hit-and-run raids that bleed garrisons and burn supplies | Takes ground only with a giant wave |

Numbers are in `tools/gen_runtime.py` (`STRIKE`, `WAVE`, `WAVE_MEN`, `RECRUIT`, `TECH`, `RUNNER`).
