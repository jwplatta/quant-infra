#!/usr/bin/env python3
"""Run once at 16:00 Chicago time on weekdays; do not replay missed runs."""
import datetime as dt
from pathlib import Path
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

state_dir = Path("/workspace/tmp/logs")
state_dir.mkdir(parents=True, exist_ok=True)
last_file = state_dir / ".publication-scheduler-date"
last_run = last_file.read_text().strip() if last_file.exists() else None
while True:
    now = dt.datetime.now(ZoneInfo("America/Chicago"))
    today = now.date().isoformat()
    if now.weekday() < 5 and now.hour == 16 and now.minute == 0 and today != last_run:
        last_run = today
        last_file.write_text(today + "\n")
        for dataset in ("options", "order_book"):
            result = subprocess.run([sys.executable, str(Path(__file__).with_name("state.py")), "run", dataset, today], check=False)
            print(f"{today} {dataset} exit={result.returncode}", flush=True)
    time.sleep(10)
