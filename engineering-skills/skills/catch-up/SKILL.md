---
name: catch-up
description: Trigger this if the user says 'catch up' or 'catch me up'.
---

# Catch Up

Get the user back into flow on an old thread with minimal cognitive load, or
clear it out if the work is no longer needed.

A "catch up" request authorizes rebasing this task's branch, force-pushing
that branch with `--force-with-lease`, cleaning up task-started resources, and
settling on Drop. Never merge, and never delete a branch.

## 1. Check if the work is still needed

Fetch the latest `origin` (if there is a remote) and verify against the current
default branch:

- Was this work already merged?
- Does the problem still exist on the default branch (not fixed, removed, or
  obsoleted by newer architecture)?
- Is another branch or thread already further along?
- Is it still significant enough to deserve the user's attention?

Choose **DROP** only when the evidence is clear. Choose **CONTINUE** when the
work is still needed or when dropping is a borderline call.

## 2A. DROP — clean up, settle

1. **Record:** Say why in one line and name the branch, which stays.
2. **Clean up:** Stop task-started processes and resources (dev servers,
   watchers, tunnels, preview processes, temp databases/branches) strictly by
   recorded handle (task ID, PID after checking its command line, DB/branch
   name) — never by port, process name, or pattern. Leave shared data,
   unhandled items, and user-owned dirty worktree files untouched and note
   them.
3. **Settle:** If cleanup succeeded, call `t3_thread_organize`
   with `settle` as your last tool call when in T3 Code, then post a brief
   receipt. On any failure, report the blocker and leave the thread unsettled.

## 2B. CONTINUE — modernize and ELI5

1. **Modernize:**
   - Check base-branch changes since divergence for conceptual conflicts
     (changed APIs, invariants, or deleted/moved paths) — a clean rebase does
     not prove the implementation still fits.
   - If the goal still holds but the implementation no longer fits, stop before
     pushing and note the smallest credible rewrite in the ELI5.
   - Otherwise rebase onto the freshly fetched base (use a disposable worktree
     if the active one has uncommitted user edits), verify intent with
     `git range-diff`, run focused checks for the touched area, and push with
     `--force-with-lease` against the pre-rebase head SHA, if the branch was
     ever pushed.
2. **ELI5:** Leave the thread unsettled and summarize in plain English so the
   user can scan it in 15 seconds (no commit logs or diff play-by-play):
   - **What this is:** one sentence on the problem and why it still matters.
   - **Where it's at:** branch, what's built, rebase/rework status, and check
     results.
   - **What's left:** 1–3 bullets on actual blockers or remaining work.
   - **Next step:** one concrete action or single decision, recommendation
     first.
