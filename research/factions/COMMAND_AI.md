# Commander AI

Rules: `sim/command.py` (reference). In-game scripts: `tools/gen_runtime.py`. Watch the reference fight: `python3 -m sim.command --days 20`. Region map: `python3 tools/region_map.py`.

## Chain of command

| Who | Does |
|---|---|
| Faction leader (Oliver, Caesar) | Reads each region's report and picks one directive: **defend**, **attack** or **fortify** |
| Region commander (colonel, Legate) | Reports spare men, the most exposed place and the cheapest target; passes the directive to a company |
| Company commander (captain) | Carries it out from the three places of the company's sector |

The leader defends if any place is outnumbered, otherwise attacks if a company is clearly stronger than its
target (one offensive at a time), otherwise fortifies. New recruits arrive daily into a pool that defending and
fortifying spend.

## NCR regions

| Region | Colonel | Companies (captain) |
|---|---|---|
| Dam and Lake | Moore | Finch, Gorman, Gilles |
| The Strip and North | Hsu | Abbott, Heffernan, Jinx |
| Colorado Front | Everett | Acosta, Berryman, Caffrey |
| Southern Road | Gatlin | Conley, Devlin |

Every place on the war map belongs to exactly one region. A company's three places include ones the enemy
holds: those are its objectives.

## The NCR's weakness

- Each link takes 2 ticks (12 hours), the Legion 1; every 12 places held adds a tick for everyone.
- General Oliver holds council every 2 days, Caesar every day.
- NCR officer skill is 15-55, Legion 70-95. A poor officer sits on messages and botches orders: half the men never
  get the word, the wrong place is reinforced, or nothing gets fortified.
- Reports are old by the time the leader reads them, so some orders arrive stale.

## In the game

- A war tick is 6 game hours. Orders are logged to `mf_ops.log`; Oliver's attack and defend orders also pop up.
- At standstill nobody attacks, but both armies still defend and fortify.
- A dead officer in the chain adds a day to every message that has to pass through that post.
- HQs and quest homes stay protected: The Fort cannot be taken while Caesar or Lanius lives.
- Differences from the reference: garrisons still refill slowly to their starting size, the Legion also sends
  small raiding parties (8% of the old raid chance), and the Khans, Powder Gangers and Fiends raid as before.

## Stores and supply routes (NCR and Legion)

| Store | How it moves |
|---|---|
| Manpower at home | NCR 600, +4 a day. Nobody is called up until the war leaves standstill |
| Waiting at the gate | New men arrive here (at most 60). NCR gate: **Mojave Outpost**. Legion gate: The Fort |
| Recruits | Men who reached the depot (Camp McCarran) and can be sent to a company; at most 80 |
| Supplies | Arrive through the gate, less for every place cut off; eaten daily; attacking costs 40, fortifying 20 |
| Morale | +4 a victory, -5 a lost place, -4 a repulse; falls when supplies run out or many places are cut off |

- **Supply routes** run outward from the gate (`ROUTES` in `tools/gen_runtime.py`). Lose a place on one and
  everything past it is cut off: no refill, no recruits, weaker defence.
- **Morale check:** a company ordered to attack can refuse to move. Morale also weighs on every fight.
- **The leader manages:** no offensive below 40 supplies or 35 morale, a reserve is kept back before
  fortifying, the road home (Mojave Outpost, Primm, Sloan, McCarran) stays fully garrisoned and dug in, and
  retaking it comes before anything else, using the men stuck at the gate.
- F10 shows each army's stores; the dashboard draws the routes (red where cut).

Headless runs of open war over 60 days (24 seeds): the NCR ends with 9-19 of its 22 places (typically 16) and
the Legion goes from 7 to 8-18. These numbers
come from `tests/obscript.py`, not from the game.

## Not done

- Not yet seen compiling or running in the game.
- The Strip, the Boomers and other neutrals are never targeted. Only the NCR and the Legion have a chain of command.
