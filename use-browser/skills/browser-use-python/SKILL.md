---
name: browser-use-python
description: >-
  Write Python with the browser_use library: autonomous LLM browser agents (Agent), Browser and
  BrowserProfile config, custom Tools and actions, 15+ LLM providers, structured output,
  sensitive data and 2FA, hooks, the Actor API, MCP client tools, the Rust-backed beta Agent,
  toolsets for Claude, and cost or trace monitoring. Use when code imports browser_use or the user
  wants an AI agent that browses on its own. To drive a browser yourself, use browser-use.
---

# browser-use-python: build browser agents in Python

`browser_use` runs an LLM loop that reads the page, picks actions and acts until the task is
done. It is async Python 3.11+. The plugin ships a local-only build in
`<plugin-root>/runtime/browser-use` (the plugin root is two folders above this skill): no
cloud browser, no hosted model, no telemetry, no version check.

## Install into the user's project

```bash
uv pip install --python .venv <plugin-root>/runtime/browser-use   # or: python <plugin-root>/scripts/install.py --no-cli --library .venv
uvx playwright install chromium --no-shell                        # a local Chromium; add --with-deps on Linux
```

Use `uv`, not bare `pip`. Do not install `browser-use` from PyPI: that is the upstream build
with cloud features. Extras live in the same folder: `.../browser-use[aws]`, `[oci]`,
`[video]`, `[core]` (the beta Agent's terminal runtime).

## Minimal agent

```python
import asyncio
from dotenv import load_dotenv
from browser_use import Agent, ChatOpenAI

load_dotenv()  # OPENAI_API_KEY=...

async def main():
    agent = Agent(task='Find the number 1 post on Show HN', llm=ChatOpenAI(model='gpt-4.1-mini'))
    history = await agent.run()
    print(history.final_result())

asyncio.run(main())
```

## Rules that prevent most bugs

- `Agent` needs a model: `llm=...`, or the `DEFAULT_LLM` env var (`provider_model`, e.g.
  `openai_gpt_4o`). Pick a provider the user already has a key for (`references/models.md`).
  Keep model names exactly as the user gives them; new models appear constantly.
- `Browser` is `BrowserSession`; pass it as `browser=`. `BrowserProfile` holds the same
  settings for reuse. `controller=`/`browser_session=` are old aliases.
- Custom tool parameters are injected **by name**: `browser_session: BrowserSession`, not
  `browser: Browser`. A wrong name fails silently.
- Defaults that matter: `run(max_steps=500)`, `max_actions_per_step=5`, `max_failures=5`,
  `use_vision=True`, `step_timeout=180`, `use_judge=True` (one extra LLM call grading the
  run). The browser launches headful when a display exists, with uBlock Origin, a cookie
  banner handler and ClearURLs loaded.
- `history.is_done()` only means the agent emitted `done`; `is_successful()` is its own
  verdict. Verify important outcomes (orders, submissions) in the destination system.
- Real logins: `Browser.from_system_chrome()` reuses the user's Chrome profile (close Chrome
  first) or `storage_state='auth.json'`. Secrets go in `sensitive_data`, never in `task`.
- Restrict reach with `Browser(allowed_domains=[...])` whenever credentials are involved.

## References

| Need | Read |
|---|---|
| Agent parameters, run/history API, structured output, prompting, hooks, callbacks, judge, rerun, timeouts | `references/agent.md` |
| Browser parameters, real Chrome, profiles, CDP and remote browsers, proxy, auth, 2FA, recording | `references/browser.md` |
| Custom tools, injected parameters, domain filters, built-in actions, ActionResult, MCP client tools | `references/tools.md` |
| LLM providers, env vars, OpenAI-compatible endpoints, open-weights model | `references/models.md` |
| Actor API: Page, Element, Mouse for deterministic steps | `references/actor.md` |
| Beta Agent on the Rust terminal runtime | `references/beta-agent.md` |
| Toolsets for Claude, Playwright sharing, Laminar, OpenLIT, cost tracking | `references/integrations.md` |
| Recipes: fast agent, parallel agents, follow-up tasks, secure setup, sensitive data, image context, PDFs, downloads, CAPTCHAs, production | `references/recipes.md` |
