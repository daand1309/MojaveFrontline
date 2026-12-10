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
