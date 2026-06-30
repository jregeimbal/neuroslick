# Zeroshot Opencode + LM Studio JSON Parsing Failure

## Problem

When using `zeroshot run --provider opencode -d`, the opencode provider (LM Studio) streams non-JSON log events that zeroshot cannot parse as the required structured JSON block. This causes ALL agents to fail.

## Symptoms

- Worker agent: `"Agent output missing required JSON block"` — raw output contains step-finish events, token counts, session IDs
- Validator agents: `"Spawn timeout after 30s - provider CLI hung"` — opencode process hangs on spawn
- Cluster state eventually shows `REJECTED` or disappears from `zeroshot list`
- No PR is created, worktree is cleaned up

## Error Log Pattern

```
[Agent worker] Reformatting failed: Output reformatting not available: SDK not implemented for provider "opencode". Agent output must be valid JSON. Raw output (last 200 chars): ...sessionID":"ses_...","type":"step-finish","tokens":{...}...

================================================================================
🔴 AGENT OUTPUT MISSING REQUIRED JSON BLOCK
================================================================================
Agent: worker, Role: implementation, Provider: opencode
Output (last 500 chars): ...{"type":"step_finish",...}...
================================================================================

[Agent validator-code] Task ... reported completed but produced invalid structured output; treating task as failed: Agent worker output missing required JSON block

================================================================================
🔴 TASK EXECUTION FAILED - AGENT: validator-code (Attempt 1/3)
================================================================================
Error: Spawn timeout after 30s - provider CLI hung. stdout: ✓ Preflight checks passed
Spawning task...
  Provider: opencode
  JSON Schema: enforced, stderr: 
Will retry in 2000ms...

================================================================================
🔴🔴🔴 MAX RETRIES EXHAUSTED - AGENT: validator-code 🔴🔴🔴
================================================================================
All 3 attempts failed
Final error: Spawn timeout after 30s - provider CLI hung.
```

## Root Cause

LM Studio's opencode mode returns streaming log events (step-finish, token counts) mixed with actual agent output. Zeroshot expects clean JSON blocks from each agent but receives garbled output. The structured output SDK is not implemented for the opencode provider.

## Fix

- **Primary:** Use `--provider claude` instead of `--provider opencode`
- **Fallback:** Implement the fix manually via terminal (read issue, inspect code, make changes, open PR with `gh pr create`)
- **Long-term:** Fix LM Studio opencode config to return clean JSON output

## References

- Skill: `zeroshot` — Common Pitfall #8
- Daemon log location: `/opt/data/home/.zeroshot/<cluster-id>-daemon.log`