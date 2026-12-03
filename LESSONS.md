# Lessons learned — Airdrop Verdict (Cortensor Hackathon #5)

## 1. The free inference path is OpenRouter `:free`, not Cortensor itself

Cortensor Portal is listed in OpenMinion as an experimental provider and
its own docs warn it "can be slow or unstable and requests do not
automatically retry". It also needs a `CORTENSOR_API_KEY` with no
documented free tier. The reliable $0 path is OpenRouter `:free` models
— verified live from OpenRouter's own `/api/v1/models` on 3 Dec 2026:
14 models at $0.00/$0.00, including the exact model a fellow Hackathon #5
entrant used (`nvidia/nemotron-3-ultra-550b-a55b:free`). Cortensor Portal
stays configured as a one-command secondary (`scout-cortensor`), not the
default. Lesson: **the ecosystem's SDK does not guarantee the
ecosystem's inference is usable — verify the provider separately.**

## 2. Free tiers are request budgets, not token budgets

OpenRouter free: 20 req/min, **50 req/day** without any purchase. One
verdict run costs ~3–6 LLM calls, so a day of iteration is ~8–10 full
runs. Design consequences, all applied here:
- Short instructions (<600 chars per agent).
- Only 3 tools in the whole project; the Analyst carries zero tools.
- Tools return compact JSON, not raw API dumps.
- The other Hackathon #5 entrant hit the same wall (Groq 413 at 8,683
  tokens on a ~17k-char default system prompt) — the fix is the same:
  shrink the prompt, shrink the tool surface.

## 3. Public RPCs lie by omission

`eth_call` on public RPCs intermittently returns empty (`0x`) or 403s
(`polygon-rpc.com` now returns "tenant disabled"; Ankr now requires an
API key). A single failed call must never become a fake zero — the tool
reports `INCONCLUSIVE` and tries a fallback RPC first. Verified live:
`1rpc.io/matic` and `polygon-bor-rpc.publicnode.com` both answered
during this build, at different times. Lesson: **fallback RPC lists are
a feature, not a nicety, and "inconclusive" is a valid answer.**

## 4. The agent is only as honest as its tools

The Scout may only repeat numbers its tools returned. The `$OVRA`
evidence file shows why: sells work (577/24h), so it is not a honeypot —
but thin liquidity, 70% holder concentration and a deny-listing mean
"RISKY, sellable". A verdict without the sell-side evidence would have
been a guess in either direction.

## 5. Approval gates belong on writes, not reads

`write_verdict` is `dangerous=True`: the operator confirms before
anything lands in `evidence/`. Reads (`dex_pair`, `wallet_balance`) are
`READ_ONLY` + idempotent and run without prompts. In OpenMinion 0.1.24,
calling `Agent.run()` in-process from a plain script trips a
`RuntimeError: no running event loop` in the gateway path — the
supported smoke route is the real CLI (`openminion run`), which owns
its own loop. The pipeline test uses the CLI for exactly that reason.

## 6. A real airdrop taught us the gas lesson

The $OVRA swap failed in OKX Wallet on three routes (USDC, ICE, HYPE)
with a generic contract error. Root cause was not the route: the wallet
held ~0.00000104 HYPE (~$0.00007) while approve+swap needed ~$0.02 of
gas. Lesson: **check the gas token balance before blaming the route** —
the agent's future `wallet_balance` call should cover the native gas
token too (follow-up, not yet implemented).
