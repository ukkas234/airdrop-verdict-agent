"""Keyless, read-only evidence tools for the Airdrop Verdict agent.

All data sources are free public APIs (no key, no payment):
- DexScreener public token API (pairs, price, liquidity, volume, buys/sells)
- Public JSON-RPC endpoints (ERC-20 balanceOf / decimals)

The only write tool, write_verdict, is approval-gated (dangerous=True):
it writes the final report into the project's evidence/ directory and
nothing else. It never touches wallets, keys, or the network.
"""

from __future__ import annotations

import json
import os
import urllib.request
from datetime import datetime, timezone

from openminion import tool

RPCS = {
    # primary first, fallback second — public RPCs are flaky, and a
    # single failed call must not turn into a fake number.
    "polygon": ["https://polygon-bor-rpc.publicnode.com",
                "https://1rpc.io/matic"],
    "ethereum": ["https://ethereum.publicnode.com",
                 "https://1rpc.io/eth"],
    "base": ["https://base-rpc.publicnode.com"],
    "bsc": ["https://bsc-rpc.publicnode.com"],
    "hyper-evm": ["https://rpc.hyperliquid.xyz/evm",
                  "https://rpc.hyperevm.com"],
}

EVIDENCE_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "evidence")


def _now_iso() -> str:
    """UTC timestamp for tool outputs.

    Tools return dicts (not JSON strings) on purpose: OpenMinion's
    freshness verifier only credits dated evidence when it finds a
    dated KEY inside the turn's structured tool outputs. A timestamp
    buried in a JSON string is invisible to it, so every tool result
    carries `retrieved_at` / `written_at` as a real dict key.
    """
    return datetime.now(timezone.utc).isoformat()


def _get_json(url: str, timeout: int = 25) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "airdrop-verdict-agent/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _rpc(url: str, method: str, params: list, timeout: int = 25):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8")).get("result")


@tool(min_scope="READ_ONLY", idempotent=True)
def dex_pair(contract: str) -> dict:
    """Fetch the top-liquidity trading pair for a token contract from
    DexScreener (free public API). Returns price, liquidity, market cap,
    24h volume, 24h buys/sells and pair age. Use it to check whether
    holders can actually sell and how thin the market is."""
    data = _get_json(f"https://api.dexscreener.com/latest/dex/tokens/{contract}")
    pairs = data.get("pairs") or []
    if not pairs:
        return {"contract": contract, "pairs_found": 0,
                "retrieved_at": _now_iso()}
    top = max(pairs, key=lambda p: (p.get("liquidity") or {}).get("usd") or 0)
    out = {
        "contract": contract,
        "chain": top.get("chainId"),
        "dex": top.get("dexId"),
        "price_usd": top.get("priceUsd"),
        "liquidity_usd": (top.get("liquidity") or {}).get("usd"),
        "market_cap_usd": top.get("marketCap"),
        "volume_24h_usd": (top.get("volume") or {}).get("h24"),
        "txns_24h": (top.get("txns") or {}).get("h24"),
        "txns_6h": (top.get("txns") or {}).get("h6"),
        "pair_created_at_ms": top.get("pairCreatedAt"),
        "other_pairs": len(pairs) - 1,
        "retrieved_at": _now_iso(),
    }
    return out


@tool(min_scope="READ_ONLY", idempotent=True)
def wallet_balance(chain: str, contract: str, wallet: str) -> dict:
    """Read an ERC-20 balanceOf for a wallet on a public RPC (free, no
    key). chain is one of: polygon, ethereum, base, bsc, hyper-evm.
    Proves whether the airdrop is really in the wallet. If the RPC
    returns an empty/inconclusive answer, say so honestly instead of
    inventing a number."""
    rpcs = RPCS.get(chain.lower())
    if rpcs is None:
        return {"error": f"unknown chain: {chain}", "known": sorted(RPCS),
                "retrieved_at": _now_iso()}
    padded = "000000000000000000000000" + wallet[2:].lower()
    last_error = None
    for rpc in rpcs:
        try:
            raw = _rpc(rpc, "eth_call", [
                {"to": contract, "data": "0x70a08231" + padded}, "latest",
            ])
            if not raw or raw == "0x":
                last_error = "empty answer from RPC"
                continue
            decimals_raw = _rpc(rpc, "eth_call", [
                {"to": contract, "data": "0x313ce567"}, "latest",
            ])
            decimals = int(decimals_raw, 16) if decimals_raw and decimals_raw != "0x" else 18
            return {
                "chain": chain, "contract": contract, "wallet": wallet,
                "balance_raw": raw,
                "balance": int(raw, 16) / 10 ** decimals,
                "decimals": decimals,
                "rpc": rpc,
                "retrieved_at": _now_iso(),
            }
        except Exception as exc:  # network/RPC failure is evidence, not a number
            last_error = str(exc)
            continue
    return {
        "chain": chain, "contract": contract, "wallet": wallet,
        "balance": "INCONCLUSIVE",
        "note": "All public RPCs failed or returned empty answers; balance not verifiable right now.",
        "last_error": str(last_error),
        "retrieved_at": _now_iso(),
    }


@tool(dangerous=True)
def write_verdict(report_markdown: str, filename: str) -> dict:
    """Save the final verdict report as a Markdown file inside the
    project's evidence/ directory. Approval-gated: the operator must
    confirm before anything is written. The filename must be a plain
    name (no directories, no absolute paths)."""
    base = os.path.abspath(EVIDENCE_DIR)
    target = os.path.abspath(os.path.join(base, filename))
    if os.path.dirname(target) != base or not filename.endswith(".md"):
        return {"status": "REFUSED",
                "reason": "filename must be a plain *.md name inside evidence/.",
                "written_at": _now_iso()}
    os.makedirs(base, exist_ok=True)
    with open(target, "w", encoding="utf-8") as fh:
        fh.write(report_markdown)
    return {"status": "WROTE", "path": target,
            "chars": len(report_markdown), "written_at": _now_iso()}
