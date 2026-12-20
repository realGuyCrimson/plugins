---
name: full-stop
disable-model-invocation: true
description: Trigger this if the user says 'full stop' as a command to prepare a branch without merging it.
---

# Full Stop

Do the same work as `full-send`, but stop with a branch ready for the user to
merge. Never merge it.

Read [full-send](../full-send/SKILL.md) and follow its workflow, proof rules,
and review steps. An explicit "full stop" request authorizes that work without
a separate "full send" request. That includes full-send's testing permission.
Its merge permission does not apply. The rules below take precedence.

## No merging

You may commit, rebase, fix conflicts, and push this task's own branch, with
`--force-with-lease` after a rebase. Never merge into or push to the default
branch, bypass branch protection, or delegate those actions.

## Stop at the gate

Use full-send's merge gate as the readiness check. Replace its merge and CI
steps with a handoff. Proof and review must cover the final diff.

- **Ready to merge:** the gate passes.
- **Blocked:** explain what prevents readiness, what you tried, and what is
  needed. Follow full-send's rules for asking the user.

Report the branch, head commit, verdict, proof, reviewer outcome, remaining
risks, and the exact command that merges it.
