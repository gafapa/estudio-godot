# Production loop

Independent review is a second look, not a guarantee. Bot metrics do not establish human enjoyment.

## Milestones

| Milestone | Question | Evidence |
|---|---|---|
| M0 foundations | Does the harness work? | Full verification, typed core, main scene captures |
| M1 prototype | Is the core mechanic worth developing? | Small playable loop, pacing measurements (telemetry and bot from later.md) and available human feedback |
| M2 vertical slice | Can we produce final quality? | Representative UI, art, audio, saves, performance, desktop exports |
| M3 alpha | Is the whole game playable? | Intended systems and a complete end-to-end path |
| M4 beta | Ready for release qualification? | Content complete, no blockers, accessibility, balance and platform evidence |
| M5 launch | Can the qualified build reach players? | Reviewed artifacts, store material, licenses, authorized publication |

## Work and review

`docs/AGENTES.md` in the project is the canonical role, risk and review policy. In short:

- Tickets are as small as one coherent outcome; a small change to an approved system needs no separate spec.
- Prototype work (M0-M1) is at most medium risk unless it touches saves or monetization.
- Low/medium risk: one reviewer covers QA and applicable reviews. High risk: two concurrent reviewers, `--fresh` gate, adversarial tests.
- The Producer authors tickets itself with the role skills, one at a time; role subagents take a ticket only when it is large, independent and can run in parallel (`ESTUDIO_WIP`, default 1). Reviewers are always subagents. Integrate one at a time by fast-forward.
- Batch mode, for slow gates or when the Director asks for speed: several tickets merge into one integration branch that passes one gate and is integrated once. Authors only lint, parse-check and commit. The Producer owns the seams, fixture regeneration and the gate fixes (see `docs/AGENTES.md`).
- Reviewers get ticket, spec and SHA, never author conclusions. New commits invalidate approvals for the criteria they touch.
- After three failed review rounds, narrow, redesign or block. Never waive failed machine checks or blockers as debt.

## Decisions and stopping

Automatic mode picks reversible options within scope using pillars, references and evidence, recording alternatives and how to reverse. Gated mode waits at creative and milestone decisions. When spending, publication or destruction lacks authorization, stop that work and continue independent work.

At M1 decide continue, iterate, pivot or stop. After two unsuccessful pacing iterations rethink the mechanic instead of tuning constants. Make scope cuts explicit; never relabel failed criteria as passed.

## Rigor and resumption

Light (M0-M1): concise specs, design review only for pillar changes. Standard (M2-M4): design review for new systems. Full (critical systems): ADRs and adversarial tests.

Persist milestones, tickets, SHAs, evidence, decisions and next action; inspect branches and worktrees when resuming. Resume an interrupted agent with its own context instead of starting a fresh one, and tell it why it stopped. Before integrating long-lived parallel branches, build them together on an integration branch and prove it compiles and passes; separately green branches do not make a green merge.

Integrating a queue of branches one after another: rebase each on the new main, but a branch stacked on another ticket's branch must be rebuilt with only its own commits (`git rebase --onto main <old-base>` or cherry-pick), because the base was rewritten when it landed. Automatic conflict resolution (for example keeping both sides of backlog lists) must fail closed: stop if the resolver is missing or any conflict marker remains, and never `git add` a file with markers. A chain script should skip tickets already on main so it can be restarted after an interruption. Read a gate failure before retrying: an engine crash during import (segfault, no failing test) is environmental and gets one rerun; a failing test is a defect, including project-rule tests such as forbidden player vocabulary. When the host kills background work for low memory, report what stopped and restart only when the user asks.

Do not repeat a verification already proven on the same tree. The gate and push hook reuse passing checks automatically when the files each reads are unchanged (exact SHA or documentation-only changes); skipping anything beyond that needs explicit user authorization, recorded in the project. A run deferred for memory or a busy machine (exit 75) is rerun, never reported. Keep evidence binaries (zips, videos, large logs) out of the repository; record paths and hashes instead. A third-party asset licence exception granted by the user is recorded with its credit line in the licence register and in-game credits, and the asset stays only if before/after captures show an improvement. Write a short retrospective per milestone: what slowed delivery, escaped defects, validation time and cache hits from `tools/workflow_metrics.py report`. Distinguish simulation from platform qualification.
