---
name: zeroshot
description: Use when the user asks to implement a GitHub issue using zeroshot, run a multi-agent coding workflow, or autonomously implement and verify a code change with a resulting PR. Supports opencode (LM Studio, local) and claude (Anthropic API) providers. Launches zeroshot in daemon mode (--pr --provider <provider> -d), monitors progress via logs, and reports the final outcome.
version: 1.5.0
author: Jon Regeimbal
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [zeroshot, multi-agent, github, pr, implementation, coding-agent, autonomous, blind-validation]
    related_skills: [plan, requesting-code-review]
---

# Zeroshot Multi-Agent Implementation

## Overview

Zeroshot orchestrates planner → implementer → validators in an isolated git worktree. Independent validators verify the work without seeing the implementer's reasoning (blind validation), looping until the change is verified or rejected. Tasks scale automatically: trivial tasks use 1 agent, critical tasks use up to 7. Use it when the user wants autonomous multi-agent implementation of a GitHub issue with a resulting PR.

Run in daemon mode (`-d`) so hermes is not blocked for the entire run — zeroshot clusters can take 30-180 minutes for non-trivial tasks.

## Provider Selection

Choose a provider based on what's available in the environment:

| Provider | Flag | When to use |
|---|---|---|
| `opencode` | `--provider opencode` | Default for local dev. Uses LM Studio via the baked-in opencode config. |
| `claude` | `--provider claude` | Anthropic API (requires `ANTHROPIC_API_KEY`). Stronger reasoning, slower, costs tokens. |

If the user doesn't specify, default to `opencode` for local repos and `claude` when the user mentions Anthropic or wants higher-quality output.

## When to Use

- User says "use zeroshot to implement issue #N"
- User asks for autonomous or multi-agent implementation of a GitHub issue
- User wants a verified PR produced from an issue description or markdown file

Don't use for:
- Simple one-shot edits (use opencode, claude-code, codex, or the terminal directly)
- Tasks without a GitHub issue number, markdown file, or clear inline description

## Steps

1. **Confirm the target repo.** If the user has not specified `owner/repo`, ask for it before proceeding.

2. **Navigate to the repo.** Check whether the directory already exists before deciding what to do — never run `gh repo clone` when the directory is already present, as it will always fail:
   ```bash
   # First, check for stale state (abandoned rebase, unmerged files):
   git status --short
   # If output shows conflicts or "rebase in progress", abort first:
   git rebase --abort 2>/dev/null; git reset --hard origin/main 2>/dev/null
   # If already cloned ([ -d /opt/data/<repo> ] is true):
   cd /opt/data/<repo> && git pull --rebase
   # If not yet cloned:
   cd /opt/data && gh repo clone <owner>/<repo> && cd <repo>
   ```
   Use `git pull --rebase` without explicit remote or branch — it uses the tracking-branch configuration set by `git clone` and works regardless of the default branch name.

   Run `git pull --rebase` **exactly once**. Whether it prints "Already up to date." or pulls new commits, that is a success — proceed immediately to step 3. Do not run it again.

3. **Check for an existing cluster**, then launch once if none exists:
   ```bash
   zeroshot list
   ```
   If a cluster for this repo is already `running` or in `setup`, record its ID and skip to step 4. Do not launch another cluster.

   If no relevant cluster exists, launch zeroshot **exactly once** from the repo root:
   ```bash
   zeroshot run <issue_number> --pr --provider opencode -d   # local dev (LM Studio)
   zeroshot run <issue_number> --pr --provider claude -d     # Anthropic API
   ```
   For a markdown file:
   ```bash
   zeroshot run path/to/spec.md --pr --provider opencode -d
   ```
   For inline text:
   ```bash
   zeroshot run "description of task" --pr --provider opencode -d
   ```
   If the command exits 0 and prints a cluster ID (e.g., `Started cobalt-lion-31`), record the ID and proceed. Do not run `zeroshot run` again regardless of what happens next.

4. **Confirm it's running**, then report the cluster ID to the user:
   ```bash
   zeroshot status <cluster-id>
   ```
   Do NOT use `zeroshot logs -f` or `-w` — those stream indefinitely and block the agent. Use status-based polling instead.

   Poll with a mandatory sleep between each check — rapid-fire status calls do not speed anything up.
   **Keep polling until the status shows `VERIFIED` or `REJECTED`. Do not stop for any other status.**
   ```bash
   # Repeat this block until you see VERIFIED or REJECTED — there is no fixed iteration limit.
   # Use Python sleep to avoid shell 'sleep' timing out in the terminal tool:
   python3 -c "import time; time.sleep(60)" && zeroshot status <cluster-id>
   # Set timeout=120 on the terminal call to give Python sleep + status check room.
   # → if status is VERIFIED or REJECTED: stop and proceed to step 5
   # → if status is anything else (running, setup, validating, etc.): run this block again
   ```
   A typical non-trivial cluster takes 30-180 minutes. You will likely need to run the block 20-180 times.
   Never stop polling because of time elapsed or because you have polled "enough" — only `VERIFIED` or `REJECTED` ends the loop.

   **If the cluster disappears from `zeroshot status` / `zeroshot list`**, do NOT assume failure. Zeroshot auto-deletes successful clusters after the PR is created — this is normal. To distinguish success from a true crash:
   ```bash
   grep "Cleaned up worktree isolation" ~/.zeroshot/<cluster-id>-daemon.log
   ```
   - Line present → cluster completed and auto-cleaned → check GitHub for the PR:
     ```bash
     gh pr list --repo <owner>/<repo> --state all --limit 5
     ```
   - Log file missing entirely → cluster may have crashed before starting. Report the situation to the user.

   **If status stays in `setup` for more than 2 minutes**, stop polling status and check the setup log instead:
   ```bash
   tail -50 ~/.zeroshot/<cluster-id>-daemon.log
   ```
   Common causes: LM Studio unreachable (for `opencode`), Anthropic API key not injected (for `claude`). Report what the log shows to the user rather than continuing to poll.

5. **Report the outcome** once the cluster finishes:
   - `VERIFIED` — PR was opened. Report the PR URL to the user.
   - Cluster auto-deleted (gone from `zeroshot list`) — this means success with `--pr`. Find and report the PR URL via `gh pr list`.
   - `REJECTED` — zeroshot exhausted retries. Report the failure summary and ask whether to resume or adjust.
   - To resume after failure or interruption:
     ```bash
     zeroshot resume <cluster-id> --provider opencode   # or --provider claude
     ```

6. **Remove the worktree** once report was sent to the user:
   (Optional) Clean up the worktree to avoid clutter.  Find the worktree path with `git worktree list | grep <cluster-id>` and remove it:
   ```bash
   git worktree remove <worktree-path>/<cluster-id>
   ```

## Management Commands

```bash
zeroshot list                    # show all clusters (active and past)
zeroshot status <cluster-id>     # current state — use this for polling (returns immediately)
zeroshot stop <cluster-id>       # graceful stop (waits for current agent to finish)
zeroshot kill <cluster-id>       # force-kill immediately
zeroshot resume <cluster-id>     # resume from last persisted checkpoint
```

## Common Pitfalls

1. **Not in the repo root.** Zeroshot creates worktrees relative to the current directory. Always `cd` into the repo before running.
2. **GitHub auth missing.** Run `gh auth status` first. The container has `gh` pre-configured; if it fails, report to the user rather than proceeding.
3. **Missing remote.** Zeroshot resolves issue numbers from the repo's `origin` remote. Ensure the cloned repo has a GitHub `origin`.
4. **Streaming logs.** Never use `zeroshot logs -f` or `-w` — they stream indefinitely and stall the agent. Use `zeroshot status <id>` in a short polling loop instead.
5. **Launching multiple clusters.** Run `zeroshot run` exactly once per session. Check `zeroshot list` first — if a cluster already exists for this repo, use it. Launching extras wastes resources and creates confusion about which cluster to track.
6. **Stopping too early.** The only valid reason to stop polling is seeing `VERIFIED` or `REJECTED` in the output. Do not stop because the loop ran a certain number of times, because it "seems like it's taking too long," or because you ran out of patience. If the status is anything else, sleep 60 seconds and check again. Do not call `zeroshot status` without sleeping in between — rapid-fire calls fill context with duplicate output and do not speed anything up.
7. **Cluster stuck in setup.** If `State: setup` persists for more than 2 minutes, stop polling status and read the setup log (`tail -50 ~/.zeroshot/<cluster-id>-daemon.log`). The log will reveal the actual error. Do not keep polling status — the state will not change until the underlying problem is fixed.
8. **Cluster disappears from `zeroshot list` — this is success, not failure.** Zeroshot auto-deletes the cluster record after a successful `--pr` run. If a cluster you were tracking is suddenly missing, check `grep "Cleaned up worktree isolation" ~/.zeroshot/<cluster-id>-daemon.log` and `gh pr list --repo <owner>/<repo> --state all --limit 5` before concluding it failed. A missing cluster with a daemon log that ends in cleanup is the normal success path.

## Synchronization Stalls

Zeroshot clusters can stall due to orchestrator race conditions between agents. See `references/zeroshot-sync-stall.md` for details on both patterns.

**Quick fix for any stall:** kill and relaunch the cluster:
```bash
zeroshot kill <cluster-id>
zeroshot run <issue> --pr --provider opencode -d
```

9. **Corrupted cluster (0 messages, SIGINT during init).** If `zeroshot status` reports `State: corrupted` with 0 messages and a "corrupted / SIGINT during initialization" warning, kill it and relaunch: `zeroshot kill <id>` → `zeroshot run ... -d`. This typically happens when the daemon is interrupted before the orchestrator finishes initialization.
10. **Persistent spawn timeout warning (opencode provider).** The status output may show `Failure: Spawn timeout after 30s - provider CLI hung` with stdout/stderr from the launcher. This is a **non-fatal** warning on some runs — the cluster may still complete successfully if agents continue making progress (message count increases, agents transition states). Do NOT kill or restart based on this message alone; keep polling status. Only act if agents actually stall (no new messages for 10+ minutes).
11. **Spawn timeout failure message during run.** When polling `zeroshot status`, a persistent `Failure: Spawn timeout after 30s - provider CLI hung` line may appear in the output (especially with `opencode` / LM Studio). This is a transient provider-side issue — the cluster daemon continues running and making progress despite the message. Do NOT treat this as fatal or stop polling; keep checking until you see `VERIFIED` or `REJECTED`. If the cluster genuinely fails, the state will eventually change to something other than `running`.
12. **Cluster launched but immediately corrupted.** If a newly launched cluster appears as `State: corrupted` with 0 messages, run `zeroshot kill <id>` and relaunch. This can happen from SIGINT during initialization or a provider startup race.
13. **GitHub PAT missing `workflow` scope for CI config changes.** When zeroshot modifies `.github/workflows/` files (e.g., adding SonarCloud scan steps, coverage jobs), the push will be rejected with `refusing to allow a Personal Access Token to create or update workflow ... without workflow scope`. The fix: go to https://github.com/settings/tokens → edit the PAT → check `workflow` → save. If the token was already updated on GitHub but gh CLI still shows old scopes, re-authenticate with `gh auth login --with-token <new-token>` or `gh auth setup-git` to refresh the cached scope list before retrying the push.
14. **Validator passes tests but cluster stalls on missing `completedAt`.** The validator agent completes its test suite (e.g., "340 passed") and reports a quality gate PASS, but the orchestrator's git-pusher never proceeds because it waits for a `completedAt` field in the validator's output that never arrives. Symptoms: all agents idle, message count static for 5+ minutes, daemon log shows `Logic evaluation error for agent git-pusher: Required quality gate blocked ... reason="missing completedAt"`. Fix: kill and relaunch (`zeroshot kill <id>` → `zeroshot run ... -d`). This is a known orchestrator race condition — the validator's output format doesn't always include the lifecycle field the git-pusher expects.
15. **Stale repo state blocks git pull.** Before running `git pull --rebase`, check for unmerged or conflicted state (`git status --short`). An abandoned rebase, detached worktree, or uncommitted changes can cause `git pull` to fail with "unmerged files" or "Pulling is not possible because you have unmerged files." Fix: abort any in-progress rebase (`git rebase --abort`), then reset to origin (`git reset --hard origin/main`) if local commits are already merged upstream. Never run `git pull --rebase` when the repo has unresolved state — clean it first.

16. **Shell `sleep 60 &&` times out in polling loops.** When running `sleep 60 && zeroshot status <id>` as a single terminal command, the terminal tool's default timeout can kill the sleep itself (exit code 124) before the status check runs. Use Python instead: `python3 -c "import time; time.sleep(60)" && zeroshot status <cluster-id>` with an explicit `timeout=120` on the terminal call. This avoids the shell sleep being killed prematurely and ensures reliable 60-second intervals between polls.

17. **Cluster stops with hook failure but no changes were needed.** When the issue is already fixed in `main`, the worker produces no diff and the git-pusher fails with "completed without creating a PR/MR (no pr_number, mr_number, pr_url, or mr_url in output)." The cluster state shows `stopped` (not `running`). This is a **valid outcome** — the fix already exists. Check `git diff main..zeroshot/<cluster-id>` in the worktree; if it's empty, no changes were needed. Report this to the user rather than relaunching.

## Verification Checklist

- [ ] `owner/repo` confirmed with the user
- [ ] Repo cloned and working directory is the repo root
- [ ] `gh auth status` passes
- [ ] `zeroshot run` command includes `-d --pr --provider <opencode|claude>`
- [ ] Cluster ID recorded from launch output
- [ ] Outcome (PR URL or failure summary) reported to the user
