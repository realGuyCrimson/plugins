# Beta Agent (Rust terminal runtime)

`from browser_use.beta import Agent` keeps the Python API but runs the loop in the Rust
`browser-use-terminal` runtime (an SDK server over stdio). The normal `browser_use.Agent` is
unaffected. Treat it as experimental.

## Runtime binary

Found in this order: `BROWSER_USE_TERMINAL_BINARY`, `browser-use-terminal` on PATH, then the
`browser-use-core` wheel from the `[core]` extra:

```bash
uv pip install --python .venv "<plugin-root>/runtime/browser-use[core]"
```

The binary is separate, closed-box software fetched from PyPI (or the vendor's installer).
This plugin does not vendor or review it; if local-only operation matters, inspect its
network use before relying on it. Its state lives in `BROWSER_USE_TERMINAL_HOME` (default
`~/.browser-use-terminal`). Check the setup with
`from browser_use.beta import find_browser_use_terminal_binary`.

## Use

```python
from browser_use.beta import Agent, BrowserProfile, ChatOpenAI

agent = Agent(
    task='Open https://news.ycombinator.com and return the top stories with points.',
    llm=ChatOpenAI(model='gpt-5.5'),
    browser_profile=BrowserProfile(headless=True, allowed_domains=['news.ycombinator.com']),
)
history = await agent.run(max_steps=12)
print(history.final_result())
```

- Models: `ChatOpenAI`, `ChatAnthropic`, `ChatOpenRouter`, `ChatDeepSeek` (import those two
  from `browser_use`) and `ChatLiteLLM` pass their keys and base URLs to the runtime.
  `browser_use.beta` also re-exports
  `ChatGoogle`, `ChatGroq`, `ChatMistral`, `ChatAzureOpenAI`, `ChatOCIRaw`, `ChatOllama`,
  `ChatVercel`.
- Existing browser: `BrowserSession(cdp_url=...)` or `BrowserProfile(cdp_url=...)`; the
  runtime also honors `BU_CDP_URL`.
- The same `Agent` instance continues one runtime session across follow-up `run()` calls.
- History comes back as a normal `AgentHistoryList`, so callbacks, structured output, usage and
  `final_result()` work as usual.

## Settings passed to the runtime

`llm` (provider, model), `llm_timeout`, `headless`, `keep_alive`, `cdp_url`, `headers`,
`user_agent`, `viewport`, `window_size`, `no_viewport`, `storage_state`, `downloads_path`,
`accept_downloads`, `allowed_domains`, `prohibited_domains` (as blocked domains),
`state_dir`, `output_model_schema`, `calculate_cost`, `max_actions_per_step`. Other
`Agent`/`BrowserProfile` options are ignored by this runtime.

## Website secrets

The runtime fills credentials without showing them to the model, from its own store:

```bash
printf '%s' "$PASSWORD"  | browser-use-terminal secrets set --domain example.com --name password --stdin
printf '%s' "$TOTP_SEED" | browser-use-terminal secrets set --domain example.com --name otp --totp --stdin
browser-use-terminal secrets list    # metadata only
```

Store the base32 TOTP seed, not a current code. Then run the Python agent against that domain
with `allowed_domains=['example.com']`.
