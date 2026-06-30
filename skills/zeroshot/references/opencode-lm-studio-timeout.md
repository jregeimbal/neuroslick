# LM Studio `opencode` Provider Timeout

## Symptom
Daemon log shows:
```
Error: Spawn timeout after 30s - provider CLI hung. stdout: ✓ Preflight checks passed
Spawning task...
  Provider: opencode
  JSON Schema: enforced
```
All 3 retries fail with the same error. Cluster enters `failed` state.

## Root Causes
1. **LM Studio not running** — The Mac Studio may be asleep, LM Studio closed, or the service crashed.
2. **No model loaded** — LM Studio UI shows "No model loaded" or a loading spinner.
3. **Network unreachable** — Agent host cannot reach `http://<mac-studio>:1234` (firewall, wrong hostname, DNS).
4. **Model too large / OOM** — LM Studio is swapping or stuck loading a large model.

## Diagnostic Steps
```bash
# 1. Check if LM Studio responds
curl -s --connect-timeout 5 http://jonathans-mac-studio:1234/models

# 2. If no response, check network
ping jonathans-mac-studio

# 3. On the Mac Studio, verify LM Studio is running and a model is loaded
```

## Resolution
- Start/restart LM Studio on the Mac Studio
- Load a model in the LM Studio UI before retrying
- Verify network connectivity from agent host to Mac Studio
- If LM Studio is unreliable, switch to `--provider claude` with `ANTHROPIC_API_KEY`

## Session Evidence (2026-06-26)
- Cluster: `twilight-titan-67`
- Provider: `opencode`
- Error: "Spawn timeout after 30s - provider CLI hung"
- All 3 retries exhausted
- LM Studio at http://jonathans-mac-studio:1234 was unreachable from the agent host
