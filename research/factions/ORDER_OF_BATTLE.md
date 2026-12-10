# Order of battle

Names, FormIDs and weapons come from `FalloutNV.esm` (full list: [ACTORS.md](ACTORS.md), from `tools/oob.py`).
Roles, tiers and "how they fight" are design judgement for the mod. "Records" is the number of actor
templates in the game file, **not** a troop count. No soldiers are spawned by the mod yet.

## At a glance

| Faction | Leader | HQ | Places at start | Attack | Posture |
|---|---|---|---|---|---|
| NCR | President Kimball, General Oliver | Hoover Dam | 22 | 34 | holds a wide front, stops at 25 |
| Legion | Caesar, Legate Lanius | Cottonwood Cove (gate to the Fort) | 6 | 42 | strongest attacker, stops at 20 |
| Great Khans | Papa Khan | Red Rock Canyon | 2 | 26 | raids, stops at 7 |
| Powder Gangers | Eddie | NCR Correctional Facility | 6 | 18 | local gang, stops at 10 |
| Fiends | Motor-Runner | South Vegas Ruins East Entrance | 2 | 24 | local gang, stops at 6 |
| House | Mr. House | The Strip | 1 | - | defends |
| Boomers | Pearl | Nellis AFB | 3 | - | defends |
| Brotherhood | Elder McNamara | Hidden Valley | 1 | - | defends |
| Followers | Julie Farkas | Follower's Outpost | 1 | - | defends |
| Remnants | (no single leader) | Remnants Bunker | 1 | - | defends |
| Bright | Jason Bright | REPCONN Test Site | 1 | - | defends |
| Utobitha | Tabitha | Black Mountain | 1 | - | defends |

Independent places (4) and unclaimed ones (2) have no army.

Organisation charts: [NCR](ncr.mermaid) · [Legion](legion.mermaid). Who reports to whom is drawn from the game's story and
design judgement, not from game data.

## NCR
- **Command:** Kimball (13002D) → Gen. Oliver (1300A9) → Col. Moore (1206FC, the Dam), Col. Hsu (0E8992,
  McCarran), Chief Hanlon (104310, rangers).
- **Line:** NCR Trooper (17323C): service rifle, combat knife, grenades. Heavy Trooper (17A2E0): marksman
  carbine, sniper rifle.
- **Elite:** NCR Ranger (17401B): cowboy repeater, .357. Veteran Ranger (17A2F5): anti-materiel rifle, trail
  carbine. **Rear:** Military Police (12B98E).
- **Checkpoint squad:** 4 troopers + 1 ranger.

## Caesar's Legion
- **Command:** Caesar (121FEF) → Legate Lanius (1300AA) → Lucius (11FC9D, guard), Vulpes Inculta (131F77,
  agents), Aurelius of Phoenix (12B512, Cottonwood Cove).
- **Line:** Recruit (1657F8), Prime (174CE2), Veteran (174CE4) Legionary: machetes, throwing spears,
  shotguns, hunting rifles. Led by a Decanus (165813 / 165814 / 17A818).
- **Elite:** Centurion (130BE0), Praetorian Guard (1630C6). **Special:** Assassin (163411), Explorer (14EA07),
  mongrels (16D5B9), Vexillarius (1607DF).
- **Checkpoint squad:** 1 decanus + 3 prime + 1 mongrel.

## Great Khans
- **Command:** Papa Khan (15A936) → Jessup (10C0BE), Regis.
- **Line:** Great Khan (164A02): trail carbine, pistols, shotguns. Great Khan Warrior (1344FF): shotguns.
- **Checkpoint squad:** 3 Khans + 1 warrior.

## Powder Gangers
- **Command:** Eddie (08D0E9, NCRCF); Samuel Cooke (13E4D6) and Joe Cobb (104C67) lead splinters.
- **Line:** Powder Ganger (16BA6B): dynamite, 9mm, batons. Escaped Convict (1411B9). Bodyguard (0E3696).
- **Checkpoint squad:** 4 gangers.

## Fiends
- **Command:** Motor-Runner (0EF3AB); lieutenants Cook-Cook (0F5700), Driver Nephi (0F56FF), Violet (0F56FD).
- **Line:** Fiend (172531): melee records; ranged weapons are not resolved by the extraction.
- **Checkpoint squad:** 4 fiends.

## House
- **Command:** Mr. House. No usable actor record found for him (only `MrHouseOUTDATED`).
- **Units:** Securitron Mk I (177186), Mk II (1787EC, missiles; the upgrade is a late-game state), Gatekeeper.
- **Checkpoint squad:** 3 Mk I.

## Boomers
- **Command:** Pearl (0FED43) → Loyal (0FED42). **Units:** Boomer (10A0D4), Boomer Guard (0FF802, missiles).
- **Posture:** never leave Nellis; artillery is their defence.

## Brotherhood of Steel
- **Command:** Elder McNamara (0E2F84) → Head Paladin Hardin (0E2F85).
- **Units:** Paladin (1632C9), Knight (0A41AC), Initiate (0E27EB), Scribe (161888): energy weapons, gauss.
- **Posture:** hidden; no checkpoints.

## Followers of the Apocalypse
- **Command:** Julie Farkas (10C682). **Units:** Followers Guard (15A81C): shotguns, rifles; Doctor (15A81E).
- **Posture:** neutral aid; never attack.

## Enclave Remnants, Bright Followers, Utobitha
- **Remnants:** Daisy Whitman, Doctor Henry, Judah Kreger, Orion Moreno: individuals, not an army.
- **Bright:** Jason Bright (1428ED), Chris Haversam; Bright Follower (08178C): laser pistols.
- **Utobitha:** Tabitha (0E60F1); Nightkin (0E9492), Nightkin Sniper (167EEF): missile launchers, rifles.

## Before soldiers are spawned
- **Do not spawn the named people above.** They are unique quest actors; copies or deaths break quests.
- The line-unit FormIDs are one sample each of many templates. Each needs checking in game for faction,
  behaviour toward the player, and respawn; a leveled spawn list may suit better.
- The extraction matches factions by editor-id pattern, so ACTORS.md also holds disguises and civilians
  (for example Brotherhood paladins under NCR).
- Spawned actors persist in saves. Use a test save.
