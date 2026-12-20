#!/usr/bin/env python3
"""Release checks for the use-browser plugin. Stdlib only; exits 1 on any failure.

  python scripts/validate.py

Checks: skill frontmatter, per-skill Codex metadata, manifest agreement (incl. the OpenCode
entrypoint), derived files,
relative links inside skills, runtime versions, and strings that must never ship
(cloud endpoints, telemetry, host-only syntax).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN = {
	'posthog': 'telemetry client',
	'BH_TELEMETRY': 'telemetry switch',
	'ANONYMIZED_TELEMETRY': 'telemetry switch',
	'BROWSER_USE_API_KEY': 'cloud API key',
	'api.browser-use.com': 'cloud API',
	'cloud.browser-use.com': 'cloud dashboard',
	'cf.browser-use.com': 'vendor CDN',
	'docs.browser-use.com': 'hosted docs',
	'pypi.org/pypi/browser-': 'self-update check',
	'use_cloud': 'cloud browser',
}
# Skills must read the same in every host
HOST_ONLY = {
	'${CLAUDE_SKILL_DIR}': 'Claude-only path syntax',
	'${CLAUDE_PLUGIN_ROOT}': 'Claude-only path syntax',
	'/use-browser:': 'Claude-only skill route',
}
SCAN_SUFFIXES = {'.md', '.py', '.json', '.toml', '.yaml', '.js', '.ts', '.html'}
LINK = re.compile(r'`((?:references|domains)/[^`\s]+?\.(?:md|py))`')

errors: list[str] = []


def fail(msg: str) -> None:
	errors.append(msg)


def frontmatter(path: Path) -> dict[str, str]:
	text = path.read_text(encoding='utf-8')
	match = re.match(r'---\n(.*?)\n---\n', text, re.S)
	if not match:
		fail(f'{path}: missing frontmatter')
		return {}
	data: dict[str, str] = {}
	key = None
	for line in match.group(1).splitlines():
		top = re.match(r'([A-Za-z_-]+):\s*(.*)$', line)
		if top and not line.startswith(' '):
			key, value = top.group(1), top.group(2)
			data[key] = '' if value in ('>-', '>', '|', '|-') else value.strip('"')
		elif key and line.startswith('  '):
			data[key] = (data[key] + ' ' + line.strip()).strip()
		elif line.strip():
			fail(f'{path}: unparsed frontmatter line {line!r}')
	return data


def check_skills() -> list[str]:
	names = []
	for skill_md in sorted((ROOT / 'skills').glob('*/SKILL.md')):
		folder = skill_md.parent
		names.append(folder.name)
		data = frontmatter(skill_md)
		if set(data) != {'name', 'description'}:
			fail(f'{skill_md}: frontmatter keys must be exactly name + description, got {sorted(data)}')
		if data.get('name') != folder.name:
			fail(f'{skill_md}: name {data.get("name")!r} != folder {folder.name!r}')
		if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', folder.name) or len(folder.name) > 64:
			fail(f'{skill_md}: invalid skill name')
		description = data.get('description', '')
		if not 20 <= len(description) <= 1024:
			fail(f'{skill_md}: description length {len(description)} outside 20..1024')
		yaml = folder / 'agents' / 'openai.yaml'
		if not yaml.is_file() or 'display_name:' not in yaml.read_text(encoding='utf-8'):
			fail(f'{folder}: missing agents/openai.yaml with display_name')
		for md in folder.rglob('*.md'):
			if 'domains' in md.relative_to(folder).parts and md.name != 'INDEX.md':
				continue
			for ref in LINK.findall(md.read_text(encoding='utf-8')):
				base = folder / 'domains' if md.parent.name == 'domains' and not ref.startswith(('references/', 'domains/')) else folder
				if not (base / ref).exists() and not (folder / 'domains' / ref).exists():
					fail(f'{md.relative_to(ROOT)}: broken reference {ref}')
	if not names:
		fail('no skills found')
	return names


def check_manifests(names: list[str]) -> None:
	def load(rel: str) -> dict:
		return json.loads((ROOT / rel).read_text(encoding='utf-8'))

	claude = load('.claude-plugin/plugin.json')
	codex = load('.codex-plugin/plugin.json')
	kimi = load('kimi.plugin.json')
	market = load('.claude-plugin/marketplace.json')
	agents_market = load('.agents/plugins/marketplace.json')
	name, version = claude['name'], claude['version']
	if not re.fullmatch(r'\d+\.\d+\.\d+', version):
		fail(f'plugin version {version!r} is not semver')
	for label, data in (('codex', codex), ('kimi', kimi)):
		if (data.get('name'), data.get('version')) != (name, version):
			fail(f'{label} manifest name/version differ from .claude-plugin/plugin.json')
	if codex.get('skills') != './skills/':
		fail('codex manifest must point skills at ./skills/')
	if kimi.get('skills') != [f'./skills/{n}/' for n in names]:
		fail('kimi skill list does not match skills/')
	if [p['name'] for p in market['plugins']] != [name] or market['plugins'][0]['source'] != './':
		fail('.claude-plugin/marketplace.json must list this plugin at ./')
	entry = agents_market['plugins'][0]
	if entry['name'] != name or entry['source'] != {'source': 'local', 'path': './'}:
		fail('.agents/plugins/marketplace.json must list this plugin at ./')

	# OpenCode loads a local plugin directory only through its root index.ts
	index = ROOT / 'index.ts'
	if not index.is_file() or 'from "./.opencode-plugin/plugin.ts"' not in index.read_text(encoding='utf-8'):
		fail('index.ts must re-export ./.opencode-plugin/plugin.ts (the OpenCode entrypoint)')
	opencode = ROOT / '.opencode-plugin' / 'plugin.ts'
	if not opencode.is_file() or f'const ID = "{name}"' not in opencode.read_text(encoding='utf-8'):
		fail(f'.opencode-plugin/plugin.ts must declare const ID = "{name}"')


def check_derived() -> None:
	result = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'sync.py'), '--check'], capture_output=True, text=True)
	if result.returncode != 0:
		fail(result.stdout.strip() or result.stderr.strip())


def check_runtime() -> None:
	for pyproject in sorted((ROOT / 'runtime').glob('*/pyproject.toml')):
		match = re.search(r'^version = "([^"]+)"', pyproject.read_text(encoding='utf-8'), re.M)
		if not match or not match.group(1).endswith('+local'):
			fail(f'{pyproject.relative_to(ROOT)}: version must carry the +local label')


def check_forbidden() -> None:
	skip = {ROOT / 'scripts' / 'validate.py', ROOT / 'CHANGELOG.md'}
	for path in ROOT.rglob('*'):
		if not path.is_file() or path.suffix not in SCAN_SUFFIXES or path in skip:
			continue
		if any(part in ('.git', '__pycache__', '.venv') for part in path.parts):
			continue
		text = path.read_text(encoding='utf-8', errors='replace')
		rules = FORBIDDEN | HOST_ONLY if path.is_relative_to(ROOT / 'skills') else FORBIDDEN
		for needle, why in rules.items():
			if needle in text:
				fail(f'{path.relative_to(ROOT)}: contains {needle!r} ({why})')


def main() -> int:
	names = check_skills()
	check_manifests(names)
	check_derived()
	check_runtime()
	check_forbidden()
	if errors:
		print(f'FAIL ({len(errors)}):')
		for e in errors:
			print('  -', e)
		return 1
	print(f'ok: {len(names)} skills ({", ".join(names)}), manifests agree, derived files current, no forbidden strings')
	return 0


if __name__ == '__main__':
	sys.exit(main())
