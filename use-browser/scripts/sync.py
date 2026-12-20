#!/usr/bin/env python3
"""Regenerate the derived plugin files from their sources.

Sources: .claude-plugin/plugin.json (name, version, description) and skills/*/SKILL.md.
Derived: version in .codex-plugin/plugin.json, kimi.plugin.json, .kimi-plugin/plugin.json,
.kimi-plugin/commands/*.md, and skills/browser-use/domains/INDEX.md.

Usage: python scripts/sync.py [--check]   (--check reports drift and exits 1, writes nothing)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True  # keep the shipped plugin free of __pycache__
sys.path.insert(0, str(ROOT / 'scripts'))

import index_domains  # noqa: E402


def skill_names() -> list[str]:
	return sorted(p.parent.name for p in (ROOT / 'skills').glob('*/SKILL.md'))


def kimi_command(name: str) -> str:
	return (
		f'Start the {name} skill.\n\n'
		f'Load and follow the `{name}` skill from `skills/{name}`, passing "$ARGUMENTS" through as the user\'s request.\n'
	)


def expected_files() -> dict[Path, str]:
	claude = json.loads((ROOT / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))
	names = skill_names()
	files: dict[Path, str] = {}

	codex_path = ROOT / '.codex-plugin' / 'plugin.json'
	codex = json.loads(codex_path.read_text(encoding='utf-8'))
	codex.update(name=claude['name'], version=claude['version'], description=claude['description'])
	codex['interface']['longDescription'] = claude['description']
	files[codex_path] = json.dumps(codex, indent=2, ensure_ascii=False) + '\n'

	kimi = {
		'name': claude['name'],
		'version': claude['version'],
		'description': claude['description'],
		'skills': [f'./skills/{n}/' for n in names],
		'commands': [f'./.kimi-plugin/commands/{n}.md' for n in names],
		'interface': {'displayName': claude['displayName']},
	}
	kimi_text = json.dumps(kimi, indent=2, ensure_ascii=False) + '\n'
	files[ROOT / 'kimi.plugin.json'] = kimi_text
	files[ROOT / '.kimi-plugin' / 'plugin.json'] = kimi_text
	for n in names:
		files[ROOT / '.kimi-plugin' / 'commands' / f'{n}.md'] = kimi_command(n)

	files[index_domains.INDEX] = index_domains.render()
	return files


def main() -> int:
	check = '--check' in sys.argv[1:]
	stale = []
	expected = expected_files()
	for path, content in expected.items():
		current = path.read_bytes().decode('utf-8') if path.exists() else None
		if current == content:
			continue
		stale.append(path.relative_to(ROOT).as_posix())
		if not check:
			path.parent.mkdir(parents=True, exist_ok=True)
			path.write_bytes(content.encode('utf-8'))

	commands_dir = ROOT / '.kimi-plugin' / 'commands'
	for orphan in sorted(set(commands_dir.glob('*.md')) - set(expected)):
		stale.append(orphan.relative_to(ROOT).as_posix())
		if not check:
			orphan.unlink()

	if check:
		if stale:
			print('derived files are stale (run python scripts/sync.py):\n  ' + '\n  '.join(stale))
			return 1
		print('derived files are current')
		return 0
	print('updated:\n  ' + '\n  '.join(stale) if stale else 'nothing to update')
	return 0


if __name__ == '__main__':
	sys.exit(main())
