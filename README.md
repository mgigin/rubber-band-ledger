# RUBBER BAND LEDGER — FADE THE STRETCH, KEEP THE BTC

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/mgigin/rubber-band-ledger/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/mgigin/rubber-band-ledger/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A causal mean-reversion bot for the BTC Ledger bounty: it trades ETH,
SOL and RAY against BTC on 15-minute candles and is scored on final
BTC times one minus worst drawdown.

Two sleeves share one integer pBTC mirror ledger. Sleeve A buys deep
z-score dips inside calm ranges and exits on a trailing stop; sleeve D
scalps calm-regime RAY dips under a volatility cap. No schedule, no
lookahead — every decision uses only candles already received. See
STRATEGY.md for the full rules.

Practice window (official grade-local): score 1.0663, final 1.0793 BTC,
worst drawdown 1.21%, 11 trades.

Run: `python3.13 main.py` — reads one JSON candle per line on stdin,
answers one JSON decision per line on stdout.
