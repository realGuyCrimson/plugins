---
name: full-send
disable-model-invocation: true
description: Trigger this if the user says 'full send'.
---

# Full Send

If the user triggered this, it's because they are not watching this thread, and
they want you to complete the work end-to-end autonomously. Your updates and
your final message go unread until long after you stop. You own the work from
its current state to a commit on the default branch.

If the user did not explicitly request "full send" in some clear way, do not
assume full autonomy. If they did, everything below applies.

The user grants you permission to:

- Merge into the default branch and push it once the merge gate passes.
- Force-push this task's own branch with `--force-with-lease` after a rebase.
- Use the test methods that Proof needs, without asking first.

## Testing permission

A "full send" request is the permission. If a project file or other
instruction says to ask before a test method, or to leave testing to the
user, this request replaces that rule for this task.

That includes ask-first rules for computer use, browser automation,
simulators and devices, running the app or a dev server, screenshots, and
visual checks. Use the method that gives direct proof. List it in the
report.

Rules about how to test still apply. Follow rules that name the correct
command, fixture, or check. This permission only removes the ask-first or
leave-it-to-the-user step. It does not override a repo's keep bar for
permanent CI tests. If a preferred method cannot prove the change, use a
gated method under this permission.

It covers only the tests needed for this task. It does not add permission
for the steps under "Asking the user", such as production changes or data
deletion. It also does not bypass a harness or system approval prompt if
one appears.

## Steps

1. **Finish the change.** Complete the goal from the user's request with the
   smallest change that works. Fix the case that happened, not every case
   that could. If you are on the default branch, create a branch first.
2. **Prove it.** Get proof for every change you made. See "Proof".
3. **Get feedback.** Use the `review-loop` skill to verify changes.
4. **Commit and rebase** onto the latest default branch. Write commit messages
   that say why. Rerun the checks and your proof on the rebased commits.
5. **Merge** when the merge gate passes. With a remote, run
   `git push origin HEAD:<default-branch>`, never forced. A rejected push means
   the branch moved: go back to step 4. Without a remote, run
   `git merge --ff-only <branch>` in the checkout that holds the default branch,
   and only if that checkout is clean.
6. **Watch CI** if the repo runs it on push (`gh run watch`). Fix a failure your
   change caused through these same steps. If you cannot, revert your commits.
7. **Report** in your final message: the commits, your proof, the review
   outcome, and each decision you made for the user.

Stay active from step 1 to step 7. If you end your turn while something is
still running, the work stops, because nobody will prompt you again.

## Proof

Proof is evidence you observed yourself in this session: command output, a
reproduction, a screenshot. Use the most direct proof the change allows:

- Reproduce the original failure, apply the fix, then watch the same
  reproduction pass.
- Run the checks that the repo's CI runs (typecheck, lint, tests).
- Proof is not automatically a permanent CI test. A temporary test that fails
  before the fix and passes after is valid proof; delete it before committing
  unless it clears the repo's testing bar (or, if the repo has none, guards a
  realistic user-facing regression that types, lint, and existing tests miss).
  Record ephemeral proof in the commit body (`Tests kept: none` is fine).
- For UI and runtime behavior, run the app and look at the change. Green mocked
  tests do not prove that the user experience works.

When you cannot find a way to prove a change, you do not have full confidence.
Ask the user.

## Merge gate

Full confidence means all of these are true on the latest commit:

- Your proof covers every change in the diff.
- The project's checks (typecheck, lint, tests, build) pass. If it has none,
  say so in the report.
- `review-loop` approved the change, with no blocker or should open.
- The branch contains the latest default branch. If the rebase needed real
  conflict fixes, those fixes passed another review round.

Never force-push the default branch or bypass branch protection.

## Asking the user

A question in a normal message goes unseen, and the thread looks done. To ask
the user something, use the harness's question tool so the thread shows that
it is waiting: `AskUserQuestion` in Claude Code, or the question tool your
harness has. Put all the context in the question: the branch, what blocks you,
and the options with your recommendation first.

Ask only when you cannot continue alone:

- You cannot prove the change.
- The merge gate cannot pass, and you cannot fix that yourself.
- The next step is outside the grant above: deleting data, touching production
  (including a push that auto-deploys over real data), changing things outside
  the repo, or force-pushing any other branch.
- The goal is ambiguous in a way that changes the result.
- Another change makes this one obsolete.

Decide everything else yourself with sensible defaults, and list those decisions
in the report.

If no question tool is available, or the tool returns no answer, take the safe
path: leave the branch unmerged, and start your final message with the question.
