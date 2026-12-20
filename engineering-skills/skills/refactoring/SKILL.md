---
name: refactoring
description: Use when restructuring code without changing behavior, such as cleanups, renames, moves, or API reshapes.
---

# Refactoring

The structure changes. The behavior does not. If the cleanup reveals a bug or a
missing feature, split it out and ship the structural change first.

1. **Pin the behavior first:** a characterization test, a snapshot, or a script
   that compares old and new output. If the area has no coverage, write the pin
   before touching anything. A type check or lint is not a pin.
2. **Name the target shape:** layout, types, and call graph as you would build it
   today. If it crosses a function boundary, use
   [codebase-design](../codebase-design/SKILL.md).
3. **Subtract before you add:** delete dead code, one-caller wrappers, and
   redundant validators.
4. **Move in small steps** that each keep the pin green. For API changes, migrate
   every caller and delete the old API in the same pass. Check renames against
   strings and docs too.
5. **Prove behavior is unchanged** by running the real thing, not "it compiles".
6. **Keep it only if it is easier to read.** Otherwise revert.

Report the structure that changed, the pin you held it against, the proof, and
what you reverted.
