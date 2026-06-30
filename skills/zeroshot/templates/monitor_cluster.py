import subprocess
import time
import sys

def get_status(cluster_id):
    try:
        res = subprocess.run(['zeroshot', 'status', cluster_id], capture_output=True, text=True)
        return res.stdout.strip()
    except Exception as e:
        return f"Error: {e}"

def check_pr(repo):
    try:
        res = subprocess.run(['gh', 'pr', 'list', '--repo', repo, '--state', 'all', '--limit', '5'], capture_output=True, text=True)
        return res.stdout.strip()
    except Exception as e:
        return f"Error checking PRs: {e}"

def main(cluster_id, repo, max_checks=30, interval=60):
    print(f"Monitoring cluster: {cluster_id} in repo: {repo}")
    last_status = ""
    for i in range(max_checks):
        status = get_status(cluster_id)
        if not status:
            # If status is empty, check if it just finished or disappeared
            print("Status empty. Checking for cluster disappearance/success...")
            print(check_pr(repo))
            break

        print(f"[{time.strftime('%H:%M:%S')}] Status:\n{status}\n{'-'*40}")
        last_status = status

        if "State: VERIFIED" in status or "State: REJECTED" in status:
            print("Final state reached.")
            break
        
        # Handle cluster disappearance (success path for --pr)
        if "No active clusters" in status or "No clusters found" in status:
            print("Cluster disappeared. Checking GitHub for new PR...")
            print(check_pr(repo))
            break

        time.sleep(interval)
    else:
        print("Monitoring timed out.")
        print("Last known status:")
        print(last_status)

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: monitor_cluster.py <cluster_id> <owner/repo>")
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
