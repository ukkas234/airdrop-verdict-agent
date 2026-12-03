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

## 7. OpenMinion's freshness verifier only credits tool evidence

Live runs failed with "I couldn't provide a grounded current finance
answer" — not a model refusal but OpenMinion's own freshness guard
(`verify_freshness_answer`): a turn whose answer needs live data must
have tool outputs in that turn, and exact-date answers need a dated
KEY inside the structured outputs. Two consequences:
- Tools must return **dicts with a `retrieved_at`/`written_at` key**;
  the same timestamp buried in a JSON string is invisible to it.
- **Every agent needs its own tool call in its turn** — the analyst
  had no tools, so its turn could never pass; it now re-checks
  `dex_pair` (also honest: the judge verifies the scout's numbers).
- The guard first lets the agent CONTINUE to gather evidence; the
  refusal only lands when it still answers without tools.

## 8. Three OpenMinion 0.1.24 live-run gotchas (all fixed 3 Dec)

- `agents.json` must set `default_channel: "console"` per agent, or
  the gateway denies the turn (`invalid_channel`). The CLI's
  `config init` sets it; a hand-written config does not.
- Each agent needs its **own session id** (`-scout`/`-analyst`/
  `-verdict`); OpenMinion binds a session to one agent.
- `approval_callback` is called as `(tool_name, args, approval_id)` —
  a 1-arg form crashes live runs. Unit tests never hit this path.
- `chat_turn_timeout_seconds` 600 in `agents.json`: the default 90 s
  kills slow free models mid-turn.
- VM quirk: httpx chokes on the VM's IPv6 `NO_PROXY` entries
  (`InvalidURL: Invalid port: ':1]'`) — run live demos with
  `NO_PROXY=localhost,127.0.0.1`.

## 9. Model choice is a tool-calling choice

- Nemotron 3 Ultra (reasoning) answers finance questions in plain
  text instead of calling tools → freshness refusal. Scout now uses
  `google/gemma-4-31b-it:free`.
- `scaledown/toolcall:free` 400s: it requires a non-empty tools
  array, but OpenMinion's freshness-classifier calls carry no tools.
- Free-tier budget is **50 model requests/day per account**
  (X-RateLimit-Reset = midnight UTC / 07:00 WIB). A full run costs
  ~10 calls (classifier + decide per turn, plus retries). Live
  debugging burns it fast — batch fixes, then test once. Top-up
  ($10 → 1000/day) is the owner's money decision, never automatic.

## 10. Free-provider fallback: SandBase/DeepSeek works, Gemini does not

When OpenRouter's free daily quota (50/day) runs out, the agent has a
second free backend: DeepSeek V4.1 Flash via SandBase's OpenAI-compatible
endpoint (`https://api.sandbase.ai/v1`, model
`deepseek/deepseek-v4.1-flash:free`, $0, 30 req/min Bronze). OpenMinion's
"openai" provider accepts a `base_url`, and the SandBase credential's
placement is `bearer_header`, so the vault surrogate swaps in on the
Bearer token exactly like OpenRouter's. Verified live (HTTP 200) and
wired as `--profile sandbase` with `*-sandbase` agent profiles.

Gemini was tried and REJECTED for this use: its credential placement is
`x-goog-api-key`, but Google's `/v1beta/openai/` endpoint demands a
Bearer `Authorization` header — the surrogate never swaps into Bearer,
and the endpoint ignores `x-goog-api-key`. Dead end, do not retry.

Two gotchas:
- The OpenMinion runtime bootstrap builds the DEFAULT agent's provider
  eagerly, so a sandbase run still needs `OPENROUTER_API_KEY` exported
  (presence only — no calls go to OpenRouter). Export both keys.
- Background/proactive sessions run read-only for LLM egress: POSTs to
  chat-completion endpoints are `policy_denied` there (`proactivity_
  read_only_preparation`), even for allow-listed hosts. Live demo runs
  must happen in the main chat, never from a background session.
  (Git push to GitHub is likewise blocked there — commit locally, push
  from the main session.)

## 11. The task_update / question_quote trap (SandBase live run, 3 Dec)

OpenMinion injects a `task_update` argument into every tool schema on
an entry turn and instructs the model to include exactly one per
response. Its validator (`apply_condition_delta`) requires every
`set_conditions[].question_quote` to EQUAL the pending clarification
question — which is empty on a fresh turn. DeepSeek V4.1 Flash filled
`question_quote` with the user message on every condition, so
validation raised "Answer context must match the pending clarification
question", `apply_entry_task_context` answered with the safe
completion "I could not safely update the task conditions. Please
restate the current task and its required conditions.", and NO tool
ever executed — even though the model DID emit correct tool calls.
Diagnosed via `OPENMINION_LLM_DEBUG=1` traces
(`.openminion/traces/llm/openai-*.jsonl`) + reproducing the validator
call directly. Fix: agent instructions now say a task_update must
contain ONLY operation/expected_revision/user_quote/objective/
set_conditions (key + quote) and NEVER question_quote — a weaker
"leave out question_quote" phrasing was IGNORED twice; the explicit
field allow-list is what worked. Same patch without question_quote
validates (repro in /tmp/task-update-repro2.py). Lesson: when the
agent returns that safe-completion sentence, the tools never ran —
check the task_update, not the model.

Also: a turn has a 300s brain time budget (TIME_EXHAUSTED). The
verdict-sb-2 verdict turn hit it AFTER write_verdict succeeded, so
the evidence file was complete but the agent's final text was the
timeout message. Slow backends (SandBase ~25s/LLM call through the
loop) can hit this on the 3rd agent; the artifact still lands.
