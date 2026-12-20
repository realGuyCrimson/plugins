# Agent

```python
from browser_use import Agent, ChatOpenAI

agent = Agent(task='Search for the latest AI news', llm=ChatOpenAI(model='gpt-4.1-mini'))
history = await agent.run(max_steps=500)       # or agent.run_sync() outside async code
```

## Parameters

Defaults are those of the shipped code.

**Core:** `task`, `llm`, `browser` (alias `browser_session`), `browser_profile`, `tools` (alias
`controller`), `output_model_schema` (Pydantic model for structured output),
`sensitive_data`, `initial_actions`, `available_file_paths`, `file_system_path`.

**Model use**

| Parameter | Default | Notes |
|---|---|---|
| `use_vision` | `True` | `'auto'` adds a screenshot tool and looks only on request; `False` never sends screenshots |
| `vision_detail_level` | `'auto'` | `'low'` / `'high'` |
| `llm_screenshot_size` | `None` | `(w, h)` resize for the model; auto `(1400, 850)` for Claude Sonnet |
| `page_extraction_llm` | `llm` | A small fast model is enough for the `extract` action |
| `fallback_llm` | `None` | Used after the primary exhausts its retries on 401/402/429/5xx; stays for the run (`agent.is_using_fallback_llm`, `agent.current_llm_model`) |
| `use_thinking` | `True` | Explicit reasoning field |
| `flash_mode` | `False` | Skips evaluation, next goal and thinking; also disables planning |
| `enable_planning` | `True` | With `planning_replan_on_stall=3`, `planning_exploration_limit=5` |
| `use_judge` | `True` | Grades the finished run with `judge_llm` (default `llm`); `ground_truth=` for a known answer; read `history.is_judged()` / `history.judgement()` |
| `override_system_message` / `extend_system_message` | `None` | Replace or extend the built-in prompt. No system prompt is needed otherwise |
| `sample_images` | `None` | List of `ContentPartTextParam` / `ContentPartImageParam` shown as task context |
| `include_attributes` | default set | HTML attributes kept in the page representation |
| `max_clickable_elements_length` | `40000` | Cap on the serialized interactive elements |

**Behavior and limits**

| Parameter | Default | Notes |
|---|---|---|
| `max_actions_per_step` | `5` | Several actions per step, stopping when the page changes |
| `max_failures` | `5` | Consecutive failed steps before giving up |
| `final_response_after_failure` | `True` | One last model call with partial results after `max_failures` |
| `step_timeout` | `180` | Seconds per step |
| `llm_timeout` | per model | 30 (Groq), 75 (Gemini, others), 90 (Gemini 3 Pro, o3, Claude, DeepSeek) |
| `max_history_items` | `None` | Steps kept in model memory; `None` keeps all |
| `message_compaction` | `True` | Summarize old history to save context |
| `loop_detection_enabled` | `True` | Window `loop_detection_window=20` |
| `directly_open_url` | `True` | A URL in the task is opened before the first step |
| `demo_mode` | `None` | Side panel streaming agent logs inside a headful browser |
| `generate_gif` | `False` | `True` or a path |
| `save_conversation_path` | `None` | Writes every model exchange |
| `calculate_cost` | `False` | Token cost tracking (`history.usage`) |
| `display_files_in_done_text` | `True` | |
| `enable_signal_handler` | `True` | Ctrl+C pauses, a second Ctrl+C exits |

**Callbacks:** `register_new_step_callback(state, model_output, step)`,
`register_done_callback(history)`, `register_should_stop_callback()` (async, return `True` to
stop), `register_external_agent_status_raise_error_callback()`. Sync or async.

## Running and controlling

- `await agent.run(max_steps=500, on_step_start=hook, on_step_end=hook)`; `agent.run_sync(...)`.
- `agent.add_new_task('...')` then `await agent.run()` continues in the same browser and memory
  (use `Browser(keep_alive=True)`).
- `agent.pause()`, `agent.resume()`, `agent.stop()`.
- `agent.save_history('run.json')`, `agent.detect_variables()` (emails, names, dates found in
  the run), `await agent.load_and_rerun('run.json', variables={...}, ai_step_llm=..., summary_llm=...)`
  replays a run with substituted values; `extract` steps are re-evaluated by a model and the
  last result is an AI summary of the rerun.

## History

```python
history.final_result()        # last extracted content
history.structured_output     # parsed output_model_schema instance
history.is_done(); history.is_successful(); history.has_errors()
history.urls(); history.action_names(); history.extracted_content(); history.errors()
history.model_actions(); history.model_outputs(); history.model_thoughts(); history.action_results()
history.screenshots(); history.screenshot_paths(); history.number_of_steps(); history.total_duration_seconds()
history.usage                 # with calculate_cost=True
```

Structured output: `Agent(..., output_model_schema=Posts)`, then `history.structured_output`
or `Posts.model_validate_json(history.final_result())`.

## Hooks

`on_step_start` / `on_step_end` are async functions taking the agent. They can read and change
anything: `agent.task`, `agent.settings`, `agent.state`, `agent.history`, `agent.sensitive_data`
(mutable), `agent.tools.registry.execute_action('click', {'index': 1}, browser_session=...)`,
and the browser:

```python
async def hook(agent):
    state = await agent.browser_session.get_browser_state_summary()
    cdp = await agent.browser_session.get_or_create_cdp_session()
    doc = await cdp.cdp_client.send.DOM.getDocument(session_id=cdp.session_id)
    html = await cdp.cdp_client.send.DOM.getOuterHTML(params={'nodeId': doc['root']['nodeId']}, session_id=cdp.session_id)
    if '/finished' in state.url:
        agent.pause()
```

Hooks run on the agent's loop: keep them quick, raise `step_timeout` if they are slow, and
prefer a custom tool when the model should decide when to act.

## Prompting

- Be specific: numbered steps, exact URLs, the output you want and where to save it.
- Name actions when you know them: "use `extract` with the query ...", "use `send_keys`
  with `Tab Tab Enter`" (built-in names in `tools.md`).
- Give fallbacks: "if the button cannot be clicked, use keyboard navigation"; "if blocked,
  search for the information elsewhere".
- Route sensitive steps to tools: "for the 2FA code use `get_2fa_code`; never read codes from
  the page".

## Timeout environment variables

Seconds; set before the agent starts. Each is `TIMEOUT_<EventName>`.

| Events | Default |
|---|---|
| `NavigateToUrlEvent`, `BrowserStateRequestEvent`, `UploadFileEvent`, `FileDownloadedEvent`, `TabCreatedEvent`, `NavigationStartedEvent`, `NavigationCompleteEvent`, `BrowserStartEvent`, `BrowserLaunchEvent`, `BrowserKillEvent`, `BrowserConnectedEvent`, `BrowserStoppedEvent`, `BrowserErrorEvent`, `BrowserReconnectingEvent`, `BrowserReconnectedEvent`, `StorageStateSavedEvent`, `StorageStateLoadedEvent` | 30 |
| `TypeTextEvent`, `SendKeysEvent`, `WaitEvent` | 60 |
| `BrowserStopEvent`, `SaveStorageStateEvent`, `LoadStorageStateEvent` | 45 |
| `ClickElementEvent`, `ClickCoordinateEvent`, `ScreenshotEvent`, `GetDropdownOptionsEvent`, `ScrollToTextEvent`, `GoBackEvent`, `GoForwardEvent`, `RefreshEvent` | 15 |
| `SwitchTabEvent`, `CloseTabEvent`, `AgentFocusChangedEvent`, `TargetCrashedEvent` | 10 |
| `ScrollEvent`, `SelectDropdownOptionEvent` | 8 |
| `DownloadStartedEvent`, `DownloadProgressEvent` | 5 |
| `TabClosedEvent` | 3 |
| `BrowserSessionEventBusStopOnAgentClose` | 1 |

Other env vars: `BROWSER_USE_LOGGING_LEVEL` (`debug`, `info`, `result`), `BROWSER_USE_HEADLESS`,
`BROWSER_USE_DISABLE_EXTENSIONS=1`, `DEFAULT_LLM`.
