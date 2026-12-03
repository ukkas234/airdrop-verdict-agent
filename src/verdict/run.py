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

from verdict.agents import FREE_MODEL, SANDBASE_MODEL, SCOUT_MODEL, run_verdict  # noqa: E402

PROFILES = {
    "openrouter": ("scout", "analyst", "verdict"),
    "sandbase": ("scout-sandbase", "analyst-sandbase", "verdict-sandbase"),
}


def main() -> int:
    ap = argparse.ArgumentParser(description="Airdrop Verdict agent (OpenMinion)")
    ap.add_argument("contract", help="token contract address")
    ap.add_argument("--chain", default="hyper-evm",
                    choices=["polygon", "ethereum", "base", "bsc", "hyper-evm"])
    ap.add_argument("--wallet", default="", help="wallet holding the airdrop")
    ap.add_argument("--model", default=None,
                    help="OpenRouter model id (default: free Nemotron 3 Ultra; "
                    "sandbase profile: free DeepSeek V4.1 Flash)")
    ap.add_argument("--scout-model", default=None,
                    help="OpenRouter model id for the scout (default: free toolcall specialist; "
                    "sandbase profile: free DeepSeek V4.1 Flash)")
    ap.add_argument("--profile", default="openrouter", choices=list(PROFILES),
                    help="provider profile: openrouter (default) or sandbase "
                    "(free DeepSeek fallback when OpenRouter's 50/day quota is out)")
    ap.add_argument("--session-id", default="verdict-1",
                    help="OpenMinion session id — use a FRESH one per live run "
                    "(a session id reused after a crash holds a stale turn lease)")
    ap.add_argument("--config", default="agents.json")
    ap.add_argument("--auto-approve", action="store_true",
                    help="auto-approve the evidence-file write (demo/CI only)")
    args = ap.parse_args()

    if args.profile == "sandbase":
        if not os.environ.get("SANDBASE_API_KEY"):
            print("SANDBASE_API_KEY is not set. Get it with:\n"
                  "  SANDBASE_API_KEY=\"$(python3 "
                  "~/workspace/custom-connectors/custom.sandbase/bin/sandbase.py key)\"\n"
                  "(free key, no card — see README). Never paste it in chat.",
                  file=sys.stderr)
            return 2
        model = args.model or SANDBASE_MODEL
        scout_model = args.scout_model or SANDBASE_MODEL
    else:
        if not os.environ.get("OPENROUTER_API_KEY"):
            print("OPENROUTER_API_KEY is not set. Get a free key at "
                  "https://openrouter.ai/keys (email/GitHub signup, no card) "
                  "and export it; never paste it in chat or commit it.",
                  file=sys.stderr)
            return 2
        model = args.model or FREE_MODEL
        scout_model = args.scout_model or SCOUT_MODEL

    out = run_verdict(
        args.contract, args.chain, args.wallet or "(not given)",
        config_path=args.config, model=model,
        auto_approve=args.auto_approve, scout_model=scout_model,
        agent_ids=PROFILES[args.profile], session_id=args.session_id,
    )
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
