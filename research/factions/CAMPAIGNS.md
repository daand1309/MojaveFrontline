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
