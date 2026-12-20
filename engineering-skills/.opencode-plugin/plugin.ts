// OpenCode V2 plugin for engineering-skills. Loaded through the plugin root's index.ts.
//
// Registers every skill under skills/ in place (absolute SKILL.md paths, so relative links
// and the plugin root keep working), plus one /<skill> command per skill. No MCP server
// and no shell hook.
import type { Plugin } from "@opencode/plugin"
import { existsSync, readdirSync, readFileSync } from "node:fs"
import { join } from "node:path"
import { fileURLToPath } from "node:url"

const ID = "engineering-skills"
const ROOT = fileURLToPath(new URL("..", import.meta.url))

interface SkillFile {
  id: string
  name: string
  description: string
  path: string
  content: string
  autoinvoke?: false
}

function unquote(value: string): string {
  const quoted = /^(["'])([\s\S]*)\1$/.exec(value)
  if (!quoted) return value
  const body = quoted[2]
  return quoted[1] === "'"
    ? body.replace(/''/g, "'")
    : body.replace(/\\(["\\])/g, "$1")
}

// Enough YAML for SKILL.md frontmatter: `key: value`, quoted values and >- / | blocks.
function parseFrontmatter(text: string): { data: Record<string, string>; body: string } {
  const match = /^---\n([\s\S]*?)\n---\n?/.exec(text)
  if (!match) return { data: {}, body: text }
  const data: Record<string, string> = {}
  let key: string | undefined
  let style = ""
  for (const line of match[1].split("\n")) {
    const top = /^([A-Za-z0-9_-]+):\s*(.*)$/.exec(line)
    if (top && !line.startsWith(" ")) {
      key = top[1]
      const value = top[2].trim()
      style = /^[>|]-?$/.test(value) ? value[0] : ""
      data[key] = style ? "" : unquote(value)
    } else if (key && style && line.startsWith(" ")) {
      const part = line.trim()
      data[key] = data[key] ? data[key] + (style === "|" ? "\n" : " ") + part : part
    }
  }
  return { data, body: text.slice(match[0].length) }
}

function loadSkills(): SkillFile[] {
  const dir = join(ROOT, "skills")
  const skills: SkillFile[] = []
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const path = join(dir, entry.name, "SKILL.md")
    if (!entry.isDirectory() || !existsSync(path)) continue
    try {
      const { data, body } = parseFrontmatter(readFileSync(path, "utf8").replace(/\r\n/g, "\n"))
      const skill: SkillFile = {
        id: entry.name,
        name: data.name || entry.name,
        description: data.description ?? "",
        path,
        content: body.trim() + "\n",
      }
      // Frontmatter that forbids model invocation maps to OpenCode's autoinvoke: false.
      if (data["disable-model-invocation"] === "true") skill.autoinvoke = false
      skills.push(skill)
    } catch (error) {
      console.error(`[${ID}] skipped skill ${entry.name}:`, error)
    }
  }
  return skills.sort((a, b) => a.id.localeCompare(b.id))
}

// First clause of the skill description, e.g. "Find what a change could break".
function summary(description: string): string {
  return description.split(/[:.](?:\s|$)/)[0].trim() || description
}

const plugin: Plugin.Plugin = {
  id: ID,
  async setup(ctx) {
    const skills = loadSkills()

    if (skills.length) {
      await ctx.skill.transform((editor) => {
        for (const skill of skills) editor.add(skill as Parameters<typeof editor.add>[0])
      })
    }

    if (skills.length) {
      await ctx.command.transform((editor) => {
        for (const skill of skills) {
          editor.add({
            name: skill.id,
            description: summary(skill.description),
            execute: async ({ sessionID, prompt, delivery }) => {
              const attached = (prompt.skills ?? []).filter((s) => s.id !== skill.id)
              await ctx.session.prompt({
                ...prompt,
                sessionID,
                delivery,
                text: prompt.text.trim() || `Use the ${skill.id} skill.`,
                skills: [...attached, { id: skill.id }],
              } as Parameters<typeof ctx.session.prompt>[0])
            },
          })
        }
      })
    }
  },
}

export default plugin
