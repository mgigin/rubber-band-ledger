#!/usr/bin/env python3
"""RUBBER BAND LEDGER v2 - two causal mean-reversion sleeves.

Sleeve A (deep dip, all assets): z-score of log close vs SMA96 <= -2 while
the absolute deviation stays inside a calm range; staged 20% buys, trailing
exit. Sleeve D (scalp, RAY only): RSI32 dip in a low-volatility regime with
an equity lockout; single 20% position, fast trailing exit. A fallback buy
guarantees at least one filled trade. Integer pBTC mirror ledger.
"""
import sys
import json
import math

SCALE = 10 ** 12
ASSETS = ("ETH", "SOL", "RAY")

# Sleeve A parameters
A_LOOKBACK = 96
A_Z_ENTRY = -2.0
A_GUARD = 0.010
A_TRAIL = 0.03
A_MAXHOLD = 72
A_CAP_ASSET = 0.60
A_CAP_TOTAL = 1.00
A_COOLDOWN = 4

# Sleeve D parameters
D_RSI_LEN = 32
D_RSI_ENTRY = 42.0
D_VOL_LEN = 36
D_VOL_CAP = 0.0035
D_LOCK = 0.002
D_TRAIL = 0.012
D_MAXHOLD = 18
D_COOLDOWN = 12


class AssetState:
    __slots__ = ("closes", "qty", "owner", "tranches", "entry_step",
                 "peak_price", "last_sell_a", "last_sell_d", "pending")

    def __init__(self):
        self.closes = []
        self.qty = 0
        self.owner = None
        self.tranches = 0
        self.entry_step = None
        self.peak_price = None
        self.last_sell_a = -10 ** 9
        self.last_sell_d = -10 ** 9
        self.pending = None  # (side, amount) filling at next open of this asset


def main():
    states = {a: AssetState() for a in ASSETS}
    cash = SCALE
    latest = {}
    peak_equity = SCALE
    ever_ordered = False
    first_t = None

    def equity():
        total = cash
        for a in ASSETS:
            if states[a].qty and a in latest:
                total += states[a].qty * latest[a] // SCALE
        return total

    def exposure_frac():
        e = equity()
        if e <= 0:
            return 0.0
        held = 0
        for a in ASSETS:
            if states[a].qty and a in latest:
                held += states[a].qty * latest[a] // SCALE
            if states[a].pending and states[a].pending[0] == "buy":
                held += states[a].pending[1]
        return held / e

    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
            asset = msg["asset"]
            open_px = int(msg["open"])
            close_px = int(msg["close"])
            t = int(msg["t"])
        except Exception:
            out.write('{"action":"hold"}\n')
            out.flush()
            continue
        if asset not in states:
            out.write('{"action":"hold"}\n')
            out.flush()
            continue
        if first_t is None:
            first_t = t
        step = round((t - first_t) / 900000)
        st = states[asset]

        # Fill pending order for this asset at this candle's open.
        if st.pending is not None:
            side, amount = st.pending
            st.pending = None
            if side == "buy":
                if amount <= cash and open_px > 0:
                    qty = (amount * 9970 // 10000) * SCALE // open_px
                    if qty > 0:
                        cash -= amount
                        st.qty += qty
            else:
                qty = min(amount, st.qty)
                if qty > 0:
                    st.qty -= qty
                    cash += (qty * open_px // SCALE) * 9970 // 10000

        st.closes.append(close_px)
        latest[asset] = close_px
        e = equity()
        if e > peak_equity:
            peak_equity = e
        pos_frac = (st.qty * close_px // SCALE) / e if e > 0 else 0.0
        action = {"action": "hold"}

        def place_buy(pct):
            nonlocal ever_ordered
            spend = e * pct // 100
            reserved = sum(s.pending[1] for s in states.values()
                           if s.pending and s.pending[0] == "buy")
            if spend > 0 and spend <= cash - reserved:
                st.pending = ("buy", spend)
                ever_ordered = True
                return {"action": "buy", "pct": pct}
            return {"action": "hold"}

        def place_sell_all():
            pct = min(100, max(20, math.ceil(100 * pos_frac)))
            qty = min(st.qty, (e * pct // 100) * SCALE // close_px)
            if qty > 0:
                st.pending = ("sell", qty)
                return {"action": "sell", "pct": pct}
            return {"action": "hold"}

        if st.owner == "D":
            st.peak_price = max(st.peak_price or close_px, close_px)
            if (close_px < st.peak_price * (1 - D_TRAIL)
                    or step - (st.entry_step or step) >= D_MAXHOLD):
                action = place_sell_all()
                st.owner = None
                st.tranches = 0
                st.entry_step = None
                st.peak_price = None
                st.last_sell_d = step + 1
        elif st.owner == "A":
            st.peak_price = max(st.peak_price or close_px, close_px)
            if (close_px < st.peak_price * (1 - A_TRAIL)
                    or step - (st.entry_step or step) >= A_MAXHOLD):
                action = place_sell_all()
                st.owner = None
                st.tranches = 0
                st.entry_step = None
                st.peak_price = None
                st.last_sell_a = step + 1
            elif len(st.closes) >= A_LOOKBACK:
                lp = [math.log(c) for c in st.closes[-A_LOOKBACK:]]
                mu = sum(lp) / A_LOOKBACK
                sd = (sum((x - mu) ** 2 for x in lp) / A_LOOKBACK) ** 0.5 or 1e-9
                z = (lp[-1] - mu) / sd
                if (z <= A_Z_ENTRY - 0.5 * st.tranches
                        and lp[-1] - mu >= -0.03
                        and pos_frac < A_CAP_ASSET
                        and exposure_frac() < A_CAP_TOTAL):
                    action = place_buy(20)
                    if action["action"] == "buy":
                        st.tranches += 1
        else:
            # Fallback eligibility buy.
            if asset == "ETH" and not ever_ordered:
                if step >= 256 or (step >= 240 and len(st.closes) >= 72
                                   and close_px <= 0.99 * max(st.closes[-72:])):
                    action = place_buy(20)
                    if action["action"] == "buy":
                        st.owner = "A"
                        st.tranches = 1
                        st.entry_step = step + 1
                        st.peak_price = close_px
            # Sleeve A entry.
            if action["action"] == "hold" and len(st.closes) >= A_LOOKBACK:
                if (exposure_frac() < A_CAP_TOTAL
                        and step - st.last_sell_a > A_COOLDOWN
                        and e >= 0.97 * peak_equity):
                    lp = [math.log(c) for c in st.closes[-A_LOOKBACK:]]
                    mu = sum(lp) / A_LOOKBACK
                    sd = (sum((x - mu) ** 2 for x in lp) / A_LOOKBACK) ** 0.5 or 1e-9
                    z = (lp[-1] - mu) / sd
                    if z <= A_Z_ENTRY and lp[-1] - mu >= -A_GUARD:
                        action = place_buy(20)
                        if action["action"] == "buy":
                            st.owner = "A"
                            st.tranches = 1
                            st.entry_step = step + 1
                            st.peak_price = close_px
            # Sleeve D entry (RAY scalp).
            if action["action"] == "hold" and asset == "RAY":
                need = max(D_RSI_LEN + 1, D_VOL_LEN + 1)
                if (len(st.closes) >= need
                        and exposure_frac() < 0.20
                        and step - st.last_sell_d > D_COOLDOWN
                        and e >= (1 - D_LOCK) * peak_equity
                        and st.closes[-1] > st.closes[-2]):
                    lp = [math.log(c) for c in st.closes]
                    diffs = [lp[k] - lp[k - 1]
                             for k in range(len(lp) - D_RSI_LEN, len(lp))]
                    gain = sum(max(d, 0.0) for d in diffs)
                    loss = sum(max(-d, 0.0) for d in diffs)
                    rsi = 100.0 if loss == 0 else 100 - 100 / (1 + gain / loss)
                    rets = [lp[k] - lp[k - 1]
                            for k in range(len(lp) - D_VOL_LEN, len(lp))]
                    m = sum(rets) / len(rets)
                    vol = (sum((x - m) ** 2 for x in rets) / len(rets)) ** 0.5
                    if rsi <= D_RSI_ENTRY and vol <= D_VOL_CAP:
                        action = place_buy(20)
                        if action["action"] == "buy":
                            st.owner = "D"
                            st.tranches = 1
                            st.entry_step = step + 1
                            st.peak_price = close_px

        out.write(json.dumps(action, separators=(",", ":")) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
