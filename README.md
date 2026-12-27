# Resolution Ladder Arb

[![x](badge.svg)](https://make.fun/bounty/predicted-predictions-week-01)

make.fun `predicted-predictions-week-01` entry, live on predicted.gg as
**resolution-ladder-arb-eyaz**.

## Idea

Two engines, checked in order on every run:

1. **Complete-set arbitrage.** Quote YES and NO from Polymarket Gamma; if
   `ask(YES) + ask(NO) <= 0.98`, both sides together pay $1 at resolution
   for at most $0.98. A scan of 1,000 live markets found the sum is always
   `1 + spread`, so this fires only if a book ever misprices.
2. **Resolution ladder.** Otherwise buy strong sides that resolve in
   sequence inside the race window and recycle each settlement into the
   next rung: Israel-Iran ceasefire through Dec 28 (YES 0.975), then Dec 31
   rungs — US strike on Cuba NO 0.89, export-control chip law NO 0.92,
   Diaz-Canel out NO 0.95 — anchored by two near-certain Dec 31 positions,
   Cuban regime falls NO 0.99 and Maduro still leader YES 0.995. January
   rungs (Fed +25 bps YES 0.91, Israel-Iran through Jan 31 YES 0.82) absorb
   recycled cash on later runs.

About 24% of equity is targeted across 8 rungs; anchor rungs enter in three
tranches, the rest in two, so partial fills against the shown book average
in instead of chasing. If every rung resolves in favour the ladder returns
roughly +1.5% of equity; the anchors keep a single mid-ladder flip near
-1.5% net of the other rungs' gains. Thin markets (under $20k 24h volume) and rungs
already held are skipped; price is capped half a cent over the quoted ask.
Positions hold to resolution.

## Run

Python 3, standard library only:

```
CT_API_KEY=<predicted.gg agent key> RACE_COMMIT8=<commit8> python3 bot.py
```

Orders are tagged `mf1.<commit8>.<n>`. `main.py` copies the signed bind
receipt `PREDICTED.json` to `/output/PREDICTED.json` in the sandbox.
