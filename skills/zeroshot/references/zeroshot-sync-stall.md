---
name: zeroshot-sync-stall
description: Reference for zeroshot synchronization stall patterns and fixes.
---

# Zeroshot Synchronization Stall (Race Condition)

## Summary
A known synchronization bug can occur in `zeroshot` where the multi-agent orchestration stalls indefinitely. Two distinct patterns:

### Pattern A: Validator `completedAt` missing
The validator agent completes its test suite and reports a quality gate PASS, but the orchestrator's git-pusher never proceeds because it waits for a `completedAt` field in the validator's output that never arrives.

**Symptoms:** All agents idle, `zeroshot status` static for 5+ minutes, daemon log shows:
```
Logic evaluation error for agent git-pusher: Required quality gate blocked git-pusher handoff: gate=tests status=PASS exitCode=0 command="..." sender=tester output="340 passed in 57.52s" reason="missing completedAt"
```

**Fix:** Kill and relaunch — `zeroshot kill <id>` → `zeroshot run <issue> --pr --provider opencode -d`

### Pattern B: Validator completes before implementation signals ready
The validator finishes faster than the implementation worker closes its lifecycle state. Orchestrator thinks work is done but implementation phase was never formally closed.

**Symptoms:** All agents idle, daemon log shows:
```
Logic evaluation error for agent git-pusher: Required quality gate blocked ... reason="completed before IMPLEMENTATION_READY"
```

**Fix:** Switch to `opencode go` provider with a higher-performance model (e.g., Qwen 3.7 Plus) to reduce timing gaps. Or kill and relaunch.

## Mitigation & Fixes
1. **Switch Providers:** Using `opencode go` with a higher-performance model (e.g., Qwen 3.7 Plus) significantly reduces both race conditions by improving agent responsiveness and state signaling stability.
2. **Restart/Resume:** Kill and relaunch is the most reliable fix for either pattern.
