#!/usr/bin/env python3
"""
Telegram bot service for Solana Pool Scout.
Commands: /scan (on-demand brief), /rules (show risk rules), /about.
Cron loop: auto-brief every 6 hours when run with --cron.
"""
import os, sys, json, time, threading
import urllib.request, urllib.parse

sys.path.insert(0, os.path.dirname(__file__))
from scout import build_brief, RULES, tg_send, api

TG_TOKEN = os.environ["TG_BOT_TOKEN"]
OFFSET_FILE = os.path.join(os.path.dirname(__file__), ".offset")

def tg(method, **kw):
    url = f"https://api.telegram.org/bot{TG_TOKEN}/{method}"
    data = urllib.parse.urlencode(kw).encode()
    req = urllib.request.Request(url, data=data)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def handle(text, chat_id):
    t = text.strip().lower()
    if t.startswith("/start"):
        return ("🌙 Solana Pool Scout\n\n"
                "I scan brand-new Solana pools using Coingecko onchain data "
                "and report only what passes risk rules.\n\n"
                "/scan - run a scan now\n"
                "/rules - show the risk rules\n"
                "/about - what this is\n\n"
                "Data: Coingecko API (coingecko.com)")
    if t.startswith("/scan"):
        try:
            return build_brief()
        except Exception as e:
            return f"Scan failed: {e}"
    if t.startswith("/rules"):
        r = RULES
        return ("📋 Risk rules\n"
                f"· min liquidity ${r['min_liquidity_usd']:,} (reserve_in_usd)\n"
                f"· min buys/h1: {r['min_buys_h1']} (transactions.h1.buys)\n"
                f"· min unique traders/h1: {r['min_unique_traders_h1']}\n"
                f"· max FDV ${r['max_fdv_usd']:,}\n\n"
                "Every brief cites the exact Coingecko fields behind each verdict.")
    if t.startswith("/about"):
        return ("Built for Long Tail: a Coingecko API × Superteam hackathon "
                "(AI Agents track, Dec 2026).\n"
                "Grounded agent: every number in the brief links back to a "
                "Coingecko field. Solana integration: onchain pool addresses.\n"
                "Source data: Coingecko onchain API, network=solana.")
    return "Unknown command. Try /scan or /rules."

def poll_loop():
    offset = 0
    if os.path.exists(OFFSET_FILE):
        offset = int(open(OFFSET_FILE).read().strip() or 0)
    while True:
        try:
            d = tg("getUpdates", offset=offset, timeout=25)
            for u in d.get("result", []):
                offset = u["update_id"] + 1
                open(OFFSET_FILE, "w").write(str(offset))
                m = u.get("message") or {}
                chat_id = (m.get("chat") or {}).get("id")
                text = m.get("text", "")
                if not chat_id or not text:
                    continue
                try:
                    from scout import tg_send_to
                    tg_send_to(chat_id, handle(text, chat_id))
                except Exception:
                    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
                    data = urllib.parse.urlencode({"chat_id": chat_id, "text": handle(text, chat_id)}).encode()
                    urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=30)
        except Exception as e:
            time.sleep(5)

def cron_loop():
    while True:
        try:
            tg_send(build_brief())
        except Exception as e:
            print("cron send failed:", e, flush=True)
        time.sleep(6 * 3600)

if __name__ == "__main__":
    if "--cron" in sys.argv:
        cron_loop()
    else:
        print("bot polling loop started", flush=True)
        poll_loop()
