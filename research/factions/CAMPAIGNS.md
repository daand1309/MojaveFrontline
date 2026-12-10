# War-game campaigns, 2026-12-11

Oliver against Caesar, open war, 90 days, 20 seeds per campaign, medians (`python3 tools/campaign.py`). Headless:
this measures the war's rules, not the game. Each campaign was run after the change named in its column.

| | 1: as found | 2: ignore the waiting host | 3: defend real shortfalls only | 4: no unaffordable orders | 5: raids can be beaten off | 6: captain works, colonel authority |
|---|---|---|---|---|---|---|
| NCR places (of 22 at start) | 13.5 | 15.5 | 16 | 15.5 | 16 | 16 |
| Legion places | 10 | 8.5 | 8.5 | 8.5 | 8 | 8 |
| NCR men sent to defend | 688 | 425 | 404 | 421 | 539 | 609 |
| NCR dead | 962 | 898 | 903 | 906 | 831 | 754 |
| Legion dead | 168 | 118 | 120 | 136 | 460 | 637 |
| Legion raids that landed | 211 | 233 | 237 | 234 | 164 | 134 |

- **Tried and undone:** letting Oliver ride out bigger shortfalls so he would attack more. He did not.
- **Still open:** the NCR wins about two attacks per war and neither army ever loses one it starts.

## Second round (with captains' works and colonels' authority)

| Campaign | NCR attacks won / lost | NCR places | NCR dead | Tweak made after it | Kept? |
|---|---|---|---|---|---|
| 1 | 2 / 0 | 16 | 754 | half the recruits march with an NCR attack | yes: attacks doubled |
| 2 | 4 / 0 | 16 | 802 | Oliver attacks at 1.1 to 1 instead of 1.35 | yes: 17 places, some attacks fail |
| 3 | 4 / 1 | 17 | 792 | Legion waves at 1.8 to 1 instead of 2.5 | no: changed nothing |
| 4 | 4 / 1 | 17 | 792 | Legion waves aim at the strongest point they can break | no: changed nothing |
| 5 | 4 / 1 | 17 | 792 | captains build watch posts before checkpoints | no: worse (3 attacks, 16 places) |

The game keeps the rules measured in campaign 3. Legion places stay at 8 and its two waves per war always win: with
100 massed recruits against a small post the odds never matter.

## Third round (2026-12-11): nothing kept

| Campaign | Tweak tried | Result | 
|---|---|---|
| 1 | field works make a post harder to storm, for any attacker | no real change |
| 2 | NCR posts fight gangs at 1.3x | no real change (16.5 places) |
| 3 | captains build where an enemy is next door first | worse: 16 places |
| 4 | retake the NCR's own ground first | same places, twice the failed attacks |
| 5 | a watch post rushes recruits up against a wave | no change; waves still never fail |

What decides the numbers, and was not changed: gangs take NCR ground far more often than the Legion does (77
losses against 20 over ten wars). Ranger Station Foxtrot, Sloan and Aerotech Office Park fall bare, and Foxtrot
belongs to no company, so nobody looks after it.

## Rebalance: NCR holds its ground, Legion turns to terror (2026-12-11)

Changes: Ranger Station Foxtrot has a company; gangs mostly harass; NCR soldiers hold better against gangs; Legion
terror raids and ranger strikes; waves need 150 men; NCR replacements 10 a day and deliveries 50.

| Open war, medians | NCR places (start 22) | Legion places (start 7) |
|---|---|---|
| before, 90 days | 17 | 8 |
| after, 90 days (20 seeds) | 22 | 7 |
| after, 270 days (10 seeds) | 18 | 7 |
