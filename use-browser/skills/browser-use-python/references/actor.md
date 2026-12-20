# Actor API: deterministic steps

`Browser` → `Page` → `Element` / `Mouse`, built on CDP. It looks like Playwright but is a
smaller, different API: CSS lookups return immediately without waiting for visibility, you
own the waiting after navigation, and `evaluate` takes arrow functions (`() => ...`). Mix it
with an `Agent` on the same browser: scripted steps where you know the page, the agent where
you do not.

```python
from browser_use import Agent, Browser, ChatOpenAI

llm = ChatOpenAI(model='gpt-4.1-mini')
browser = Browser()
await browser.start()

page = await browser.new_page('https://github.com/login')
field = await page.must_get_element_by_prompt('username field', llm=llm)
await field.fill('my-user')

await Agent(task='Finish logging in and open my repositories', llm=llm, browser=browser).run()
await browser.stop()
```

## Browser

`await browser.new_page(url=None)`, `await browser.get_pages()`, `await browser.get_current_page()`,
`await browser.must_get_current_page()`, `await browser.close_page(page_or_target_id)`.

## Page

| Group | Methods |
|---|---|
| Navigate | `goto(url)` / `navigate(url)`, `go_back()`, `go_forward()`, `reload()` |
| Find | `get_elements_by_css_selector(sel)`, `get_element(backend_node_id)`, `get_element_by_prompt(prompt, llm)` (or `None`), `must_get_element_by_prompt(prompt, llm)` (raises) |
| Run | `evaluate('(a, b) => a + b', 1, 2)` returns a string, `press('Enter')` / `press('Control+A')`, `hold_key(key, duration)`, `set_viewport_size(w, h)` |
| Read | `get_url()`, `get_title()`, `get_target_info()`, `screenshot(format='png', quality=None, clip=None)` returns base64 |
| Extract | `extract_content(prompt, PydanticModel, llm)` returns the model instance |
| Mouse | `mouse = await page.mouse` |

## Element

| Group | Methods |
|---|---|
| Act | `click(button='left', click_count=1, modifiers=None)`, `fill(value, clear=True)`, `hover()`, `focus()`, `check()`, `select_option(values)`, `drag_to(target_element_or_position)`, `set_input_files(paths)`, `scroll_into_view()` |
| Read | `get_attribute(name)`, `get_bounding_box()`, `get_basic_info()`, `screenshot(format='png')`, `evaluate('() => this.textContent')` (`this` is the element) |

## Mouse

`click(x, y, button='left', click_count=1)`, `move(x, y, steps=1)`, `down()`, `up()`,
`scroll(x=0, y=0, delta_x=None, delta_y=None)`.

## Habits that keep scripts stable

- Wait after anything that navigates (`asyncio.sleep`, or poll `get_url()` / an element).
- Check that lookups returned elements before acting; retry flaky steps.
- Verify state changes by URL, title or a re-read element, not by the absence of errors.
- Always `await browser.stop()` (or `kill()`) in a `finally` block.
