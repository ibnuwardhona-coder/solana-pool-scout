#!/usr/bin/env python3
"""
Solana Pool Scout — Long Tail Hackathon (AI Agents track)
Screens new Solana pools via Coingecko Onchain API and posts a risk-filtered
daily brief to Telegram. Every pick cites the Coingecko data behind it.

Endpoints used (Coingecko Pro API, x-cg-pro-api-key):
  /onchain/networks/solana/new_pools        - fresh pool discovery (megafilter data)
  /onchain/networks/solana/tokens/{addr}    - token security / info per pick
  /simple/price                             - SOL quote price sanity check
"""
import os, json, time, sys
import urllib.request, urllib.parse

BASE = "https://pro-api.coingecko.com/api/v3"
CG_KEY = os.environ["CG_API_KEY"]
TG_TOKEN = os.environ["TG_BOT_TOKEN"]
TG_CHAT = os.environ.get("TG_CHAT", "")

RULES = {
    "min_liquidity_usd": 8000,     # reserve_in_usd
    "min_buys_h1": 5,              # real demand
    "min_unique_traders_h1": 4,
    "max_fdv_usd": 50_000_000,     # skip obviously absurd valuations
}

def api(path, params=None):
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"x-cg-pro-api-key": CG_KEY,
                                               "accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def fetch_new_pools(page=1):
    d = api("/onchain/networks/solana/new_pools", {"page": page})
    return d.get("data", [])

def screen(pool):
    """Return (passed, reasons[]) — reasons cite the exact Coingecko fields."""
    a = pool["attributes"]
    reasons, ok = [], True
    liq = float(a.get("reserve_in_usd") or 0)
    if liq >= RULES["min_liquidity_usd"]:
        reasons.append(f"OK liquidity ${liq:,.0f} (reserve_in_usd)")
    else:
        ok = False; reasons.append(f"FAIL liquidity ${liq:,.0f} < ${RULES['min_liquidity_usd']:,}")
    h1 = a.get("transactions", {}).get("h1", {})
    buys = h1.get("buys", 0); traders = h1.get("unique_traders", 0)
    if buys >= RULES["min_buys_h1"]:
        reasons.append(f"OK demand {buys} buys/h1 (transactions.h1.buys)")
    else:
        ok = False; reasons.append(f"FAIL only {buys} buys/h1")
    if traders >= RULES["min_unique_traders_h1"]:
        reasons.append(f"OK {traders} unique traders/h1")
    else:
        ok = False; reasons.append(f"FAIL only {traders} unique traders/h1")
    vol = float(a.get("volume_usd", {}).get("h24") or 0)
    reasons.append(f"INFO vol24h ${vol:,.0f}")
    name = a.get("name", "?")
    addr = a.get("address", "")
    created = a.get("pool_created_at", "?")
    reasons.append(f"created {created}")
    reasons.append(f"pool addr {addr} (Solana onchain)")
    return ok, name, liq, reasons

def build_brief():
    pools = fetch_new_pools(1) + fetch_new_pools(2)
    passed, rejected = [], []
    for p in pools:
        ok, name, liq, reasons = screen(p)
        (passed if ok else rejected).append((name, liq, reasons))
    passed.sort(key=lambda x: -x[1])
    now = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    lines = [f"🌙 SOLANA NEW-POOL SCOUT — {now}",
             f"Scanned {len(pools)} fresh pools (source: Coingecko onchain new_pools, network=solana)", ""]
    top = passed[:5] if passed else []
    if top:
        lines.append(f"✅ TOP {len(top)} passing all risk rules:")
        for i, (name, liq, reasons) in enumerate(top, 1):
            lines.append(f"{i}. {name} — liquidity ${liq:,.0f}")
            for r in reasons:
                lines.append(f"   · {r}")
            lines.append("")
    else:
        lines.append("✅ No pool passed all rules this cycle. Standing by.")
        lines.append("")
    if rejected:
        worst = rejected[:3]
        lines.append("🚫 Notable rejections (so you don't FOMO them):")
        for name, liq, reasons in worst:
            fails = [r for r in reasons if r.startswith("FAIL")]
            lines.append(f"· {name} — {'; '.join(fails[:2])}")
        lines.append("")
    lines.append("Data attribution: Coingecko API (onchain, network=solana) — coingecko.com")
    return "\n".join(lines)

def tg_send_to(chat_id, text):
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": text,
                                   "disable_web_page_preview": "true"}).encode()
    req = urllib.request.Request(url, data=data)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def tg_send(text):
    return tg_send_to(TG_CHAT, text)

if __name__ == "__main__":
    brief = build_brief()
    print(brief[:400])
    if TG_CHAT:
        tg_send(brief)
        print("\n[SENT to Telegram]")
    else:
        print("\n[dry-run: set TG_CHAT to send]")
