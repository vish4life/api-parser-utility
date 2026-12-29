# API Log Triage utility
- A lightweight Python command-line tool built to quickly triage API and application logs during production incidents.

## Why I Built This

- In my day-to-day work supporting high-volume payment and core banking systems, investigating production incidents often involves digging through thousands of log lines in Kibana or raw exports to answer two urgent questions:
1. **What is failing?**
    - Specific HTTP status codes, error codes, or endpoints
2. **Who is affected?**
    - Whether an issue is isolated to a single customer/organization or systemic across the platform

>Note: I built this small CLI utility to parse raw JSON or plain-text logs into a clean, readable incident summary in seconds.

## How It Works (Execution Flow)
```mermaid
flowchart TD
    A[Start: Run CLI with Log File] --> B[Parse Terminal Arguments via argparse]
    B --> C[Open Log File & Read Line by Line]
    C --> D{Is Line Valid JSON?}
    D -- Yes --> E[Extract Fields via json.loads]
    D -- No --> F[Extract Fields via Regex Pattern]
    E --> G{Valid Log Entry?}
    F --> G
    G -- No / Blank --> C
    G -- Yes --> H[Increment Total Request Count]
    H --> I{HTTP Status >= 400?}
    I -- Yes --> J[Count Error Code, Org ID & Endpoint]
    I -- No --> K{Latency >= Threshold?}
    J --> K
    K -- Yes --> L[Flag as Slow Request]
    K -- No --> M{More Lines?}
    L --> M
    M -- Yes --> C
    M -- No --> N[Print Incident Triage Summary]
```

## Step-by-Step Breakdown

1. **CLI Input Parsing:** Uses Python's argparse module to accept the target log file path and an optional latency threshold (--slow-ms, defaulting to 2000ms).
2. **Dual-Format Log Parsing:** Reads the file line by line. It first attempts to parse structured JSON logs (standard for Kibana/ELK exports) and falls back to a regular expression (re) parser for plain-text key=value logs.
3. **Failure & Blast-Radius Aggregation:** Uses collections.Counter and collections.defaultdict to group 4xx and 5xx errors by error code, failing endpoint, and impacted organization ID (org_id).
4. **Latency Detection:** Flags any request whose response time exceeds the configured millisecond threshold.
5. **Summary Report:** Outputs a clean breakdown of total requests, failed requests, top error codes, top 5 impacted organizations, and failing endpoints.


# Getting Started
### Prerequisites
• **Python 3.10+** (Uses only Python standard library modules: `argparse`, `json`,`re`, `collections` — no external pip packages required).

### Usage

1. Clone the repository and run the script against the included sample log file:
```
python log_triage.py sample_api.log
```
2. To customize the slow-request latency threshold (for example, flagging anything over 1500ms):
```
python log_triage.py sample_api.log --slow-ms 1500
```

## Example Output

```
=== INCIDENT TRIAGE SUMMARY ===
Total Parsed Requests : 9
Total Failed Requests : 5
Slow Requests (>2000.0ms): 2

--- Top Error Breakdown ---
  HTTP 429 (rate_limit_exceeded): 3
  HTTP 504 (gateway_timeout): 1
  HTTP 401 (invalid_api_key): 1
  HTTP 500 (internal_server_error): 1

--- Most Impacted Organizations ---
  org-acme: 4 errors
  org-initech: 1 errors
  org-globex: 1 errors

--- Failing Endpoints ---
  /v1/chat/completions: 4 errors
  /v1/models: 1 errors
  /v1/audio/transcriptions: 1 errors
```

## Project Structure

- log_parser.py — Main CLI script for log parsing and incident summarization.
- sample_api.log — Sample mixed JSON and plain-text API log file for testing.
- README.md — Project documentation and execution flow.
