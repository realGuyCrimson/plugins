# Recipes

Short patterns; parameters are explained in `agent.md` and `browser.md`. All snippets run
inside `async def main()` with `llm` defined.

## Fast agent

```python
from browser_use import Agent, BrowserProfile, ChatGroq

agent = Agent(
    task=task,
    llm=ChatGroq(model='meta-llama/llama-4-maverick-17b-128e-instruct', temperature=0.0),  # or ChatGoogle('gemini-flash-lite-latest')
    flash_mode=True,
    browser_profile=BrowserProfile(minimum_wait_page_load_time=0.1, wait_between_actions=0.1, headless=True),
    extend_system_message='Be concise. Reach the goal in as few steps as possible; chain several actions per step.',
)
```

## Parallel agents

One browser per agent, each with its own profile folder (agents sharing a profile collide):

```python
async def run(task, i):
    browser = Browser(user_data_dir=f'./profiles/agent-{i}', headless=True)
    try:
        return await Agent(task=task, llm=llm, browser=browser).run()
    finally:
        await browser.kill()

results = await asyncio.gather(*(run(t, i) for i, t in enumerate(tasks)), return_exceptions=True)
```

## Follow-up tasks in one session

```python
browser = Browser(keep_alive=True)
await browser.start()
agent = Agent(task='Search GitHub for browser-use', llm=llm, browser=browser)
await agent.run()
agent.add_new_task('Open the first repository and report its star count')
await agent.run()          # same tabs, cookies and memory
await browser.kill()
```

For very long flows, keep the browser alive and hand it to a fresh `Agent` per phase.

## Sensitive data

The model sees only placeholder names; real values are typed into the page after the model
call and are filtered from logs and history.

```python
agent = Agent(
    task='Log into example.com as x_user with password x_pass',
    llm=llm,
    sensitive_data={
        'https://*.example.com': {'x_user': 'me@example.com', 'x_pass': '...'},   # per-domain
        'https://google.com': {'g_email': '...', 'g_pass': '...'},
        # or flat: {'x_user': ..., 'x_pass': ...} for every site
    },
    use_vision=False,                                   # keep secrets out of screenshots
    browser=Browser(allowed_domains=['*.example.com', 'google.com']),
)
```

Prefer `storage_state` over passwords; TOTP secrets go under a `*bu_2fa_code` key
(`browser.md`).

## Locked-down setup

```python
agent = Agent(
    task=task,
    llm=ChatAzureOpenAI(model='gpt-4.1-mini'),           # data stays in your Azure tenant
    browser_profile=BrowserProfile(allowed_domains=['*.google.com', 'example.com'], enable_default_extensions=False),
    sensitive_data={'company_name': 'Acme'},
)
```

Block lists scale: `prohibited_domains` with 400k+ entries is fine (converted to a set).

## Structured output

```python
class Post(BaseModel):
    title: str
    url: str

class Posts(BaseModel):
    posts: list[Post]

history = await Agent(task='First 5 Show HN posts', llm=llm, output_model_schema=Posts).run()
posts = history.structured_output   # or Posts.model_validate_json(history.final_result())
```

## Grade a run against a known answer

```python
history = await Agent(task=task, llm=llm, judge_llm=llm, ground_truth='17').run()
if history.is_judged():
    print(history.judgement())
```

## Replay a run with new data

```python
agent.save_history('run.json')
variables = agent.detect_variables()            # {'email': DetectedVariable(original_value=...), ...}
results = await Agent(task='', llm=llm).load_and_rerun('run.json', variables={'email': 'new@example.com'})
print(results[-1].extracted_content, results[-1].success)   # AI summary of the rerun
```

## Show the model a reference image

```python
from browser_use.llm.messages import ContentPartImageParam, ContentPartTextParam, ImageURL

sample_images = [
    ContentPartTextParam(text='Label 1 marks the Images button.'),
    ContentPartImageParam(image_url=ImageURL(url=f'data:image/png;base64,{b64}', media_type='image/png')),
]
agent = Agent(task='Open google.com and click the Images button', llm=llm, sample_images=sample_images)
```

## Stop from outside

```python
async def should_stop() -> bool:
    return stop_event.is_set()

agent = Agent(task=task, llm=llm, register_should_stop_callback=should_stop)
```

`agent.pause()` / `agent.resume()` / `agent.stop()` work from hooks or other tasks.

## Files, downloads and PDFs

- `Browser(downloads_path='~/Downloads/agent')` collects downloads; files the agent produces
  (saved PDFs, shared files) appear as `attachments` in `history.action_results()`.
- Ask for "save the page as a PDF named X in A4" to use the `save_as_pdf` action.
- `available_file_paths=[...]` lists files the agent may upload or read;
  `file_system_path=` sets its working folder for `write_file` / `read_file`.
- `Browser(record_video_dir='./recordings')` saves an MP4 (extra `[video]`);
  `generate_gif=True` makes a GIF of the run.

## CAPTCHAs

The library has no CAPTCHA solver and the agent does not try to break them. Fewer appear with
a real profile (`Browser.from_system_chrome()`) or a residential proxy (`ProxySettings`). If
you need solving, add a custom tool that calls a service you control. No setup guarantees a
site will not challenge you.

## Production

Run the library and its browser on your own infrastructure (any container with Chromium;
`chromium_sandbox` turns itself off inside Docker). Use `storage_state` for logins,
`headless=True`, `allowed_domains`, `max_steps` and `step_timeout` limits, and verify outcomes
in the destination system rather than trusting `is_successful()`.

## Human in the loop

```python
@tools.action('Ask the human for help')
def ask_human(question: str) -> str:
    return input(f'{question} > ')
```
