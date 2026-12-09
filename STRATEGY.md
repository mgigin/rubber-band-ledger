# RUBBER BAND LEDGER — strategy

Two causal mean-reversion sleeves share one integer pBTC mirror ledger.
No schedule, no lookahead: every decision uses only candles already received
for that asset, orders fill at the next candle open, fees are 0.3% per side.

## Sleeve A — deep dip (ETH, SOL, RAY)

- Signal: z-score of log close against its 96-candle mean is at most -2.0,
  while the absolute deviation from that mean is no worse than -1.0%
  (stretched inside a calm range, not a breakdown).
- Entry: buy 20% of equity; add 20% at z <= -2.5 and z <= -3.0, provided the
  asset is under 60% of equity, total exposure is under 100%, and price is
  not more than 3% below the 96-candle mean.
- New entries also require equity at least 97% of its peak (capital guard)
  and a cooldown after the last sleeve-A exit on that asset.
- Exit: sell the whole position on a 3% trailing stop from the peak close
  since entry, or after 72 steps.

## Sleeve D — calm-regime scalp (RAY only)

- Signal: RSI(32) of log close at most 42, 36-step return volatility at
  most 0.35%, and an up-close confirmation candle.
- Entry: single buy of 20% of equity, only while total exposure is under
  20% and equity is within 0.2% of its peak (lockout after small losses),
  with a cooldown after the last sleeve-D exit.
- Exit: sell the whole position on a 1.2% trailing stop or after 18 steps.
- Rationale: RAY has the largest 15-minute amplitude of the three assets,
  so a calm-regime dip can clear the 0.6% round-trip fee; the volatility
  cap keeps this sleeve out of trending or high-volatility regimes.

## Shared rules

- A position belongs to the sleeve that opened it; the other sleeve does
  not add to or exit it.
- Fallback: if no order has ever been placed by step 240, buy 20% ETH on a
  dip of at least 1% from its 72-candle high, forced at step 256, so the
  entry always has at least one filled trade.
- Deterministic: identical input lines produce identical output lines.
