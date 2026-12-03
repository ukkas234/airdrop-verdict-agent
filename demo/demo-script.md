# Demo script — Airdrop Verdict (~2 minutes)

Target: one live verdict run on $OVRA, from contract address to a
written report. Record terminal + agent output; no slides.

## Shots

1. **(0:00–0:15) The problem.** Show the wallet with 5,000,000 $OVRA
   that arrived uninvited. "Airdrop masuk sendiri — bisa dijual, atau
   jebakan?"
2. **(0:15–0:45) Scout.** Run the CLI. Show `dex_pair` returning live
   numbers: liquidity $5,177, mcap $8,375, 24h volume $145,695,
   3,058 buys / 577 sells. "Penjualan jalan — tapi likuiditas tipis."
3. **(0:45–1:15) Analyst + risks.** Show the verdict: RISKY, confidence
   85, 3 evidence bullets — volume 28× liquidity, buy-only tape
   (last 6h: 4 buys / 0 sells), chain mismatch elysium vs hyper-evm.
4. **(1:15–1:45) Verdict + approval.** The agent writes
   `evidence/sandbase-verdict.md`. Show the file: 5 top risks + next
   step (hold, no buy).
5. **(1:45–2:00) Cost.** "Seluruh demo jalan di DeepSeek gratis via
   SandBase — $0. Dipakai karena kuota OpenRouter habis hari ini."

## Run command (the actual one used — keys via helpers, never on screen)

```bash
export SANDBASE_API_KEY="$(python3 ~/workspace/custom-connectors/custom.sandbase/bin/sandbase.py key)"
export OPENROUTER_API_KEY="$(python3 ~/workspace/custom-connectors/custom.openrouter/bin/openrouter.py key)"  # bootstrap needs it
PYTHONPATH=src ../.venv/bin/python -m verdict.run \
  0xeeded0dc8fed5635ae3088e5524ddf18d85d5f32 \
  --chain hyper-evm --wallet 0xf19b7b82f67dea9c4b104bc6f1bfb79195506e06 \
  --auto-approve --profile sandbase --session-id verdict-sb-2
```

## Status

Live run DONE (verdict-sb-2, 3 Dec 14:29 WIB): scout live data,
analyst RISKY 85, evidence/sandbase-verdict.md written. Video: record
from the real run output (log /tmp/demo-sandbase-2.log +
evidence/sandbase-verdict.md), narration + subtitles, 1280x720,
faststart, <16 MB. Send to ukkas for check before DoraHacks submit.

Video v4 (3 Dec ~15:37 WIB, ukkas's fixes on v1): full English
(narration Piper en_US, on-screen text, subtitles); motion throughout
(animated gradient bg, slide transitions, rising content, typing
terminal command, growing bars, pulsing VERDICT, top progress bar);
ending rewritten with NO provider names (no DeepSeek/OpenRouter/
SandBase — reads like an ad before), closes on verdict + GitHub.
101s, 4.1 MB, faststart. QC: brightness profile clean (no black gaps
or tail), 5 frames checked.
