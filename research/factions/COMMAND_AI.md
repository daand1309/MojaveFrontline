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

The game scripts (`tools/gen_runtime.py`) are now the full rules; `sim/command.py` is the earlier prototype of the
chain of command.

- A war tick is 6 game hours. Orders are logged to `mf_ops.log`; Oliver's attack orders also pop up.
- **Colonels** act on their own for their own ground: defend, fortify and (Legion) raid. Only an offensive, and
  winning back a road post, goes up to the leader. Captains carry out what the colonel passes down.
- **NCR captains** also put up field works on their own, if stores allow and they get round to it. A *checkpoint*
  (road posts, 10 supplies) protects the wagons and helps beat off raids; a *watch post* (5 supplies) helps beat off
  raids on that place and its neighbours. Both are lost with the place. In the world a
  checkpoint is sandbags and barriers across the road with the NCR flag, and a watch post a guard tower and fire
  (`tools/works.py` lays them out; places that already have forts, and Hoover Dam, get none). Nobody is posted
  there yet.
- Any raid can be beaten off (20%, more with fortification and works), which costs the raiders their men.
- At standstill nobody attacks or raids, but both armies still defend and fortify.
- A dead officer in the chain adds a day to every message that has to pass through that post.
- HQs and quest homes stay protected: The Fort cannot be taken while Caesar or Lanius lives.
- Khans, Powder Gangers and Fiends raid as before. They cannot take Mojave Outpost.

## Stores and supply (NCR and Legion)

| Store | How it moves |
|---|---|
| Manpower at home | NCR 600 (+10 a day), Legion 900 (+12). The NCR calls nobody up until the war starts |
| Waiting at the gate | New men arrive here (at most 60). NCR gate: **Mojave Outpost**. Legion gate: The Fort |
| Recruits | Men at the depot (Camp McCarran / The Fort), ready for a company; 80 NCR, 160 Legion |
| Supplies | Arrive through the gate, eaten daily; attacking costs 40, fortifying 20 |
| Morale | Rises with victories, falls with lost places, repulses, raids and empty stores |

- **The NCR's long road.** Deathclaws hold the short road past Sloan, so convoys go Mojave Outpost, Nipton, Camp
  Searchlight, Novac, HELIOS One, El Dorado, 188, McCarran. Nipton and Novac are in Legion country: convoys push
  through, losing 30% for each one an enemy holds. Losing any other place on a road cuts off everything past it.
- **Nipton** is already burned out, but the map shows it as NCR until you get close. Then it is marked destroyed,
  the NCR loses heart, and both armies may fight over the ruins.
- **Morale check:** a company ordered to attack can refuse to move.
- **The leader manages:** no offensive below 40 supplies or 35 morale, supplies kept back before fortifying, the
  road posts fully garrisoned and dug in, and retaking one comes first.
- F10 shows each army's stores; the dashboard draws the roads (orange through enemy hands, red where cut).

## The covert war

Nobody has a big army in the Mojave, so much of the fighting is not about taking ground.

- **Legion terror:** one raid in four that lands leaves crosses behind: NCR morale falls and the Legion drags off
  recruits. Waves need 150 massed recruits, so there is about one in a 90-day war.
- **Gangs** harass the NCR's back lines (Fiends around McCarran, Khans in the hills, Powder Gangers on the south road).
  They storm an NCR post only now and then.
- **NCR rangers** hit Legion posts outside the main host, so the Legion has to keep every one manned.
- A raid, a gang strike or a ranger strike bleeds a post and leaves.

## The Legion

See [LEGION_ARMY.md](LEGION_ARMY.md). Its main host waits at The Fort. The Mojave detachment fights with
hit-and-run and terror raids that take no ground, assaults only in a giant wave of recruits, sends orders by runner (slow,
sometimes lost) and has inferior arms.

`python3 tools/campaign.py` fights 20 headless wars of 90 days and reports both commanders; see
[CAMPAIGNS.md](CAMPAIGNS.md). These numbers come from `tests/obscript.py`, not from the game.

## Not done

- Not yet seen compiling or running in the game.
- The Strip, the Boomers and other neutrals are never targeted. Only the NCR and the Legion have a chain of command.

## Officer hunters
Oliver has two NCR ranger teams, Caesar two squads of frumentarii. Each war tick a ready team may kill an officer on
an enemy commander's staff: that command's orders are slower for 3 days and its army loses a little morale. A team
that does not come back is replaced after 4 days. Needs a living leader, skirmishes or war, and raids not set to Off.
When the player is more than 5000 units away, one of our own officers on that staff also dies: an NCR platoon
lieutenant, or a Legion decanus (Cassius, Titus, Marius, Brutus). Never a character from the game itself; a test
checks it. The same person comes back after 3 days. No hunter squad is seen yet.

## Intel (NCR and Legion)

Commanders no longer read the enemy's garrisons. Each war tick, for every hostile place that borders an army's own ground,
its scouts see the place with a chance (NCR 35%, Legion 60% per tick) and record the real garrison and the tick
(`_MF_I<army>K<place>`, `_MF_I<army>T<place>`). Colonels and captains price targets and measure threats from that record,
which goes stale, and assume 20 men at a place that has never been seen. Fights and raids use the real numbers, so a
commander who attacks on old news can walk into a reinforced garrison. Not done: Vulpes's frumentarii seeing the NCR's road
from inside, scouts that can be caught, intel that spreads between regions, or minor factions (they decide by odds, not by report).

## The officers' own minds (NCR and Legion)

Mod design, not game data. Each colonel has ambition, duty and a starting loyalty to the leader (`TRAITS` in
`tools/gen_runtime.py`): Moore 60/55/55, Hsu 20/90/25, Everett 80/35/40, Gatlin 65/40/45, Aurelius 80/60/75, Dead Sea 75/65/75.

- **Freelance attack:** at a council, a colonel who is strong enough for his best target attacks without the leader's leave
  with a chance of ambition x (100 - loyalty) x (100 - duty) / 15,000 percent (Legion / 20,000, plus how far he trails the other
  branch in Caesar's favour). It still needs stores and morale, and never happens at standstill.
- **Order lapses:** a leader's directive is let lapse with a chance of (100 - loyalty) x (100 - duty) / 250 percent. Hsu
  despises Oliver (loyalty 25) but duty 90 keeps it near 3%; Everett's is about 15%.
- **Loyalty moves:** -4 for each place the region loses, +2 for each it gains, a pull of 1 a tick back to the base, and -1 a
  tick while the NCR's stores are almost empty (under 5).
- **Keeping them happy:** every day, if the least loyal NCR colonel is below 30 and the NCR has 5 supplies to spare, Oliver
  pays 5 supplies for +15 loyalty.
- **Legion favour:** each branch gains favour for places won and loses it for places lost, fading a point in a quarter of ticks. A branch
  that trails by more than 5 takes 2 men from the leading branch's biggest post (8% a tick).

Not built: Lanius, Vulpes and the Praetorian as branches of their own (the engine has two Legion regions, so the rivalry is
thin), officers who defect or are replaced, promotions, and any of this for the minor factions.

**Lanius and Vulpes:** Legate Lanius is a third Legion command (the main host at The Fort and the Legate's Camp). It prices no
target but an HQ, so it only ever goes for Hoover Dam, and only when the story lets that battle begin. Vulpes is not a command:
while he lives his frumentarii report the NCR's road places from inside (40% a tick), and each report raises their standing with
Caesar, which the field branches try to match.

## Successors

When a named officer of a command dies for good, orders stall for the usual 12 ticks (3 days) and then a named living officer
takes the post: a colonel's goes to the most skilled living captain of that command; a captain's to the lieutenant or decanus
this mod posted on their ground. The heir has their own skill (50-99, rolled once), and a new colonel starts without the old
one's grudge. If the heir dies, the next in line follows; with nobody left the command stays stalled. Heirs are kept in the
save. An officer killed by the war's own hunter teams is only "short" for a while, as before.

Limits: the heir keeps the command's ambition and duty. Legate Lanius's and Dead Sea's stand-ins have no body in the game and
cannot die. The heir's character in the world does not change rank, clothes or dialogue.

## Enemy memory

A company remembers its people the Courier killed. Soldiers are counted when their post is cleared, lieutenants at the next
war tick; only the mod's own people count, and only kills by the Courier (not by a companion). At 5 dead (a lieutenant counts
as 5) the company calls 10 recruits to the place where it last lost men, if the army has them. The total never fades and shows
in the F8 log. The memory belongs to the company, so a successor inherits it.

Not yet: rivals who change tactics, hunt the Courier or speak about it. Casino guards' employers have no company and forget.
