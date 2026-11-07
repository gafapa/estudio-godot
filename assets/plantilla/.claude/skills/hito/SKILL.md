---
name: hito
description: "Review milestone criteria with build, gameplay, visual and platform evidence before deciding the next milestone."
---

# Hito

At an integrated SHA, collect evidence for each docs/PLAN.md criterion: full `bash tools/ci.sh --commit <SHA>` once export presets exist (otherwise quick with `--fresh`), inspected captures, available device checks, playtest personas and balance tooling where implemented. Never require tools that do not exist or mark unavailable checks passed. Run one `revisor` for the global design, visual and gameplay review.

Write docs/hitos/<MILESTONE>.md: criterion / evidence / status table, debt, deferred scope, limitations, pacing results, a short Director play guide and a short retrospective (what slowed delivery, escaped defects, `python tools/workflow_metrics.py report` for validation time and cache hits). A blocker or failed machine check prevents approval. Automatic mode records continue, iterate, reduce, pivot or stop with evidence; gated mode waits. Update PLAN and DIRECTOR, promote deferred tickets from docs/backlog/later.md and publish the next tickets. M5 artifacts are prepared locally; publishing needs authorization.
