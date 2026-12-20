// OpenCode V2 plugin for use-browser. Loaded through the plugin root's index.ts.
//
// Registers the plugin's skills in place (so their relative paths and <plugin-root> keep
// working), one /<skill> command per skill, the browser-harness MCP server when the `mcp`
// option is set, and a shell hook that keeps uv's tool bin dir on PATH.
//
// Options (opencode.json(c) object form): { "skills": true, "commands": true, "mcp": false, "path": true }
// `mcp` may also be an object of extra server fields, e.g. { "codemode": false }.
import type { Plugin } from "@opencode/plugin"
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs"
import { homedir } from "node:os"
import { delimiter, join } from "node:path"
import { fileURLToPath } from "node:url"

const ID = "use-browser"
const MCP_SERVER = "browser-harness"
const MCP_COMMAND = "browser-harness-mcp"
const ROOT = fileURLToPath(new URL("..", import.meta.url))
const WINDOWS = process.platform === "win32"

interface SkillFile {
  id: string
  name: string
  description: string
  path: string
  content: string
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
      data[key] = style ? "" : value.replace(/^(["'])(.*)\1$/, "$2")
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
      skills.push({
        id: entry.name,
        name: data.name || entry.name,
        description: data.description ?? "",
        path,
        content: body.trim() + "\n",
      })
    } catch (error) {
      console.error(`[${ID}] skipped skill ${entry.name}:`, error)
    }
  }
  return skills.sort((a, b) => a.id.localeCompare(b.id))
}

// First clause of the skill description, e.g. "Install and connect the use-browser plugin".
function summary(description: string): string {
  return description.split(/[:.](?:\s|$)/)[0].trim() || description
}

// Where `uv tool install` puts executables (uv's own lookup order).
function uvToolBin(): string {
  const env = process.env
  if (env.UV_TOOL_BIN_DIR) return env.UV_TOOL_BIN_DIR
  if (env.XDG_BIN_HOME) return env.XDG_BIN_HOME
  if (env.XDG_DATA_HOME) return join(env.XDG_DATA_HOME, "..", "bin")
  return join(homedir(), ".local", "bin")
}

function samePath(a: string, b: string): boolean {
  const norm = (p: string) => p.replace(/[\\/]+$/, "")
  return WINDOWS ? norm(a).toLowerCase() === norm(b).toLowerCase() : norm(a) === norm(b)
}

function findExecutable(name: string): string | undefined {
  const exts = WINDOWS ? (process.env.PATHEXT ?? ".EXE;.CMD;.BAT").split(";") : [""]
  const dirs = [...(process.env.PATH ?? "").split(delimiter), uvToolBin()].filter(Boolean)
  for (const dir of dirs) {
    for (const ext of exts) {
      const candidate = join(dir, name + ext.toLowerCase())
      try {
        if (statSync(candidate).isFile()) return candidate
      } catch {}
    }
  }
}

const plugin: Plugin.Plugin = {
  id: ID,
  async setup(ctx) {
    const options = ctx.options
    const skills = options.skills === false ? [] : loadSkills()

    if (skills.length) {
      await ctx.skill.transform((editor) => {
        for (const skill of skills) editor.add(skill as Parameters<typeof editor.add>[0])
      })
    }

    if (skills.length && options.commands !== false) {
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

    if (options.mcp) {
      const extra = typeof options.mcp === "object" ? options.mcp : {}
      const command = findExecutable(MCP_COMMAND) ?? MCP_COMMAND
      await ctx.mcp.transform((editor) => {
        editor.set(MCP_SERVER, { ...extra, type: "local", command: [command] } as Parameters<typeof editor.set>[1])
      })
    }

    // The OpenCode service keeps the PATH it started with, so a runtime installed during a
    // session (`uv tool install` into ~/.local/bin) would otherwise stay invisible to the shell.
    if (options.path !== false) {
      await ctx.shell.hook("create.before", (event) => {
        const bin = uvToolBin()
        const key =
          Object.keys(event.env).find((k) => k.toUpperCase() === "PATH") ??
          Object.keys(process.env).find((k) => k.toUpperCase() === "PATH") ??
          "PATH"
        const current = event.env[key] ?? process.env[key] ?? ""
        if (current.split(delimiter).some((dir) => samePath(dir, bin)) || !existsSync(bin)) return
        event.env[key] = current ? current + delimiter + bin : bin
      })
    }
  },
}

export default plugin
