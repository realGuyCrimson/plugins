# scrolltide-skills

The five Scrolltide house-style build skills, packaged as a plugin. Each skill carries its own
`SKILL.md`, `house-style.md`, `checks.md`, patterns and scripts; read those, not this file.

| Skill | Builds |
| --- | --- |
| `scrolltide-ai-studio` | Scroll-driven sites: pinned scroll films, parallax scenes, self-drawing paths, sideways reels |
| `scrolltide-components` | Interactive components: tilting cards, WebGL buttons, carousels, particle fields, toggles |
| `scrolltide-sections` | Page sections that drop into an existing site: footers, pricing, FAQs, calls to action |
| `scrolltide-shaders` | Single-file WebGL2 shader backgrounds |
| `scrolltide-ui` | Application screens with data that adds up: dashboards, tables, charts |

All five are agent-invoked (their descriptions trigger them). Namespaced as
`scrolltide-skills:<skill>`.

`scrolltide-shaders` points at `resources/radiant/` in the Scrolltide project root, which this plugin
does not include, so that skill assumes it is used inside the Scrolltide project.

## Install

Part of the `realguycrimson` marketplace. In a terminal:

```sh
claude plugin marketplace add realGuyCrimson/plugins
claude plugin install scrolltide-skills@realguycrimson
```

Restart Claude Code after installing.
