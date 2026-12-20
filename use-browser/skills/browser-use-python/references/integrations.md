# Integrations

## Toolsets for Claude (Anthropic SDK)

Claude's browser toolset with browser_use as the driver: the Anthropic SDK owns the model
loop and tool runner; `BrowserUse` executes the 31 browser actions over CDP and `Bash` runs
local commands. Needs an Anthropic SDK release that ships `anthropic.tools.browser` and
`client.beta.messages.tool_runner`, `ANTHROPIC_API_KEY`, and Linux/macOS (`/bin/bash`) or WSL.

```bash
uv add anthropic && uv pip install <plugin-root>/runtime/browser-use
uv run python -c "from anthropic.tools.browser import LocalFilePolicy; from browser_use.integrations.toolsets_for_claude import Bash, BrowserUse; print('ok')"
```

```python
from pathlib import Path
from anthropic import AsyncAnthropic
from anthropic.tools.browser import LocalFilePolicy
from browser_use.integrations.toolsets_for_claude import Bash, BrowserUse

driver = BrowserUse(
    configs={k: {'enabled': True} for k in ('javascript_exec', 'file_upload', 'read_console', 'read_network')},
    confirm=lambda _: True,                                   # replace with a real approval callback
    file_policy=LocalFilePolicy(upload_roots=[Path('uploads'), Path('outputs')]),
)
bash = Bash(output_dir=Path('outputs'), timeout_seconds=120, max_output_bytes=50_000)

async with driver, AsyncAnthropic() as client:
    runner = client.beta.messages.tool_runner(
        model='claude-opus-5-5', max_tokens=32_768, max_iterations=100,
        tools=[driver, bash], system='Complete the task with the browser tools and Bash.',
        messages=[{'role': 'user', 'content': 'Save the first three HN titles and URLs to hn.json.'}],
    )
    final = await runner.until_done()
```

- Actions: navigation (`navigate`, `new_tab`, `list_tabs`, `switch_tab`, `close_tab`), page
  state (`screenshot`, `zoom`, `read_page`, `find`, `get_page_text`, `wait`), pointer (clicks,
  `hover`, mouse down/up/move, `left_click_drag`, `scroll`, `scroll_to`), input (`type`,
  `key`, `hold_key`, `form_input`, `file_upload`), diagnostics (`read_console`,
  `read_network`, `javascript_exec`). A bare `BrowserUse()` enables 27; the four in `configs`
  above are off by default.
- `file_upload` and `javascript_exec` require `confirm`. It is called per action and may be
  async; return `False` (or raise) to block. Example policy: prompt only when
  `context.member in {'file_upload', 'javascript_exec'}`, showing `context.tab_url` and
  `context.input.model_dump_json()`. Add checks for actions with side effects. Bash is not
  covered by `confirm`: omit it or apply your own policy.
- `BrowserUse()` owns a local Chromium; `BrowserUse(session)` borrows a connected
  `BrowserSession` that you close yourself.
- Remote browsers: upload paths must exist on the browser host. Stage files there, then map
  approved ids with `file_policy=LocalFilePolicy(upload_document_ids=ids)` and
  `document_resolver=lambda doc_id: remote_paths[doc_id]`. Download notices describe the
  browser host, not your machine.
- Bash strips ambient credentials and bounds time and output, but its working directory is not
  a sandbox: run untrusted tasks in a container.

## OpenAI browser toolset

The same pattern for OpenAI's Responses API, if the installed `openai` package ships
`openai.lib.browser`:

```python
from openai import AsyncOpenAI
from openai.lib.browser import BROWSER_MEMBERS, AsyncBrowserToolset
from openai.lib.responses_tool_runner import AsyncResponsesToolRunner
from browser_use.integrations.openai import Bash, BrowserUse

async with AsyncOpenAI() as client, BrowserUse() as driver:
    tools = AsyncBrowserToolset(driver, members=BROWSER_MEMBERS, confirm=confirm, url_policy=allow_url)
    runner = AsyncResponsesToolRunner(browser=tools, functions=[Bash(output_dir=Path('outputs'))])
    try:
        response = await runner.run(client, {'model': model, 'store': False, 'input': task}, max_steps=100)
    finally:
        runner.close(); tools.close()
```

`url_policy(context, url)` returns whether a navigation is allowed (e.g. only http/https, no
credentials in the URL).

## Playwright on the same Chrome

Start Chrome with `--remote-debugging-port=9222 --user-data-dir=<temp dir>`, then attach
both: Playwright with `await (await async_playwright().start()).chromium.connect_over_cdp('http://localhost:9222')`,
browser_use with `Browser(cdp_url='http://localhost:9222')`. Expose Playwright operations as
custom tools (fill by selector, screenshot, text by selector) and let the agent orchestrate.
Clean up both in `finally`.

## Gmail codes

```python
from browser_use.integrations.gmail import GmailService, register_gmail_actions
register_gmail_actions(tools, gmail_service=GmailService())   # or access_token=...
```

Needs a Google Cloud OAuth desktop client with the Gmail API enabled; save the credentials
file to `~/.config/browseruse/gmail_credentials.json`. The agent gains an action to read
recent emails for verification codes.

## Monitoring

**Cost:** `Agent(..., calculate_cost=True)`, then `history.usage` or
`await agent.token_cost_service.get_usage_summary()`. Prices come from LiteLLM's public price
list (fetched from GitHub and cached); override with `BROWSER_USE_MODEL_PRICING_URL`.

**Laminar** (opt-in, self-hostable): `uv pip install lmnr`, then
`Laminar.initialize(project_api_key=os.environ['LMNR_PROJECT_API_KEY'])` before creating
agents. It records agent steps, costs and a browser session replay aligned with the timeline.

**OpenLIT / OpenTelemetry** (opt-in): `uv pip install openlit`, then `openlit.init()` or
`openlit.init(otlp_endpoint='http://localhost:4318')`. Spans cover model calls and browser
actions; send them to any OTLP backend (Jaeger, Grafana, Datadog...). Self-host:
`docker run -d -p 3000:3000 -p 4318:4318 openlit/openlit`.

Nothing is sent anywhere unless you initialize one of these yourself.
