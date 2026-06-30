# Kubernetes DNS Flakiness with Zeroshot

## Problem

This host runs inside Kubernetes with `ndots:5` in `/etc/resolv.conf`. External DNS lookups (e.g., `api.github.com`) are intermittent — first call succeeds, subsequent calls within seconds fail with "Could not resolve host". This is a known Kubernetes CoreDNS behavior where `ndots:5` causes search-domain exhaustion before hitting the upstream resolver.

## Symptoms in Zeroshot

- Daemon launches successfully, worktree is created
- Daemon hangs silently after "Worktree setup complete" — no further log entries
- `ps aux` shows opencode agent processes running (CPU usage), but no progress
- `tail -f <cluster-id>-daemon.log` shows no new content after worktree creation
- Manual `gh issue view N` works on first call, fails on second within seconds

## Diagnostic Steps

```bash
# Check resolv.conf for ndots
cat /etc/resolv.conf | grep ndots

# Test DNS resolution pattern
for i in 1 2 3; do
    curl -s --connect-timeout 10 -o /dev/null -w "Attempt $i: %{http_code}\n" https://api.github.com
    sleep 1
done
# Expected pattern: 200, then 000 (DNS failure) on subsequent calls

# Check for stale zeroshot status processes
ps aux | grep 'zeroshot status' | grep -v grep
```

## Workarounds

### 1. Pass issue as markdown file (preferred)
Bypass GitHub API dependency entirely:
```bash
# Write issue content to a markdown file, then pass it to zeroshot
zeroshot run /tmp/issue-N.md --pr --provider opencode -d
```

### 2. Kill stale status processes
Stale `zeroshot status` child processes can block the daemon:
```bash
ps aux | grep 'zeroshot status' | grep -v grep | awk '{print $2}' | xargs kill
```

### 3. Retry GitHub API calls
When DNS works on first attempt, use it immediately — don't batch calls:
```bash
gh pr list --head zeroshot/<cluster> --json number,title,url,state
```

## Root Cause Reference

- Kubernetes CoreDNS `ndots` behavior: https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/#pod-s-dns-configuration
- The `options ndots:5` means the resolver tries each search domain before giving up and querying the upstream. For short names, this exhausts search domains causing delay/failure.
