---
name: estudio-godot
description: Set up or operate a Godot 4 game development studio with reference research, game design, specialized Codex or Claude Code agents, isolated worktrees, local quality gates, playtests and milestone reviews. Use for a new game or to add this workflow to an existing Godot project.
---

# Godot game studio

Turn a game idea into a playable project through research, design, implementation, independent review and playtesting. The main session is the Producer; the user is the Director and owns scope and creative direction. Reach a playable core loop early: M0 is deliberately small.

## Boundaries

- English for all project documentation, code identifiers, comments, reports and commit messages; player-facing text follows the game's localization.
- Preserve the user's game, constraints and decisions; installing the studio does not authorize product changes.
- Automatic mode (default) makes reversible in-scope decisions and records them in `docs/DIRECTOR.md`; gated mode waits at creative and milestone decisions. Ask before spending, publishing or destroying user work unless already authorized.
- Author in the main session with the role skills; delegate to subagents for independent review, parallel research or large independent tickets with disjoint file ownership. Without a reviewer subagent, say review was not independent.
- Reuse before building: Godot built-ins, then maintained addons that meet the criteria in the [patterns guide](assets/plantilla/docs/guides/gdscript-patterns.md). Permissive code, CC0 or original assets, OFL fonts unless the user decides otherwise; record sources in `assets/LICENSES.md`.
- Run Godot only through the project's `tools/*.sh` wrappers (headless, bounded, one machine lease with parallel test shards inside it, verified closure). Never leave engines running or touch the user's editors. Details: [quiet Godot testing](assets/plantilla/docs/guides/quiet-godot-tests.md).

## 1. Establish the project

New idea: fantasy, core verb, provisional name, folder, 2D/3D, platforms, orientation, comparable games, budget, mode. Ask only for what changes the result. Existing project: inspect `project.godot`, source, docs and git state; keep sound architecture. If `docs/AGENTES.md` and `.claude/skills/sprint/` exist, resume instead of reinstalling. Detect the installed Godot version; check `adb devices -l` only when device testing is in scope. A missing engine or device is a limitation, not a pass.

## 2. Research and vision

Read [references/investigacion.md](references/investigacion.md). Research comparable games by theme, core mechanic and player goal (split among agents when useful). Write `docs/referencias/mecanicas.md`, then `docs/VISION.md`: one sentence, discriminating pillars, audience, platforms, exclusions, references, monetization limits.

## 3. Design a small prototype

Write gameplay first, then characters and interface from its loops. Read only the relevant reference:

- [gameplay.md](references/gameplay.md) → `docs/design/gameplay.md` (loops, pacing table, first ten minutes, M1 cut).
- [personajes.md](references/personajes.md) → `docs/design/personajes.md`, `docs/arte/guia_estilo.md`.
- [interfaz.md](references/interfaz.md) → `docs/design/ux/pantallas.md`.

Spatial levels, visual production and audio use the project guides `level-design.md`, `technical-art.md` and `audio.md` in [assets/plantilla/docs/guides/](assets/plantilla/docs/guides/). Keep documents short enough to decide with. M1 answers one question: is the core mechanic worth developing?

## 4. Install and personalize

`python <skill>/scripts/instalar.py --help` documents the config. Example:

```json
{"game":"Example Game","godot_version":"4.7.2","dimension":"2D","platforms":"PC","mode":"automatic"}
```

```bash
python <skill>/scripts/instalar.py --config config.json --destination <project> --dry-run
python <skill>/scripts/instalar.py --config config.json --destination <project> [--gdunit-from <local-project>]
```

The installer preserves existing files and hooks; review `PRESERVED` entries and merge by hand. If another hook path is configured, chain `tools/hooks/pre-push` from it. Install requirements (`python -m pip install -r tools/requirements.txt`) and vendor a compatible GdUnit4 in the committed project when authorized; the installer downloads nothing.

Replace every `TODO` marker. Set genre architecture from [references/arquitectura.md](references/arquitectura.md). The template ships seven roles defined in `docs/AGENTES.md`. The four authoring roles are skills the Producer works with directly (`contratos`, `diseno`, `implementar`, `arte`), with thin subagents that preload them for rare parallel delegation; reviewer, researcher and playtester are subagents because they need isolation. Remove irrelevant roles and add a specialist only for repeated needs. After editing roles in the skill source, run `python <skill>/scripts/generate_codex_agents.py` and its `--check` mode. Codex uses `AGENTS.md` and `.codex/agents/*.toml` ([model routing](assets/plantilla/docs/guides/codex-models.md)); Claude Code uses `.claude/agents/`. Do not imply Claude hooks or skills run in Codex.

## 5. Verify

```bash
bash <skill>/scripts/verificar.sh <project> --quick   # metadata, personalization, lint, data: VERIFY_PARTIAL_OK
bash <skill>/scripts/verificar.sh <project>           # adds engine version, GdUnit4, API dump, nonempty tests: VERIFY_OK
```

Neither proves exports or devices. Fix failures before relying on the gates.

## 6. Produce

Read [references/bucle.md](references/bucle.md). The installed `docs/AGENTES.md` holds the risk and review matrix; project skills `investigar`, `spec`, `sprint`, `playtest` and `hito` run each stage, and the role skills carry the authoring standards. M0 has two parallel tickets (typed core, launcher and captures); telemetry, bot and exports wait in `docs/backlog/later.md` until a milestone needs them.

Delivery loop: focused `tools/dev_check.sh` while coding, `tools/gate.sh` on the rebased commit, independent review, `tools/integrate.sh` fast-forward. Main always equals a gated SHA, so integration needs no extra CI run. The gate caches lint, data and tests by the committed files each reads, lints only files not already passed, and runs tests changed-first then in parallel shards, so a failing ticket returns in minutes. When gates are slow or the Director wants speed, switch to batch delivery: authors lint, parse-check and commit, then one integration branch per batch passes one gate (`docs/AGENTES.md`). Continue ready work within scope through M4, keep the Director inbox current and report what to play. Prepare M5 artifacts locally; publishing needs authorization. Persist ticket state, branches, SHAs, evidence and next action; the SessionStart hook reminds, it does not schedule.

## Maintenance

After changing the skill run `python scripts/test_skill.py` (regression with simulated engine and devices, plus native Windows process tests) and `python scripts/generate_codex_agents.py --check`. Report these separately from real Godot, export and hardware checks. When Godot and GdUnit4 are available, also run the generated harness in an isolated fixture through the headless wrappers.
