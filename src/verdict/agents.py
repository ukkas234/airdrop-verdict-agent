"""Three-agent pipeline: Scout -> Analyst -> Verdict.

Token-frugal by design (free-tier survival, see LESSONS.md):
- Short instructions (<600 chars each).
- Only 3 tools in the whole project; the Scout carries 2, the
  publisher carries 1 approval-gated write.
- One verdict run costs ~3-6 LLM calls, inside OpenRouter's free
  50 requests/day allowance.

Provider is resolved from agents.json via config_path + agent_id.
Default model is an OpenRouter :free model ($0/token, no card).
Cortensor Portal is configured as a secondary agent profile
(`scout-cortensor`) — one agent_id switch, no code change.
"""

from __future__ import annotations

from openminion import Agent

from .tools import dex_pair, wallet_balance, write_verdict

FREE_MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"

SCOUT_INSTRUCTIONS = (
    "You are a scout. Given a token contract, chain and wallet, gather "
    "facts ONLY: call dex_pair for the market, then wallet_balance for "
    "the wallet. Return a compact fact block (numbers + dates). No "
    "advice, no verdict, no invented numbers. If a tool says "
    "INCONCLUSIVE, repeat that word."
)

ANALYST_INSTRUCTIONS = (
    "You are an analyst. Given the scout's facts, judge ONLY this: can "
    "holders sell? Is the liquidity real? Output exactly: VERDICT: "
    "SAFE-TO-SELL | RISKY | LIKELY-SCAM, confidence 0-100, then at most "
    "3 evidence bullets with numbers. Never recommend buying."
)

VERDICT_INSTRUCTIONS = (
    "You write the final report (max 1500 chars): verdict, confidence, "
    "key numbers, top risks, next step. Then save it with write_verdict "
    "to evidence/<token>-verdict.md. Keep it short and factual."
)


def _agent(instructions: str, tools: list, config_path: str, agent_id: str,
          session_id: str, model: str | None = None) -> Agent:
    # model=None means "no override" (required for the echo provider,
    # which rejects runtime model overrides).
    kwargs: dict = dict(
        instructions=instructions,
        tools=tools,
        config_path=config_path,
        agent_id=agent_id,
        session_id=session_id,
    )
    if model is not None:
        kwargs["model"] = model
    return Agent(**kwargs)


def run_verdict(contract: str, chain: str, wallet: str, config_path: str,
                model: str | None = None, auto_approve: bool = False,
                session_id: str = "verdict-1") -> dict:
    """Run Scout -> Analyst -> Verdict sequentially. Returns the three
    raw texts plus the write result. approval_callback prompts on stdin
    unless auto_approve is set (demo/CI only; the write only touches
    the local evidence/ directory)."""
    import sys

    def approval_callback(request) -> bool:
        if auto_approve:
            print(f"[auto-approve] {getattr(request, 'tool_name', 'tool')}", file=sys.stderr)
            return True
        print(f"\nApproval requested: {request}", file=sys.stderr)
        return input("Approve? [y/N] ").strip().lower() == "y"

    scout = _agent(SCOUT_INSTRUCTIONS, [dex_pair, wallet_balance],
                   config_path, "scout", session_id, model)
    scout_out = scout.run(
        f"Token contract {contract}. Chain: {chain}. Wallet: {wallet}.",
        approval_callback=approval_callback,
    ).text

    analyst = _agent(ANALYST_INSTRUCTIONS, [], config_path, "analyst",
                     session_id, model)
    analyst_out = analyst.run(
        f"Scout facts:\n{scout_out}",
        approval_callback=approval_callback,
    ).text

    verdict = _agent(VERDICT_INSTRUCTIONS, [write_verdict],
                     config_path, "verdict", session_id, model)
    verdict_out = verdict.run(
        f"Analyst judgement:\n{analyst_out}\n\nScout facts:\n{scout_out}",
        approval_callback=approval_callback,
    ).text

    return {"scout": scout_out, "analyst": analyst_out, "verdict": verdict_out}
