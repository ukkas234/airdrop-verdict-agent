# Airdrop Verdict — multi-agent token judge on OpenMinion

An OpenMinion agent that judges airdropped tokens: **can holders actually
sell, or is it a trap?** Three agents work in sequence — **Scout** gathers
facts from free public APIs, **Analyst** judges them, **Verdict** writes
the report (approval-gated). Built for **Cortensor Hackathon #5**
(DoraHacks, deadline 19 Dec 2026).

## Why this exists

Airdrops land in wallets uninvited (5,000,000 $OVRA appeared in ours on
3 Dec 2026). The question is always the same: *sellable or scam?* This
agent answers it with live evidence instead of vibes: pair liquidity,
24h buys/sells, whether sells actually execute, and whether the airdrop
is really in the wallet.

## How it works

```
contract + chain + wallet
  -> Scout   (tools: dex_pair, wallet_balance — read-only, keyless)
  -> Analyst (no tools, judges the facts)
  -> Verdict (tool: write_verdict — approval-gated, writes evidence/*.md)
```

| Tool | Scope | Key? | Source |
| --- | --- | --- | --- |
| `dex_pair` | READ_ONLY | No | DexScreener public API |
| `wallet_balance` | READ_ONLY | No | Public JSON-RPC (with fallback RPCs) |
| `write_verdict` | `dangerous=True` (asks first) | No | Local `evidence/` dir only |

## Cost: $0

Inference runs on **OpenRouter `:free` models** — verified live from
OpenRouter's own API on 3 Dec 2026: 14 models at **$0.00 prompt /
$0.00 completion**, including `nvidia/nemotron-3-ultra-550b-a55b:free`
(1M context). Free key, email/GitHub signup, **no credit card**.
Limits: 20 requests/min, 50 requests/day (no purchase). One verdict run
costs ~3–6 LLM calls. Cortensor Portal is configured as a secondary
provider (`scout-cortensor` agent profile) but is experimental and often
unavailable per OpenMinion's own docs — it is not the default.

## Quick start

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# 1. Free key (never paste it in chat or commit it):
#    https://openrouter.ai/keys  (email/GitHub signup, no card)
export OPENROUTER_API_KEY="sk-or-..."

# 2. Run a verdict:
PYTHONPATH=src .venv/bin/python -m verdict.run \
  0xeeded0dc8fed5635ae3088e5524ddf18d85d5f32 \
  --chain hyper-evm --wallet 0xf19b7b82f67dea9c4b104bc6f1bfb79195506e06

# 3. Config smoke test without any key:
.venv/bin/openminion config init --provider echo
.venv/bin/openminion run "hello"
```

## Tests

```bash
PYTHONPATH=src .venv/bin/python -m pytest tests/ -q          # 10 passed, 2 live skipped
VERDICT_LIVE=1 PYTHONPATH=src .venv/bin/python -m pytest tests/ -q  # 12 passed
```

Live smoke tests hit free public APIs only (DexScreener, public RPCs).

## Evidence

- `evidence/ovra-20261203.json` — real $OVRA analysis from 3 Dec 2026
  (577 sells/24h, $5,416 liquidity, OKX quote 0.6818 HYPE, gas finding).
- `LESSONS.md` — what we learned building on free tiers (token budgets,
  flaky public RPCs, Cortensor Portal reliability).

## Hackathon

- Event: Cortensor Hackathon #5 — https://dorahacks.io/hackathon/2418
- Stack: OpenMinion 0.1.24 (Python SDK), DexScreener API, public RPCs.
- Status: built, tests green, live LLM demo pending a free OpenRouter key.
