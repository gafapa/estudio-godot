# Studio roles and delivery policy

The Producer's reference for ownership, risk, review and tickets. Subagents receive their ticket and profile instead of this file.

## Roles

Authoring roles are skills the Producer loads and works with in its own context; a subagent starts from zero, rereads what the session already knows and returns a lossy summary, at several times the tokens. Subagents are kept where isolation is the point: independent review, parallel research and noisy playtest output.

| Role | Default | Owns |
|---|---|---|
| Producer (main session) | session model | Vision, plan, backlog, Director inbox, shared files, integration |
| Architect (`arquitecto`) | skill `contratos` (subagent, opus) | docs/contracts/, src/game/contracts/, tests/fixtures/, contract tests, docs/adr/ |
| Designer (`disenador-juego`) | skill `diseno` (subagent, sonnet) | docs/design/, data/content/, data/balance/, tools/balance/, assigned translations |
| Engineer (`ingeniero`) | skill `implementar` (subagent, sonnet) | src/sim/, src/game/ (not contracts), src/ui/, tools/, addons/, export_presets.cfg, their tests |
| Technical artist (`artista-tecnico`) | skill `arte` (subagent, sonnet) | src/world/, shaders/, visual assets, src/audio/, assets/audio/, bus layout, their tests |
| revisor | subagent, sonnet | Review reports; adversarial tests on qa/<ID> when assigned; no production edits |
| investigador-juegos | subagent, haiku | docs/referencias/ |
| playtester | subagent, haiku | docs/playtests/, bot session outputs |

Delegate an authoring ticket to its subagent (which preloads the same skill) only when it is large, independent of the session's current work and can run in parallel without queueing for the engine behind other gates; otherwise the Producer does it with the skill, one ticket at a time.

Codex routing is in [codex-models.md](guides/codex-models.md). For high-risk tickets, use the strongest available model for the author and the reviewer (Claude: `model: opus` override) when the host supports overrides. Add a specialist role (sound, UI, release) only when the project needs that expertise repeatedly; keep ownership disjoint and regenerate Codex profiles.

A ticket's Allowed paths narrow role ownership. Shared files (licenses, translations, project settings) need explicit assignment or are edited by the Producer during integration. Never run two tickets with overlapping patterns at once. When the Producer authors a ticket, the review is still done by a `revisor` subagent that never sees the author's reasoning.

## Risk

| Risk | Applies to |
|---|---|
| High | Saves and migrations, monetization, contracts with two or more integrated consumers, determinism that replays or networking depend on |
| Medium | Player-visible behavior and new systems |
| Low | Internal tools, isolated content, prototypes behind a debug flag |

In M0-M1 nothing is high risk unless it touches saves or monetization: prototype code is expected to change. When unsure between low and medium, pick medium.

## Quality gates

| Check | Low | Medium | High |
|---|---|---|---|
| N0 gate on the committed SHA: zone, lint, data, nonempty tests | Yes | Yes | Yes, `--fresh` |
| N1 QA with independent evidence | Yes | Yes | Yes, separate reviewer |
| N2 code review | Optional | Yes | Yes, separate reviewer |
| N2 visual / gameplay review | When visible / playable | When visible / playable | When visible / playable |
| N3 adversarial tests | No | With full rigor | Yes |

For low and medium risk, one `revisor` instance covers QA and every applicable N2 check, with a separate result per responsibility. High risk uses two `revisor` instances (QA, code) started concurrently. Reviewers receive ticket, spec, base and SHA, never the author's conclusions. A new commit invalidates approvals for the criteria it touches.

The gate caches lint, data and tests separately. A check is reused for up to 24 hours when the committed files it reads, the tools and the relevant environment (`GODOT*`, `TEST_*`, `PYTHON*`, locale) match a passing run. Documentation, `.claude/`, `.codex/` and root Markdown never trigger tests, and shell differences such as Git hook variables never invalidate the cache; zone checks always rerun and failures are never cached. Reviewers may cite the receipt but must reproduce criteria themselves. Within a run, lint skips individual files that already passed unchanged, and tests run the ticket's related tests first, then parallel shards. Full CI, screenshots, listening, exports and device checks are never cached. Use `--fresh` for high risk, suspected flakiness or changed system state.

Never waive a failed machine check or blocking finding as debt. Approved minor notes become tickets. After three failed review rounds, narrow, redesign or block the ticket.

## Ready, delivery and integration

**Ready:** objective, context, owner, milestone, risk, dependencies, disjoint Allowed paths and observable criteria. Integrate contracts and fixtures before their consumers. For a small change to an approved system the ticket is the spec. Group small related edits with one owner and one verification outcome into one ticket; keep saves, contracts, economy and unrelated work separate, and use the highest risk of the group.

**Delivery:** the author rebases on main, commits, runs the gate and reports ticket, SHA, files, evidence per criterion and limitations. Logs and PNGs stay in files; summaries stay short. Every review ends with `VERDICT: APPROVED`, `VERDICT: APPROVED_WITH_NOTES` or `VERDICT: CHANGES_REQUIRED`.

**Batch delivery (slow gates):** when the gate takes longer than about 30 minutes, or the Director asks for speed over ceremony, authors stop after `tools/lint.sh --fix`, a cheap parse check and a commit. The Producer then:
- merges the batch's branches into `integrate/BATCH-<id>` (from current main) and resolves conflicts;
- checks the seams between tickets: method and field names called across modules, shared glue files, view-model fixtures;
- regenerates any versioned fixtures;
- commits new engine `.uid` files;
- runs the cheapest engine step that parses every script and reads its log for `Parse Error` / `Compile Error`;
- runs **one** gate on the batch head;
- fixes every failure in one commit, re-gates, and integrates the batch by fast-forward.
Do not re-gate per failure. If main gains documentation-only commits meanwhile, merge main into the batch branch: the cached tests are reused. Review drops to one round, on the batch diff, and only for high-risk content.

**Integration:** one ticket at a time with `bash tools/integrate.sh <branch> <ID>`. It refuses non-fast-forward merges, so main always equals a gated SHA and needs no extra CI run. If main moved, the author rebases, the gate runs on the new SHA, and reviewers recheck only criteria touched by the rebase. Inspect affected captures, then mark the ticket INTEGRATED with its SHA.

## Ticket format

```markdown
### M1-01 - Short title
- **Role:** ingeniero
- **Milestone:** M1
- **Risk:** medium
- **Depends on:** M0-01
- **Origin:** spec / Director / PT-001#1
- **Status:** READY | IN_PROGRESS (branch) | INTEGRATED SHA | RETURNED | BLOCKED
- **Objective:** Observable outcome
- **Context:** Spec, contract, fixtures and references
- **Allowed paths:** `src/sim/example/**`, `tests/unit/sim/example/**`
- **Acceptance criteria:**
  - [ ] Behavior and verification method
- **Out of scope:** Explicit exclusions
```

Patterns are relative POSIX globs: `*` stays within one path component, `**` crosses directories. Renames and deletions are checked on both sides.

## Guides

Give an agent only the guide its ticket needs: [gdscript-patterns](guides/gdscript-patterns.md) for code, [level-design](guides/level-design.md), [technical-art](guides/technical-art.md), [audio](guides/audio.md). [quiet-godot-tests](guides/quiet-godot-tests.md) documents the engine wrappers for whoever maintains `tools/`. Missing human, listening or hardware evidence stays pending, never passed.

## Milestones

docs/PLAN.md holds criteria and status. Automatic mode decides continue, iterate, reduce scope, pivot or stop with evidence in docs/DIRECTOR.md; gated mode waits. The SessionStart hook shows saved state; it does not schedule sessions.
