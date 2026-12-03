"""Pipeline wiring tests (no key, no paid calls).

- Config validation: agents.json must declare the free OpenRouter
  model and the Cortensor Portal secondary profile.
- Agent construction: Scout/Analyst/Verdict build without error.
- CLI echo smoke: the real `openminion` CLI runs against an echo
  config in a temp home (the CLI owns its event loop; calling
  Agent.run() in-process from a plain script trips a RuntimeError in
  0.1.24's gateway path, so the CLI is the supported smoke route).
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from verdict.agents import _agent  # noqa: E402

PROJECT = os.path.join(os.path.dirname(__file__), "..")


class TestConfig(unittest.TestCase):
    def test_agents_json_free_model(self):
        with open(os.path.join(PROJECT, "agents.json")) as fh:
            cfg = json.load(fh)
        model = cfg["providers"]["openrouter"]["model"]
        self.assertTrue(model.endswith(":free"), model)
        self.assertIn("cortensor-portal", cfg["providers"])
        self.assertIn("scout", cfg["agents"])
        self.assertIn("analyst", cfg["agents"])
        self.assertIn("verdict", cfg["agents"])

    def test_agents_default_channel_console(self):
        # Regression: without default_channel the in-process Agent.run()
        # resolves channel "" and the gateway denies the turn with
        # "inbound authenticity denied (reason=invalid_channel)".
        # The CLI's `config init` sets default_channel="console"; our
        # agents.json must carry the same value.
        with open(os.path.join(PROJECT, "agents.json")) as fh:
            cfg = json.load(fh)
        for agent_id, agent in cfg["agents"].items():
            self.assertEqual(agent.get("default_channel"), "console", agent_id)

    def test_runtime_turn_timeout_fits_slow_free_model(self):
        # The free Nemotron reasoning model is slow; the default 90 s
        # turn timeout kills the Scout mid-turn (TurnTimeoutError).
        with open(os.path.join(PROJECT, "agents.json")) as fh:
            cfg = json.load(fh)
        timeout = cfg.get("runtime", {}).get("chat_turn_timeout_seconds", 90)
        self.assertGreaterEqual(timeout, 300)

    def test_sandbase_fallback_provider(self):
        # Free fallback when OpenRouter's 50/day quota is out: the
        # "openai" provider points at SandBase's OpenAI-compatible
        # endpoint, and the *-sandbase agent profiles use it.
        with open(os.path.join(PROJECT, "agents.json")) as fh:
            cfg = json.load(fh)
        provider = cfg["providers"]["openai"]
        self.assertEqual(provider["base_url"], "https://api.sandbase.ai/v1")
        self.assertEqual(provider["api_key_env"], "SANDBASE_API_KEY")
        self.assertTrue(provider["model"].endswith(":free"))
        for role in ("scout", "analyst", "verdict"):
            agent = cfg["agents"][role + "-sandbase"]
            self.assertEqual(agent["provider"], "openai")
            self.assertEqual(agent["default_channel"], "console")


class TestConstruction(unittest.TestCase):
    def test_agents_construct(self):
        cfg = os.path.join(PROJECT, "agents.json")
        for agent_id in ("scout", "analyst", "verdict"):
            agent = _agent("You are a test agent.", [], cfg, agent_id, "smoke-1")
            self.assertIsNotNone(agent)


class TestCliEchoSmoke(unittest.TestCase):
    def test_openminion_run_echo(self):
        binary = os.path.join(os.path.dirname(sys.executable), "openminion")
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, OPENMINION_HOME=home)
            init = subprocess.run(
                [binary, "config", "init", "--provider", "echo"],
                capture_output=True, text=True, env=env, timeout=60,
            )
            self.assertEqual(init.returncode, 0, init.stderr)
            run = subprocess.run(
                [binary, "run", "hello"],
                capture_output=True, text=True, env=env, timeout=60,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("hello", run.stdout)


if __name__ == "__main__":
    unittest.main()
