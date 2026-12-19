# Godot studio for Codex

Shared rules, code standards and commands are in `CLAUDE.md` (name kept for compatibility); read it first. The Producer applies `docs/AGENTES.md` for roles, risk, review and tickets.

Role agents live in `.codex/agents/*.toml` with model and reasoning effort; see `docs/guides/codex-models.md`. Keep the main session's model unless the user asks otherwise. When delegation is available, give each agent a fresh context with its ticket, contracts and exact SHA; never pass author conclusions to reviewers. If the host only exposes model/effort overrides, apply the role's TOML settings and instructions. If delegation or model selection is unavailable, say so and work sequentially.

Workflow procedures are in `.claude/skills/<name>/SKILL.md`: `investigar` (research), `spec` (design), `sprint` (delivery), `playtest`, `hito` (milestone review), plus the role skills `contratos`, `diseno`, `implementar` and `arte` that the main session uses to author tickets itself. Codex does not load them or the Claude hooks automatically: read the procedure you need and run the checks explicitly. Generated role profiles already inline their role skill.
