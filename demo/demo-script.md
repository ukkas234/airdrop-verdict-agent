# Demo script — Airdrop Verdict (~2 minutes)

Target: one live verdict run on $OVRA, from contract address to a
written report. Record terminal + agent output; no slides.

## Shots

1. **(0:00–0:15) The problem.** Show the wallet with 5,000,000 $OVRA
   that arrived uninvited. "Airdrop masuk sendiri — bisa dijual, atau
   jebakan?"
2. **(0:15–0:45) Scout.** Run the CLI. Show `dex_pair` returning live
   numbers: liquidity $5,416, 577 sells in 24h. "Penjualan jalan — bukan
   honeypot."
3. **(0:45–1:15) Analyst + risks.** Show the verdict: RISKY, confidence,
   3 evidence bullets — thin liquidity, top-10 hold 70%, Li.Fi deny-list.
4. **(1:15–1:45) Verdict + approval.** The agent asks to write
   `evidence/ovra-verdict.md`. Approve on camera; show the file.
5. **(1:45–2:00) Cost.** "Seluruh demo jalan di model gratis OpenRouter
   `:free` — $0. Total 5 LLM calls dari jatah 50/hari."

## Run command

```bash
export OPENROUTER_API_KEY="sk-or-..."   # free key, never on screen
PYTHONPATH=src ../.venv/bin/python -m verdict.run \
  0xeeded0dc8fed5635ae3088e5524ddf18d85d5f32 \
  --chain hyper-evm --wallet 0xf19b7b82f67dea9c4b104bc6f1bfb79195506e06
```

## Status

Script ready. Recording waits for the free OpenRouter key (live LLM
run). Everything else — tools, tests (12/12), evidence file — is done
and verified without it.
