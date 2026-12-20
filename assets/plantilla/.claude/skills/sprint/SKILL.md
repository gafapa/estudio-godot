---
name: sprint
description: "Resume and deliver scoped game tickets with isolated commit validation, risk-based review and sequential integration."
---

# Sprint

1. **Resume.** Read docs/PLAN.md, the current backlog, docs/DIRECTOR.md and the latest playtest or retro. Check `git worktree list` and unmerged `feat/*`/`fix/*` branches; resume them before starting new work.
2. **Start.** Pick the next READY ticket with satisfied dependencies. Create its worktree and branch `feat/<ID>-<slug>`, mark IN_PROGRESS with the branch and do the work yourself with the role skill (`implementar`, `arte`, `diseno`, `contratos`). Delegate to the role subagent only per the docs/AGENTES.md rule; then give it the worktree, the full ticket and the spec or contract paths, up to ESTUDIO_WIP (default 1) delegated tickets with disjoint Allowed paths.
3. **Gate.** The author rebases on main, commits and runs `bash tools/gate.sh <SHA> <ID> main` (`--fresh` for high risk). A failed gate goes back to the author.
4. **Review.** Assign reviewers per the docs/AGENTES.md matrix: one `revisor` for low/medium, two concurrent for high. Send ticket, spec, base and SHA only. CHANGES_REQUIRED returns the ticket; after three rounds narrow, redesign or block it.
5. **Integrate.** One at a time: `bash tools/integrate.sh <branch> <ID>`. If main moved, rebase, regate and have reviewers recheck affected criteria. Inspect affected captures, then mark INTEGRATED with the SHA. Push only within existing authorization and after checking the remote.
5b. **Batch mode.** When gates are slow or the Director prioritizes speed, follow the batch delivery rule in docs/AGENTES.md instead of steps 3–5 per ticket: authors lint, parse-check and commit; the Producer merges the batch into `integrate/BATCH-<id>`, checks the seams, regenerates fixtures, runs one gate, fixes all failures together and integrates once.
6. **Report.** After a small batch tell the Director what to play, evidence, limitations and pending decisions. Keep design one step ahead of implementation; run `playtest` on integrated gameplay when tools exist and `hito` when milestone criteria are met.

Without subagents, review yourself after finishing the ticket, from the diff and criteria only, and record that review was not independent. Stop when asked, when everything is blocked, or before an unauthorized external or destructive action. Persist the next action in the backlog; do not promise work across closed sessions.
