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

# Fallback backend: DeepSeek V4.1 Flash via SandBase's OpenAI-compatible
# endpoint ($0, 1M ctx, 30 req/min Bronze). OpenMinion's "openai"
# provider takes a base_url, and the SandBase credential's placement is
# bearer_header, so the surrogate swap fires on the Bearer token. (The
# same trick does NOT work for Gemini: its credential placement is
# x-goog-api-key, but the /v1beta/openai/ endpoint demands a Bearer
# Authorization header.) Used when OpenRouter's free daily quota (50/day)
# is exhausted — same agent, same tools, different provider profile.
SANDBASE_MODEL = "deepseek/deepseek-v4.1-flash:free"

# Scout uses a model with reliable native tool calling: the Nemotron
# reasoning model answers finance questions in plain text instead of
# calling tools, and OpenMinion's freshness verifier then replaces
# the answer with a refusal (no tool outputs = no live-data evidence).
# (scaledown/toolcall:free was tried and rejected: it 400s on the
# classifier calls OpenMinion makes without a tools array.)
# The analyst and verdict keep Nemotron for judgment/reasoning.
SCOUT_MODEL = "google/gemma-4-31b-it:free"

SCOUT_INSTRUCTIONS = (
    "You are a scout. You MUST call dex_pair FIRST, then wallet_balance, "
    "before writing any text. Do not answer from memory and do not write "
    "a final answer until both tool results are back. Return a compact "
    "fact block (numbers + dates). No advice, no verdict, no invented "
    "numbers. If a tool says INCONCLUSIVE, repeat that word. If a tool "
    "call carries a task_update, it must contain ONLY operation, "
    "expected_revision, user_quote, objective and set_conditions (each "
    "with key and quote only). NEVER include question_quote."
)

ANALYST_INSTRUCTIONS = (
    "You are an analyst. First re-check the numbers with dex_pair, then "
    "judge ONLY this: can holders sell? Is the liquidity real? Output "
    "exactly: VERDICT: SAFE-TO-SELL | RISKY | LIKELY-SCAM, confidence "
    "0-100, then at most 3 evidence bullets with numbers. Never "
    "recommend buying. If a tool call carries a task_update, it must "
    "contain ONLY operation, expected_revision, user_quote, objective "
    "and set_conditions (each with key and quote only). NEVER include "
    "question_quote."
)

VERDICT_INSTRUCTIONS = (
    "You write the final report (max 1500 chars): verdict, confidence, "
    "key numbers, top risks, next step. Then save it with write_verdict "
    "to evidence/<token>-verdict.md. Keep it short and factual. If a "
    "tool call carries a task_update, it must contain ONLY operation, "
    "expected_revision, user_quote, objective and set_conditions (each "
    "with key and quote only). NEVER include question_quote."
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
                session_id: str = "verdict-1",
                scout_model: str | None = SCOUT_MODEL,
                agent_ids: tuple[str, str, str] = ("scout", "analyst", "verdict")) -> dict:
    """Run Scout -> Analyst -> Verdict sequentially. Returns the three
    raw texts plus the write result. approval_callback prompts on stdin
    unless auto_approve is set (demo/CI only; the write only touches
    the local evidence/ directory). Each agent gets its own session
    (session_id + "-scout"/"-analyst"/"-verdict"): OpenMinion binds a
    session to one agent and rejects a second agent reusing it.

    The analyst carries dex_pair on purpose: a turn with no tool calls
    has no live-data evidence, and OpenMinion's freshness verifier
    replaces its answer with a refusal. The re-check is also honest —
    the judge verifies the scout's numbers independently.

    agent_ids selects the provider profile: ("scout", "analyst",
    "verdict") for OpenRouter, ("scout-sandbase", "analyst-sandbase",
    "verdict-sandbase") for the free SandBase/DeepSeek fallback.
    """
    import sys

    def approval_callback(tool_name, args=None, approval_id=None) -> bool:
        # OpenMinion calls this as approval_callback(tool_name, args,
        # approval_id) — 3 positional args. (A 1-arg form crashes the
        # live gateway run; the echo unit tests never hit this path.)
        if auto_approve:
            print(f"[auto-approve] {tool_name}", file=sys.stderr)
            return True
        print(f"\nApproval requested: {tool_name} {args}", file=sys.stderr)
        return input("Approve? [y/N] ").strip().lower() == "y"

    scout = _agent(SCOUT_INSTRUCTIONS, [dex_pair, wallet_balance],
                   config_path, agent_ids[0], session_id + "-scout", scout_model)
    scout_out = scout.run(
        f"Token contract {contract}. Chain: {chain}. Wallet: {wallet}.",
        approval_callback=approval_callback,
    ).text

    analyst = _agent(ANALYST_INSTRUCTIONS, [dex_pair], config_path, agent_ids[1],
                     session_id + "-analyst", model)
    analyst_out = analyst.run(
        f"Token contract {contract}. Chain: {chain}. Wallet: {wallet}.\n\n"
        f"Scout facts:\n{scout_out}",
        approval_callback=approval_callback,
    ).text

    verdict = _agent(VERDICT_INSTRUCTIONS, [write_verdict],
                     config_path, agent_ids[2], session_id + "-verdict", model)
    verdict_out = verdict.run(
        f"Analyst judgement:\n{analyst_out}\n\nScout facts:\n{scout_out}",
        approval_callback=approval_callback,
    ).text

    return {"scout": scout_out, "analyst": analyst_out, "verdict": verdict_out}
