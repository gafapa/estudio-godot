---
name: playtest
description: "Run available seeded bot personas and turn measured gameplay findings into scoped feedback tickets."
---

# Playtest

Requires an integrated, gated commit and a working tools/playtest.sh (M1-B); if missing, record the prerequisite instead of improvising. Assign `playtester` with personas from data/playtest/personas.json, duration, seeds and one output directory per session.

From docs/playtests/PT-NNN.md: bugs become reproducible tickets, pacing problems become balance or rule proposals, clarity problems become UX tickets, and taste questions become Director decisions per the operating mode. Tag each ticket with origin `PT-NNN#k` and verify fixes in the next playtest. Bots cannot measure enjoyment, touch feel or retention.
