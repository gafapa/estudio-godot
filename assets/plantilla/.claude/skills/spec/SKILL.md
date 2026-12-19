---
name: spec
description: "Turn a feature or feedback into a reviewed design, contracts and ready implementation tickets."
---

# Spec

Size the work first:

- **Small change to an approved system:** write the ticket directly as the spec (objective, context, paths, exclusions, criteria, verification). No extra documents or handoffs.
- **New system:** read vision, gameplay, UX and character designs and related feedback. Run `investigar` if evidence is missing. Write a concise spec with the `diseno` skill with observable criteria; it names which parts use Godot built-ins or vetted addons and which are built in-house, and why, then a design review by `revisor` when rigor requires it (standard and full, or a pillar change). Iterate at most twice, then record the disagreement and narrow the scope.
- **New or changed boundary:** with the `contratos` skill, write the contract, fixtures, tests and ADR under its own ticket and gate; integrate it before consumer tickets become READY.

Publish tickets in docs/backlog/ with risk, dependencies, disjoint Allowed paths and criteria (format in docs/AGENTES.md). Group small related edits under one owner. Record creative decisions according to the operating mode.
