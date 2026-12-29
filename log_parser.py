import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import datetime


def parse_log_line(line: str) -> dict | None:
    """Parses either JSON logs (like Kibana/ELK exports) or standard plain-text API logs."""
    
    line = line.strip()
    # print(f"line: {line}")
    if not line:
        return None

    # 1. Try JSON format first
    if line.startswith("{"):
        # print(f"line is json line")
        try:
            data = json.loads(line)
            # print(f"json data: {data}")
            return {
                "timestamp": data.get("timestamp", "unknown"),
                "status": int(data.get("status", 0)),
                "endpoint": data.get("endpoint", "unknown"),
                "org_id": data.get("org_id", "unknown"),
                "error_code": data.get("error_code", "none"),
                "latency_ms": float(data.get("latency_ms", 0)),
            }
        except (json.JSONDecodeError, ValueError):
            pass

    # 2. Fallback regex for plain-text logs:
    # Example: 2026-12-28T14:22:01Z status=429 endpoint=/v1/chat/completions org=org-123 code=rate_limit_exceeded latency=145ms
    pattern = (
        r"(?P<timestamp>\S+)\s+status=(?P<status>\d+)\s+endpoint=(?P<endpoint>\S+)"
        r"\s+org=(?P<org_id>\S+)\s+code=(?P<error_code>\S+)\s+latency=(?P<latency_ms>[\d.]+)ms"
    )
    match = re.search(pattern, line)
    if match:
        result = match.groupdict()
        result["status"] = int(result["status"])
        result["latency_ms"] = float(result["latency_ms"])
        return result

    return None


def analyze_logs(file_path: str, latency_threshold_ms: float = 2000.0) -> None:
    total_requests = 0
    error_counts = Counter()
    affected_orgs = defaultdict(int)
    endpoint_errors = Counter()
    slow_requests = []

    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            entry = parse_log_line(line)
            # print(f"entry for everyline: {entry}")
            if not entry:
                continue

            total_requests += 1
            status = entry["status"]

            if status >= 400:
                error_key = f"HTTP {status} ({entry['error_code']})"
                error_counts[error_key] += 1
                affected_orgs[entry["org_id"]] += 1
                endpoint_errors[entry["endpoint"]] += 1

            if entry["latency_ms"] >= latency_threshold_ms:
                slow_requests.append(entry)
    print("\n=== INCIDENT TRIAGE SUMMARY ===")
    print(f"Total Parsed Requests : {total_requests}")
    print(f"Total Failed Requests : {sum(error_counts.values())}")
    print(f"Slow Requests (>{latency_threshold_ms}ms): {len(slow_requests)}")

    print("\n--- Top Error Breakdown ---")
    for err, count in error_counts.most_common():
        print(f"  {err}: {count}")
    
    print("\n--- Most Impacted Organizations ---")
    for org, count in sorted(affected_orgs.items(), key=lambda x: x[1], reverse=True)[:5]:
        print(f"  {org}: {count} errors")

    print("\n--- Failing Endpoints ---")
    for ep, count in endpoint_errors.most_common():
        print(f"  {ep}: {count} errors")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Triage API error logs for root-cause investigation.")
    parser.add_argument("logfile", help="Path to JSON or plain-text log file")
    parser.add_argument("--slow-ms", type=float, default=2000.0, help="Latency threshold in milliseconds")
    args = parser.parse_args()

    analyze_logs(args.logfile, args.slow_ms)
