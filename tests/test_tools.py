"""Tests for the Airdrop Verdict tools.

Mocked tests run offline (no key, no network). Live smoke tests run
only with VERDICT_LIVE=1 — they hit free public APIs (DexScreener,
public RPCs), still no key and no payment.
"""

import json
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from verdict.tools import dex_pair, wallet_balance, write_verdict  # noqa: E402

OVRA = "0xeeded0dc8fed5635ae3088e5524ddf18d85d5f32"
SAND = "0xbbba073c31bf03b8acf7c28ef0738decf3695683"
PAYOUT = "0xf19b7b82f67dea9c4b104bc6f1bfb79195506e06"


def _out(result):
    """Tools return dicts (structured evidence for OpenMinion's
    freshness verifier); accept a JSON string too, for robustness."""
    if isinstance(result, dict):
        return result
    return json.loads(result)

DEX_FIXTURE = {
    "pairs": [
        {
            "chainId": "elysium", "dexId": "uniswap",
            "priceUsd": "0.000008894",
            "liquidity": {"usd": 5416.1},
            "marketCap": 8762,
            "volume": {"h24": 145695.11},
            "txns": {"h24": {"buys": 3054, "sells": 577},
                     "h6": {"buys": 258, "sells": 65}},
            "pairCreatedAt": 1796239603000,
        },
        {"chainId": "elysium", "dexId": "uniswap",
         "priceUsd": "0.000014", "liquidity": {"usd": None},
         "marketCap": 13790, "volume": {"h24": None},
         "txns": {"h24": {"buys": 0, "sells": 0}},
         "pairCreatedAt": 1796243270000},
    ]
}


class FakeResp:
    def __init__(self, payload: bytes):
        self._payload = payload

    def read(self):
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class TestDexPair(unittest.TestCase):
    def test_picks_top_liquidity_pair(self):
        body = json.dumps(DEX_FIXTURE).encode()
        with patch("verdict.tools.urllib.request.urlopen",
                   return_value=FakeResp(body)):
            out = _out(dex_pair(OVRA))
        self.assertEqual(out["chain"], "elysium")
        self.assertEqual(out["liquidity_usd"], 5416.1)
        self.assertEqual(out["txns_24h"], {"buys": 3054, "sells": 577})
        self.assertEqual(out["other_pairs"], 1)
        self.assertIn("retrieved_at", out)

    def test_no_pairs(self):
        body = json.dumps({"pairs": []}).encode()
        with patch("verdict.tools.urllib.request.urlopen",
                   return_value=FakeResp(body)):
            out = _out(dex_pair(OVRA))
        self.assertEqual(out["pairs_found"], 0)
        self.assertIn("retrieved_at", out)


class TestWalletBalance(unittest.TestCase):
    def _rpc(self, result):
        return FakeResp(json.dumps(
            {"jsonrpc": "2.0", "id": 1, "result": result}).encode())

    def test_balance_math(self):
        # 740.08 SAND, 18 decimals
        bal = "0x" + format(740080000000000000000, "064x")
        dec = "0x" + format(18, "064x")
        with patch("verdict.tools.urllib.request.urlopen",
                   side_effect=[self._rpc(bal), self._rpc(dec)]):
            out = _out(wallet_balance("polygon", SAND, PAYOUT))
        self.assertAlmostEqual(out["balance"], 740.08, places=2)
        self.assertEqual(out["decimals"], 18)
        self.assertIn("retrieved_at", out)

    def test_inconclusive_on_empty_rpc(self):
        with patch("verdict.tools.urllib.request.urlopen",
                   return_value=self._rpc("0x")):
            out = _out(wallet_balance("hyper-evm", OVRA, PAYOUT))
        self.assertEqual(out["balance"], "INCONCLUSIVE")
        self.assertIn("retrieved_at", out)

    def test_unknown_chain(self):
        out = _out(wallet_balance("solana", SAND, PAYOUT))
        self.assertIn("error", out)


class TestWriteVerdict(unittest.TestCase):
    def test_refuses_escape(self):
        self.assertEqual(write_verdict("# x", "../evil.md")["status"], "REFUSED")
        self.assertEqual(write_verdict("# x", "/tmp/evil.md")["status"], "REFUSED")
        self.assertEqual(write_verdict("# x", "note.txt")["status"], "REFUSED")

    def test_writes_inside_evidence(self):
        import verdict.tools as t
        with patch.object(t, "EVIDENCE_DIR", "/tmp/verdict-evidence-test"):
            res = write_verdict("# test verdict\n", "test-verdict.md")
        self.assertEqual(res["status"], "WROTE")
        self.assertIn("written_at", res)
        with open("/tmp/verdict-evidence-test/test-verdict.md") as fh:
            self.assertEqual(fh.read(), "# test verdict\n")


@unittest.skipUnless(os.environ.get("VERDICT_LIVE") == "1",
                     "live smoke test (needs network, no key)")
class TestLiveSmoke(unittest.TestCase):
    def test_dex_pair_live_ovra(self):
        out = _out(dex_pair(OVRA))
        self.assertGreater(out["liquidity_usd"], 0)
        self.assertGreaterEqual(out["txns_24h"]["sells"], 500)

    def test_wallet_balance_live_polygon(self):
        # Public RPCs intermittently return empty answers; the tool
        # honestly reports INCONCLUSIVE then. Retry a few times and
        # pass if any attempt returns the true value (0.0 SAND: the
        # balance was swapped to POL on 3 Dec 09:13 WIB).
        import time
        seen = set()
        for _ in range(3):
            out = _out(wallet_balance("polygon", SAND, PAYOUT))
            seen.add(str(out["balance"]))
            if out["balance"] == 0.0:
                return
            time.sleep(2)
        self.fail(f"balance never resolved, saw: {seen}")


if __name__ == "__main__":
    unittest.main()
