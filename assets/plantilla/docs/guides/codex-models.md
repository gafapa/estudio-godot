# Codex role models

Routing defaults, not benchmark results. Identifiers were checked against official documentation and the local model catalog on 2026-10-21; availability depends on the account and client.

| Role | Model | Reasoning effort |
|---|---|---|
| arquitecto | gpt-6.1-sol | medium |
| disenador-juego | gpt-6.1-sol | medium |
| ingeniero | gpt-6.1-sol | medium |
| artista-tecnico | gpt-6.1-sol | medium |
| revisor | gpt-6.1-sol | medium |
| investigador-juegos | gpt-6-luna | medium |
| playtester | gpt-6-luna | low |

Sol handles contracts, design, implementation and independent review. Luna handles bounded research and scripted playtests. Use only Sol and Luna at medium or low effort unless the Director decides otherwise; for a hard ticket, narrow it before raising effort.

Codex agents are `.codex/agents/*.toml` with `name`, `description`, `developer_instructions`, `model` and `model_reasoning_effort`. Claude's `model:` values in `.claude/agents/` do not configure Codex. In the skill source, edit roles in `assets/plantilla/.claude/agents/` and the role skills they preload (`skills:`, inlined into the profile), and routing in `scripts/generate_codex_agents.py`, then run the generator and its `--check` mode. The installer preserves existing project files, so merge role changes into installed projects by hand.

Check the selected model in the real client before relying on routing; if it is unavailable, say so and use an explicitly chosen alternative.

Sources: [custom agents](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agents), [models](https://learn.chatgpt.com/docs/models).
