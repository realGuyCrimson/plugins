# Tools

Tools are the actions the agent can call. Add your own with `@tools.action(...)` and pass
`tools=tools` to the agent; the built-ins stay available.

```python
from browser_use import ActionResult, Agent, BrowserSession, Tools

tools = Tools()

@tools.action('Ask the human a question and return the answer')
async def ask_human(question: str, browser_session: BrowserSession) -> ActionResult:
    return ActionResult(extracted_content=f'The human said: {input(question + " > ")}')

agent = Agent(task='...', llm=llm, tools=tools)
```

- The first argument is the description the model reads to decide when to call the tool.
- `allowed_domains=['*.example.com']` (alias `domains`) hides the tool on other pages; the
  available set is recomputed every step. Glob patterns, no regex.
- `param_model=MyModel` declares parameters with a Pydantic model; plain typed arguments
  (including lists of Pydantic models) also work.
- `terminates_sequence=True` stops the remaining actions of the step after this one.
- Sync and async functions both work; return `str` or `ActionResult`.

## Injected parameters

Matched **by name**; a wrong name is silently treated as a model parameter.

| Name | Gives |
|---|---|
| `browser_session: BrowserSession` | The browser (CDP, pages, events) |
| `cdp_client` | Raw CDP client |
| `page_extraction_llm: BaseChatModel` | The extraction model, for your own LLM calls |
| `file_system: FileSystem` | The agent's working files |
| `available_file_paths: list[str]` | Files the agent may upload or read |
| `has_sensitive_data: bool` | Whether the call carries secrets |

Deterministic page work inside a tool:

```python
@tools.action('Click the submit button')
async def click_submit(browser_session: BrowserSession) -> ActionResult:
    page = await browser_session.must_get_current_page()
    buttons = await page.get_elements_by_css_selector('button[type="submit"]')
    if not buttons:
        return ActionResult(error='No submit button')
    await buttons[0].click()
    return ActionResult(extracted_content='Clicked submit')
```

`Page` and `Element` methods are in `actor.md`. Lower level: dispatch browser events, e.g.
`browser_session.event_bus.dispatch(UploadFileEvent(node=node, file_path=path))` with a node
from `await browser_session.get_dom_element_by_index(index)`.

## ActionResult

| Field | Default | Meaning |
|---|---|---|
| `extracted_content` | `None` | Result shown to the model (same as returning a string) |
| `long_term_memory` | `None` | Kept in every later step; replaces `extracted_content` there |
| `include_extracted_content_only_once` | `False` | Show the full content once, then only `long_term_memory` |
| `error` | `None` | Error text; exceptions in tools set it automatically |
| `is_done` | `False` | Ends the whole task |
| `success` | `None` | Task verdict, only with `is_done=True` |
| `attachments` | `None` | Files to show the user |
| `metadata` | `None` | Debug and tracing data |

Context strategy: short results as plain strings; large results as `extracted_content` with
`include_extracted_content_only_once=True` plus a one-line `long_term_memory` (the full text is
saved to a file the agent can read later); results the model needs only as a fact,
`long_term_memory` alone.

## Built-in actions

| Area | Actions |
|---|---|
| Navigation | `search` (DuckDuckGo, Google, Bing), `navigate`, `go_back`, `wait` |
| Interaction | `click` (index or coordinates), `input` (clears unless `clear=False`), `send_keys`, `scroll` (pages or an element), `find_text` (scroll to text), `upload_file` |
| Forms | `dropdown_options`, `select_dropdown` |
| Tabs | `switch`, `close` |
| Reading | `extract` (LLM over page markdown, `extract_links`, `extract_images`, `start_from_char`), `search_page` (grep page text, no LLM), `find_elements` (CSS query, no LLM), `screenshot` |
| JavaScript | `evaluate` |
| Files | `write_file` (overwrite or `append`), `replace_file`, `read_file` (txt, md, json, csv, pdf, docx, images), `save_as_pdf` (paper size, landscape, header/footer) |
| Finish | `done` (structured when `output_model_schema` is set) |

Remove some: `Tools(exclude_actions=['search', 'wait'])`. Run one directly:
`await tools.registry.execute_action('click', {'index': 3}, browser_session=browser)`.

## Tools from an MCP server

`MCPClient` launches a local stdio MCP server and registers its tools:

```python
from browser_use.mcp.client import MCPClient

client = MCPClient(server_name='time', command='uvx', args=['mcp-server-time==2026.8.18', '--local-timezone=UTC'])
try:
    await client.register_to_tools(tools, tool_filter=['get_current_time'], prefix='time_')
    await Agent(task='Use time_get_current_time to report the UTC time', llm=llm, tools=tools).run()
finally:
    await client.disconnect()
```

`tool_filter` uses the server's names; `prefix` renames them for the agent. Keep the client
connected until the run ends and create a new one per run. It supports stdio only, has a
~10 s connection budget and reads one `tools/list` page. Only run servers you trust: they
execute locally.
