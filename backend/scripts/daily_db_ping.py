#!/usr/bin/env python3
"""
Standalone Daily Database Ping / Keep-Alive Script
Can be run via system crontab, Windows Task Scheduler, or GitHub Actions.
Usage:
    python backend/scripts/daily_db_ping.py
"""
import os
import sys
from pathlib import Path

# Add backend directory to sys.path so app imports work
backend_dir = Path(__file__).resolve().parents[1]
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.services.cron_service import execute_db_ping


def main():
    print("[CRON] Initiating daily database keep-alive ping...")
    result = execute_db_ping()
    print(f"[CRON] Result: {result}")

    if result.get("status") == "healthy":
        print(f"[CRON] SUCCESS: DB ({result.get('backend')}) responded in {result.get('latency_ms')}ms")
        sys.exit(0)
    else:
        print(f"[CRON] FAILED: {result.get('error')}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

