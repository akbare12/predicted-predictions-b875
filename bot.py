"""Resolution ladder with a complete-set arb pre-check (predicted.gg).

Family: COMPLETE-SET ARB + RESOLUTION LADDER, second variant. Every run:
1. Quote both sides of each candidate binary from Polymarket Gamma and test
   the complete set: ask(YES) + ask(NO) <= 0.98 would lock in >= 2% at
   resolution. A 1,000-market scan found none (the sum is 1 + spread), so
   this is a guard, not the engine.
2. Build a staggered ladder of strong sides (p 0.85-0.99) that resolve
   inside the race window: a Dec 28 rung, Dec 31 rungs, and two near-certain
   Dec 31 anchors. Rungs settle in sequence; settled cash recycles into
   whichever rungs are still open and unheld on the next run.
This variant weights the anchors heavier and skips the correlated second
export-chip leg. ~25% of equity target, two tranches per rung, hold to
resolution. Stdlib only; key from CT_API_KEY, tag from RACE_COMMIT8.
"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg")
KEY = os.environ["CT_API_KEY"]
TAG = "mf1." + os.environ["RACE_COMMIT8"] + "."
ARB_CEILING = 0.98
MIN_VOLUME_24H = 20000

# (symbol, question, side, max price, rung USD, resolves)
RUNGS = [
    ("ISRAEL_X_IRAN_CEASEFIRE_CONTINUES_THROUG_839407D2_YES.POLYMARKET",
     "Israel x Iran ceasefire continues through December 28?", "yes", 0.975, 1600, "2026-12-29"),
    ("US_STRIKE_ON_CUBA_BY_DECEMBER_31_NO.POLYMARKET",
     "US strike on Cuba by December 31?", "no", 0.89, 2800, "2027-01-01"),
    ("WILL_EXPORT_CONTROL_CHIP_SECURITY_BECOME_6BDA9AA1_NO.POLYMARKET",
     "Will Export-control chip security become law this year?", "no", 0.92, 3000, "2027-01-01"),
    ("MIGUEL_DAZ_CANEL_OUT_AS_LEADER_OF_CUBA_BY_ACF2C3B8_NO.POLYMARKET",
     "Miguel Díaz-Canel out as leader of Cuba by December 31?", "no", 0.95, 2800, "2027-01-01"),
    ("CUBAN_REGIME_FALLS_IN_2026_NO.POLYMARKET",
     "Cuban regime falls by December 31, 2026?", "no", 0.99, 4200, "2027-01-01"),
    ("WILL_NICOLS_MADURO_BE_THE_LEADER_OF_VENE_B71919E5_YES.POLYMARKET",
     "Will Nicolás Maduro be the leader of Venezuela end of 2026?", "yes", 0.995, 3400, "2027-01-01"),
    # January rungs: bought with recycled Dec settlements on later runs,
    # marked at the deadline if still open; distinct themes from wave one.
    ("WILL_THE_FED_INCREASE_INTEREST_RATES_BY_F5594735_YES.POLYMARKET",
     "Will the Fed increase interest rates by 25 bps after the January 2027 meeting?",
     "yes", 0.91, 3600, "2027-01-28"),
    ("ISRAEL_X_IRAN_CEASEFIRE_CONTINUES_THROUG_BF9688CC_YES.POLYMARKET",
     "Israel x Iran ceasefire continues through January 31, 2027?", "yes", 0.82, 3000, "2027-02-01"),
]

seq = 0


def call(method, url, body=None, auth=False):
    headers = {"Content-Type": "application/json", "User-Agent": "ladder-arb/2.0"}
    if auth:
        headers["Authorization"] = "Bearer " + KEY
    data = json.dumps(body).encode() if body else None
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, data=data, method=method, headers=headers)
            with urllib.request.urlopen(req, timeout=45) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as exc:
            text = exc.read().decode(errors="replace")
            if exc.code in (429, 503) and attempt < 4:
                time.sleep(4 + attempt * 3)
                continue
            return {"code": exc.code, "body": text[:400]}
        except Exception:
            if attempt == 4:
                raise
            time.sleep(2 + attempt * 2)


def quote(question):
    url = ("https://gamma-api.polymarket.com/public-search?q="
           + urllib.parse.quote(question) + "&limit_per_type=5")
    for event in call("GET", url).get("events", []):
        for market in event.get("markets", []):
            if market.get("question") == question:
                return market
    return {}


def buy(symbol, usd, price):
    global seq
    seq += 1
    order = {
        "client_order_id": TAG + str(seq),
        "symbol": symbol,
        "asset_class": "prediction",
        "side": "buy",
        "qty": f"{round(usd / price, 2):.2f}",
        "type": "limit",
        "limit_price": f"{price:.3f}".rstrip("0").rstrip("."),
        "time_in_force": "gtc",
    }
    result = call("POST", API + "/v1/orders", order, auth=True)
    print(order["client_order_id"], symbol[:52], order["qty"], "@", order["limit_price"],
          json.dumps(result)[:240], flush=True)
    return result


def main():
    print("account", json.dumps(call("GET", API + "/v1/account", auth=True))[:260], flush=True)
    held = {p["symbol"] for p in call("GET", API + "/v1/positions", auth=True).get("items", [])}
    print("held", sorted(held), flush=True)
    for symbol, question, side, max_price, usd, resolves in sorted(RUNGS, key=lambda r: r[5]):
        market = quote(question)
        bid, ask = market.get("bestBid"), market.get("bestAsk")
        if bid is None or ask is None:
            print("no quote", question, flush=True)
            continue
        complete_set = ask + (1 - bid)
        side_ask = ask if side == "yes" else 1 - bid
        print(f"rung {resolves} {question[:44]} side_ask={side_ask:.3f} "
              f"complete_set={complete_set:.3f} vol24={round(market.get('volume24hr') or 0)}", flush=True)
        if complete_set <= ARB_CEILING:
            print("ARB complete set available", symbol, complete_set, flush=True)
        if symbol in held:
            print("skip held", symbol, flush=True)
            continue
        if (market.get("volume24hr") or 0) < MIN_VOLUME_24H:
            print("skip thin", symbol, flush=True)
            continue
        price = min(max_price, round(side_ask + 0.005, 3))
        if price < 0.80 or price > 0.995:
            print("skip price band", symbol, price, flush=True)
            continue
        # Anchor rungs ladder in three smaller tranches, the rest in two:
        # partial fills against the shown book then average in gradually.
        tranches = 3 if usd >= 3400 else 2
        for _ in range(tranches):
            buy(symbol, usd / tranches, price)
            time.sleep(1)
    print("account after", json.dumps(call("GET", API + "/v1/account", auth=True))[:260], flush=True)


if __name__ == "__main__":
    main()
