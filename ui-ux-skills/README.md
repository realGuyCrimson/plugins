# ui-ux-skills

A Claude Code plugin of 40 design-engineering skills: motion, interface polish, layout, color,
typography, accessibility, review and taste extraction. They are the work of three designers,
copied verbatim and packaged so one project can install all of them in one step.

## What it is

`ui-ux-skills` is a Claude Code plugin in the project's `web-design` marketplace (`.claude/plugins/`). The plugin ships one `skills/` tree,
so every skill is available as `ui-ux-skills:<name>` (and usually as `/<name>`).

Skills come in two invocation modes:

- **agent** — the model may invoke the skill on its own when the task matches.
- **manual-only** — the skill is listed in frontmatter with `disable-model-invocation: true`, so it
  only runs when you invoke it explicitly. These are mostly reviews, audits, routers and builders
  that make decisions best left to you.

## Install

From the project root:

```sh
claude plugin marketplace add ./.claude/plugins --scope project
claude plugin install ui-ux-skills@realguycrimson --scope project
```

Restart Claude Code after installing.

## Upstream sources

- Emil Kowalski's skills — https://github.com/emilkowalski/skills
- Jakub Krehel's skills — the Jakub Krehel bundle (distributed as a skill bundle by the author)
- ibelick's skills — https://github.com/ibelick/skills (`extract-taste`)

The skill bodies are copied as they were published. Only the `disable-model-invocation` line in
each `SKILL.md` frontmatter was added or removed to set the invocation mode, and Codex-only
`agents/openai.yaml` files were dropped.

## Licences

No LICENSE files came with the copies, so this repository carries none and declares none. Before
redistributing or publishing this plugin, check the licence of each upstream source above and add
the required licence texts here. The upstream authors are Emil Kowalski, Jakub Krehel and
Julien Thibeaut (ibelick).

## Skills

| Skill | Source | Invocation |
| --- | --- | --- |
| animate | emilkowalski/skills | agent |
| animate-expo | emilkowalski/skills | agent |
| animation-performance | emilkowalski/skills | agent |
| animation-vocabulary | emilkowalski/skills | agent |
| apple-design | emilkowalski/skills | agent |
| ask-emil | emilkowalski/skills | manual-only |
| ask-sonner | emilkowalski/skills | agent |
| break-ui | emilkowalski/skills | manual-only |
| choreograph | emilkowalski/skills | agent |
| emil-design-eng | emilkowalski/skills | agent |
| find-animation-opportunities | emilkowalski/skills | manual-only |
| fix-layout-shift | emilkowalski/skills | manual-only |
| gestures | emilkowalski/skills | agent |
| improve-animations | emilkowalski/skills | manual-only |
| interrupt-ui | emilkowalski/skills | manual-only |
| learn-taste | emilkowalski/skills | manual-only |
| mobile-native | emilkowalski/skills | agent |
| pick-ui-library | emilkowalski/skills | agent |
| prototype | emilkowalski/skills | manual-only |
| remove-animations | emilkowalski/skills | manual-only |
| review-animations | emilkowalski/skills | manual-only |
| write-swift | emilkowalski/skills | agent |
| afk | Jakub Krehel bundle | manual-only |
| better-accessibility | Jakub Krehel bundle | agent |
| better-colors | Jakub Krehel bundle | agent |
| better-interface | Jakub Krehel bundle | agent |
| better-layout | Jakub Krehel bundle | agent |
| better-motion | Jakub Krehel bundle | manual-only |
| better-typography | Jakub Krehel bundle | agent |
| better-ui | Jakub Krehel bundle | agent |
| better-writing | Jakub Krehel bundle | agent |
| break | Jakub Krehel bundle | manual-only |
| build-design | Jakub Krehel bundle | agent |
| explain-interface | Jakub Krehel bundle | manual-only |
| interface-review | Jakub Krehel bundle | manual-only |
| state-machine | Jakub Krehel bundle | manual-only |
| upskill | Jakub Krehel bundle | manual-only |
| variant | Jakub Krehel bundle | manual-only |
| viewport-audit | Jakub Krehel bundle | manual-only |
| extract-taste | ibelick/skills | manual-only |
