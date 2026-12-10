# BLOCKERS

## B-01 — Runtime not testable by the agent (OPEN)
The game and `FalloutNV.esm` exist at `~/games/Fallout - New Vegas` (read-only use). xNVSE and JIP LN are not
installed there, and running the game needs a person. Needed: a game copy with both, and the `runtime/` probe run.

## B-02 — Vision (CLOSED as a blocker)
The manager model can read images; no screenshots exist yet.

## B-03 — ESM data (CLOSED)
`tools/esm.py` reads the master file directly.
