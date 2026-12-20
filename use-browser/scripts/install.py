#!/usr/bin/env python3
"""Install the use-browser plugin's runtime, or place the plugin in a project.

  python scripts/install.py                       browser-harness CLI + MCP server (uv tool)
  python scripts/install.py --library PYTHON      also install the browser_use library into
                                                  that interpreter or venv (path to python)
  python scripts/install.py --project DIR         copy this plugin to DIR/.agents/plugins/use-browser
                                                  and register it in DIR/.agents/plugins/marketplace.json
  python scripts/install.py --skills-dir DIR      copy the skills into DIR (e.g. .agents/skills)
  python scripts/install.py --opencode            register the plugin in OpenCode's global config;
                                                  with --project DIR, in DIR's opencode.json(c) instead
  python scripts/install.py --check               report what is installed, change nothing

Stdlib only. Needs uv (https://docs.astral.sh/uv/) for the runtime installs.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARNESS = ROOT / 'runtime' / 'browser-harness'
LIBRARY = ROOT / 'runtime' / 'browser-use'
NAME = 'use-browser'
IGNORE = shutil.ignore_patterns('.git', '__pycache__', '*.pyc', '.venv', 'build', 'dist', '*.egg-info', '.ruff_cache')


def uv() -> str:
	exe = shutil.which('uv')
	if not exe:
		sys.exit('uv is required. Install it (https://docs.astral.sh/uv/getting-started/installation/ or `python -m pip install uv`) and rerun.')
	return exe


def run(cmd: list[str]) -> None:
	print('$', ' '.join(str(c) for c in cmd), flush=True)
	subprocess.run([str(c) for c in cmd], check=True)


def install_cli() -> None:
	# --reinstall rebuilds from this folder even when the version string is unchanged
	run([uv(), 'tool', 'install', '--python', '3.12', '--force', '--reinstall', f'{HARNESS}[mcp]'])
	exe = shutil.which('browser-harness')
	if exe:
		run([exe, '--version'])
	else:
		print('browser-harness is installed but not on PATH yet: run `uv tool update-shell` and open a new shell.')


def install_library(python: str) -> None:
	run([uv(), 'pip', 'install', '--python', python, '--reinstall-package', 'browser-use', str(LIBRARY)])
	print('Local Chromium for Browser(): uvx playwright install chromium --no-shell  (add --with-deps on Linux)')


def install_project(project: Path) -> None:
	plugins = project / '.agents' / 'plugins'
	target = plugins / NAME
	if target.resolve() == ROOT:
		print(f'{target} is this checkout; registering only.')
	elif target.resolve().is_relative_to(ROOT):
		sys.exit('--project must not be this plugin checkout itself; its own .agents/plugins/marketplace.json already lists it.')
	else:
		if target.exists():
			shutil.rmtree(target)
		shutil.copytree(ROOT, target, ignore=IGNORE)
		print(f'copied plugin to {target}')

	marketplace = plugins / 'marketplace.json'
	data = json.loads(marketplace.read_text(encoding='utf-8')) if marketplace.exists() else {}
	data.setdefault('name', project.resolve().name or 'local')
	data.setdefault('interface', {'displayName': 'Project plugins'})
	entries = [p for p in data.get('plugins', []) if p.get('name') != NAME]
	entries.append(
		{
			'name': NAME,
			'source': {'source': 'local', 'path': f'./.agents/plugins/{NAME}'},
			'policy': {'installation': 'AVAILABLE', 'authentication': 'ON_INSTALL'},
			'category': 'Developer Tools',
		}
	)
	data['plugins'] = entries
	marketplace.parent.mkdir(parents=True, exist_ok=True)
	marketplace.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
	print(f'registered {NAME} in {marketplace}')


def install_skills(skills_dir: Path) -> None:
	skills_dir.mkdir(parents=True, exist_ok=True)
	for skill in sorted((ROOT / 'skills').iterdir()):
		if not (skill / 'SKILL.md').is_file():
			continue
		target = skills_dir / skill.name
		if target.exists():
			shutil.rmtree(target)
		shutil.copytree(skill, target, ignore=IGNORE)
		print(f'copied skill {skill.name} -> {target}')


def opencode_config_dir() -> Path:
	exe = shutil.which('opencode')
	if exe:
		out = subprocess.run([exe, 'debug', 'paths'], capture_output=True, text=True, encoding='utf-8').stdout
		match = re.search(r'^config\s+(.+)$', out, re.M)
		if match:
			return Path(match.group(1).strip())
	base = os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config'
	return Path(base) / 'opencode'


def opencode_config_file(project: Path | None) -> Path:
	# A project's direct opencode.json(c) wins over .opencode/; create opencode.jsonc if neither exists
	if project is None:
		candidates = [opencode_config_dir() / name for name in ('opencode.jsonc', 'opencode.json')]
	else:
		candidates = [project / d / name for d in ('.', '.opencode') for name in ('opencode.jsonc', 'opencode.json')]
	return next((p for p in candidates if p.is_file()), candidates[0])


def strip_comments(text: str) -> str:
	out, i, n = [], 0, len(text)
	while i < n:
		c = text[i]
		if c == '"':
			j = i + 1
			while j < n and text[j] != '"':
				j += 2 if text[j] == '\\' else 1
			out.append(text[i : j + 1])
			i = j + 1
		elif text.startswith('//', i):
			i = text.find('\n', i) if '\n' in text[i:] else n
		elif text.startswith('/*', i):
			i = text.index('*/', i) + 2
		else:
			out.append(c)
			i += 1
	return ''.join(out)


def install_opencode(project: Path | None) -> int:
	config = opencode_config_file(project)
	plugin_dir = ROOT if project is None else project / '.agents' / 'plugins' / NAME
	if project is None:
		entry = plugin_dir.as_posix()
	else:
		entry = Path(os.path.relpath(plugin_dir, config.parent)).as_posix()
		entry = entry if entry.startswith('../') else f'./{entry}'

	text = config.read_text(encoding='utf-8') if config.exists() else ''
	stripped = strip_comments(text)
	stripped_json = re.sub(r',(\s*[}\]])', r'\1', stripped)  # JSONC allows trailing commas
	data = json.loads(stripped_json) if stripped.strip() else {'$schema': 'https://opencode.ai/config.json'}

	def local_target(item: object) -> str | None:
		# Resolve a local plugin entry (string or {"package": ...}) the way OpenCode does
		spec = item.get('package') if isinstance(item, dict) else item
		if not isinstance(spec, str):
			return None
		if spec.startswith('file://'):
			spec = spec[len('file:///') :] if re.match(r'file:///[A-Za-z]:', spec) else spec[len('file://') :]
		elif not (spec.startswith(('.', '/', '~')) or re.match(r'[A-Za-z]:[\\/]', spec)):
			return None  # an npm or git package
		return os.path.normcase(os.path.realpath(config.parent / Path(spec).expanduser()))

	plugins = data.setdefault('plugins', [])
	if any(local_target(item) == os.path.normcase(os.path.realpath(plugin_dir)) for item in plugins):
		print(f'{NAME} is already registered in {config}')
		return 0
	if stripped != text:
		print(f'{config} has comments, which a rewrite would drop. Add this to its "plugins" array:\n  "{entry}"')
		return 1
	plugins.append(entry)
	config.parent.mkdir(parents=True, exist_ok=True)
	config.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
	print(f'registered {NAME} in {config} as "{entry}"; restart OpenCode or run `opencode reload`')
	return 0


def check() -> int:
	ok = True
	for exe in ('uv', 'browser-harness', 'browser-harness-mcp'):
		path = shutil.which(exe)
		print(f'{exe:22} {path or "MISSING"}')
		ok &= path is not None
	if shutil.which('browser-harness'):
		out = subprocess.run(['browser-harness', '--version'], capture_output=True, text=True).stdout.strip()
		print(f'{"version":22} {out}')
		if not out.endswith('+local'):
			print('  not the plugin build (expected a +local version): rerun scripts/install.py')
			ok = False
	return 0 if ok else 1


def main() -> int:
	parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	parser.add_argument('--library', metavar='PYTHON', help='python executable or venv to receive the browser_use library')
	parser.add_argument('--project', type=Path, metavar='DIR', help='place the plugin in DIR/.agents/plugins and register it')
	parser.add_argument('--skills-dir', type=Path, metavar='DIR', help='copy the skills into DIR')
	parser.add_argument('--opencode', action='store_true', help="register the plugin in OpenCode's config (the --project one if given, else global)")
	parser.add_argument('--no-cli', action='store_true', help='skip the browser-harness CLI install')
	parser.add_argument('--check', action='store_true', help='report the install state only')
	args = parser.parse_args()

	if args.check:
		return check()
	if not args.no_cli:
		install_cli()
	if args.library:
		install_library(args.library)
	if args.project:
		install_project(args.project)
	if args.skills_dir:
		install_skills(args.skills_dir)
	if args.opencode:
		return install_opencode(args.project)
	return 0


if __name__ == '__main__':
	sys.exit(main())
