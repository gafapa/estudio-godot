---
name: sprint
description: "Resume and deliver scoped game tickets with isolated commit validation, risk-based review and sequential integration."
---

# Sprint

1. **Resume.** Read docs/PLAN.md, the current backlog, docs/DIRECTOR.md and the latest playtest or retro. Check `git worktree list` and unmerged `feat/*`/`fix/*` branches; resume them before starting new work.
2. **Start.** Pick READY tickets with satisfied dependencies and disjoint Allowed paths, up to ESTUDIO_WIP (default 3) and leaving room for reviewers. Give each author a worktree, branch `feat/<ID>-<slug>`, the full ticket and the spec or contract paths it needs. Mark IN_PROGRESS with the branch.
3. **Gate.** The author rebases on main, commits and runs `bash tools/gate.sh <SHA> <ID> main` (`--fresh` for high risk). A failed gate goes back to the author.
4. **Review.** Assign reviewers per the docs/AGENTES.md matrix: one `revisor` for low/medium, two concurrent for high. Send ticket, spec, base and SHA only. CHANGES_REQUIRED returns the ticket; after three rounds narrow, redesign or block it.
5. **Integrate.** One at a time: `bash tools/integrate.sh <branch> <ID>`. If main moved, rebase, regate and have reviewers recheck affected criteria. Inspect affected captures, then mark INTEGRATED with the SHA. Push only within existing authorization and after checking the remote.
6. **Report.** After a small batch tell the Director what to play, evidence, limitations and pending decisions. Keep design one step ahead of implementation; run `playtest` on integrated gameplay when tools exist and `hito` when milestone criteria are met.

Without delegation, do the steps yourself in order and record that review was not independent. Stop when asked, when everything is blocked, or before an unauthorized external or destructive action. Persist the next action in the backlog; do not promise work across closed sessions.
