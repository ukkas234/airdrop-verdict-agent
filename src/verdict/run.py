#!/usr/bin/env python3
"""CLI: judge an airdropped token with the 3-agent pipeline.

Usage (from the project root, venv active):
    python -m verdict.run 0xeeded0dc8fed5635ae3088e5524ddf18d85d5f32 \
        --chain hyper-evm --wallet 0xf19b7b82f67dea9c4b104bc6f1bfb79195506e06

Needs OPENROUTER_API_KEY in the environment for a live LLM run
(free key, no card — see README). Without a key, use --provider echo
for a config smoke test, or run the offline tool tests:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from verdict.agents import FREE_MODEL, SCOUT_MODEL, run_verdict  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Airdrop Verdict agent (OpenMinion)")
    ap.add_argument("contract", help="token contract address")
    ap.add_argument("--chain", default="hyper-evm",
                    choices=["polygon", "ethereum", "base", "bsc", "hyper-evm"])
    ap.add_argument("--wallet", default="", help="wallet holding the airdrop")
    ap.add_argument("--model", default=FREE_MODEL,
                    help="OpenRouter model id (default: free Nemotron 3 Ultra)")
    ap.add_argument("--scout-model", default=SCOUT_MODEL,
                    help="OpenRouter model id for the scout (default: free toolcall specialist)")
    ap.add_argument("--config", default="agents.json")
    ap.add_argument("--auto-approve", action="store_true",
                    help="auto-approve the evidence-file write (demo/CI only)")
    args = ap.parse_args()

    if not os.environ.get("OPENROUTER_API_KEY"):
        print("OPENROUTER_API_KEY is not set. Get a free key at "
              "https://openrouter.ai/keys (email/GitHub signup, no card) "
              "and export it; never paste it in chat or commit it.",
              file=sys.stderr)
        return 2

    out = run_verdict(
        args.contract, args.chain, args.wallet or "(not given)",
        config_path=args.config, model=args.model,
        auto_approve=args.auto_approve, scout_model=args.scout_model,
    )
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
