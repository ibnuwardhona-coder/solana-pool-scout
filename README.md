# Solana Pool Scout 🌙

A grounded Telegram agent for **Long Tail: a Coingecko API Hackathon on Solana** (AI Agents track).

It scans brand-new Solana pools via the **Coingecko Onchain API**, screens them against risk rules, and posts a daily brief to Telegram where **every verdict cites the exact Coingecko fields behind it** — no invented numbers.

![Telegram /scan output](screenshots/telegram_real.jpg)
![Auto brief](screenshots/telegram_scan2.jpg)

## What it does

- **Polls** `GET /onchain/networks/solana/new_pools` (Coingecko Pro API, Analyst plan) — 40+ fresh pools per cycle
- **Screens** each pool against explicit risk rules (liquidity depth, real demand, unique traders)
- **Reports** to Telegram: top passes with per-rule reasons, notable rejections (so you don't FOMO them)
- **On-demand scans**: send `/scan` in chat and it runs a fresh scan immediately
- **Auto-briefs** every 6 hours via cron

## Commands

| Command | What it does |
|---|---|
| `/scan` | Run a fresh scan now |
| `/rules` | Show the current risk rules |
| `/about` | What this agent is |

## Risk rules (all cite Coingecko fields)

| Rule | Threshold | Coingecko field |
|---|---|---|
| Min liquidity | $8,000 | `attributes.reserve_in_usd` |
| Min demand | 5 buys/h1 | `attributes.transactions.h1.buys` |
| Min unique traders | 4/h1 | `attributes.transactions.h1.unique_traders` |
| Max FDV sanity | $50M | `attributes.fdv_usd` |

## How Coingecko API is used

Coingecko is the **core data layer** — nothing in the brief is invented:

- `GET /onchain/networks/solana/new_pools?page=N` — pool discovery: prices, liquidity (`reserve_in_usd`), volume, transaction counts per timeframe, creation timestamps
- Every line in the brief names the field it came from (e.g. `OK liquidity $16,651 (reserve_in_usd)`)
- Attribution: every brief ends with *Data attribution: Coingecko API (onchain, network=solana)*

## How Solana is used

- All scanning runs on **`network=solana`** of the Coingecko onchain API
- Every reported pool includes its **Solana onchain pool address** (`attributes.address`) so users can verify onchain
- Pool metadata (pair, creation time) is Solana DEX data surfaced by Coingecko

## Setup

```bash
git clone https://github.com/<you>/solana-pool-scout.git
cd solana-pool-scout
python3 -m venv .venv && . .venv/bin/activate   # optional
pip install -r requirements.txt                 # stdlib only; no deps required

cp .env.example .env
# fill in CG_API_KEY (Coingecko Pro API), TG_BOT_TOKEN (from @BotFather), TG_CHAT

# run the interactive bot (polling)
set -a && . ./.env && set +a && python3 bot.py

# or a one-shot brief (used by cron)
set -a && . ./.env && set +a && python3 scout.py

# cron: auto-brief every 6 hours
# 0 */6 * * * cd /path/to/poolscout && . ./.env && python3 scout.py >> brief.log 2>&1
```

## Files

- `scout.py` — scanning, risk rules, brief builder, one-shot sender
- `bot.py` — Telegram polling loop for `/scan`, `/rules`, `/about`
- `.env.example` — no real keys committed (see .gitignore)

## License

MIT
