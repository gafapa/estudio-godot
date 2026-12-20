# estudio-godot

A local Godot 4 development studio skill for Codex and Claude Code. Turn an idea into a small playable loop, then develop it through scoped tickets, independent review, immutable commit validation and milestone playtests.

**[Documentation website](https://gafapa.github.io/estudio-godot/)** · **[Skill instructions](SKILL.md)** · **[Roles and quality gates](assets/plantilla/docs/AGENTES.md)**

## Install for Codex

Clone this repository into your personal skills folder:

```bash
git clone https://github.com/gafapa/estudio-godot.git "$HOME/.codex/skills/estudio-godot"
```

Then invoke `$estudio-godot` in a Codex session. If the folder already exists, compare and merge it or update its existing Git checkout; preserve local customizations. The skill does not install Godot or make every host support custom agents.

## Set up a game project

Requirements: Python 3.10+, Git, Bash (Git Bash on Windows), an installed stable Godot 4 engine, and compatible GdUnit4 for engine tests. Development dependencies are pinned in `assets/plantilla/tools/requirements.txt`.

Create a `config.json` using the actual installed engine version. For example:

```json
{"game":"My Game","godot_version":"4.7.2","dimension":"2D","platforms":"PC","mode":"automatic"}
```

```bash
python scripts/instalar.py --config config.json --destination ../my-game --dry-run
python scripts/instalar.py --config config.json --destination ../my-game
```

The installer preserves existing files and hooks. Personalize the generated project, install compatible GdUnit4, and follow [SKILL.md](SKILL.md). Project documentation, code identifiers and comments are English; game-facing localization follows the game's needs.

## What is included

- Seven role profiles (architect, designer, engineer, technical artist, reviewer, researcher, playtester), with native Codex TOML and Claude Code definitions routed to Opus, Sonnet or Haiku by role.
- Codex uses only `gpt-6.1-sol` and `gpt-6-luna`, with `medium` or `low` reasoning. See [model routing](assets/plantilla/docs/guides/codex-models.md).
- Prototype and milestone planning, reference research, scoped ownership and sequential integration.
- Immutable lint, data and nonempty test gates; independent behavior review and critical-system checks.
- Fast delivery: batch mode for slow gates (several tickets, one integration branch, one gate), lint of changed files while coding, import skipped when nothing changed, lint, data and tests each reused when the files they read are unchanged (documentation commits and pushes of a gated commit skip the engine), and fast-forward integration so the integrated commit is the gated one.
- Reuse before building: Godot built-ins first, then maintained, permissively licensed addons pinned under `addons/` and recorded in `assets/LICENSES.md`; custom code for the core mechanic or unmet needs.
- Enforced code quality: typed GDScript with unsafe access as errors, auto-formatting hook, strict gdlint limits and a [GDScript patterns guide](assets/plantilla/docs/guides/gdscript-patterns.md).
- [Quiet engine testing](assets/plantilla/docs/guides/quiet-godot-tests.md): headless by default, verified owned-process closure, bounded runs and five-second lease-free gaps. Other applications' engines are left untouched.
- Conditional guides for level design, technical art and interactive audio.

The main session is the Producer; the user is the Director. Actual delegation, model availability, engine execution and device access depend on the host. The studio does not run after a session closes or publish games without authorization.

## Validation

On 2026-12-20, 67 local regression checks passed. On 2026-11-07 a real Godot 4.7.2 headless fixture ran the harness and the GDScript patterns guide with typed warnings as errors ([record](docs/validation-2026-11-07.md)). Earlier engine evidence is in the [2026-10-24 record](docs/validation-2026-10-24.md). These results do not qualify rendering, audible quality, exports, hardware devices or other games.

```bash
python -m pip install -r assets/plantilla/tools/requirements.txt
python scripts/generate_codex_agents.py --check
python scripts/test_skill.py
python scripts/test_pages.py
python scripts/build_pages.py
```

GitHub Actions runs regression checks on Windows before deploying the static `site/` directory to GitHub Pages. It does not claim a real Godot run on the hosted runner. The Pages build creates a clean, deterministic skill ZIP and SHA-256 checksum from the skill's source folders; it excludes Git metadata, caches and local validation artifacts.

The website is self-contained, with local OFL-licensed Barlow fonts and no analytics. The specialized production guides link to the Agency Agents references that informed their workflows.

## Repository maintenance

Keep `SKILL.md`, `assets/plantilla/`, `references/`, `scripts/`, `site/`, the publication workflow and font licenses: these are the maintained skill, installable project template and website sources. The Codex profiles are generated from the Claude role definitions and routing in `scripts/generate_codex_agents.py`; both profile sets are required for installation.

Engine evidence and reproduction steps are retained in the [current](docs/validation-2026-11-07.md) and [earlier](docs/validation-2026-10-24.md) validation records and the earlier sanitized log. Old fixture projects, copied addons, import caches, browser inspection captures and publication staging copies are disposable after their useful findings have been recorded there.

`site/downloads/` is generated output, excluded from Git. Run `python scripts/build_pages.py` before serving or publishing the website to restore its ZIP and checksum links. Python bytecode caches can also be removed; use `python -B` for maintenance checks to avoid recreating them. Keep temporary validation projects outside this checkout and remove them after recording their results.
