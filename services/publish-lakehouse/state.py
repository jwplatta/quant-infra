#!/usr/bin/env python3
"""Record publication handoffs and guard attempts across containers."""
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import uuid

ROOT = Path(os.environ.get("PUBLISH_LOG_DIR", "/workspace/tmp/logs"))
DATASETS = {"options", "order_book", "level_one"}


def event(status, step, detail=""):
    now = dt.datetime.now(dt.timezone.utc)
    ROOT.mkdir(parents=True, exist_ok=True)
    active = ROOT / "publication-state.jsonl"
    month_file = ROOT / ".publication-state-month"
    month = now.strftime("%Y-%m")
    old = month_file.read_text().strip() if month_file.exists() else month
    if old != month and active.exists():
        active.rename(ROOT / f"publication-state.{old}.jsonl")
    month_file.write_text(month + "\n")
    cutoff = now.year * 12 + now.month - 3
    for path in ROOT.glob("publication-state.????-??.jsonl"):
        try:
            year, mon = map(int, path.name.split(".")[1].split("-"))
            if year * 12 + mon < cutoff:
                path.unlink()
        except ValueError:
            continue
    record = {"timestamp": now.isoformat(), "run_id": os.getenv("PUBLICATION_RUN_ID"),
              "dataset": os.getenv("PUBLICATION_DATASET"), "date": os.getenv("PUBLICATION_DATE"),
              "status": status, "step": step, "detail": detail,
              "detail_log": os.getenv("PUBLICATION_DETAIL_LOG"),
              "iceberg_snapshot": None, "cache_object": None}
    with active.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def main():
    action = sys.argv[1]
    if action == "event":
        event(*sys.argv[2:])
        return 0
    dataset, date = sys.argv[2:4]
    if dataset not in DATASETS or dt.date.fromisoformat(date).isoformat() != date:
        raise ValueError("invalid dataset or date")
    ROOT.mkdir(parents=True, exist_ok=True)
    with (ROOT / ".publication.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("Another publication is running; try again later", file=sys.stderr)
            return 1
        markers = ROOT / "publication-recovery"
        markers.mkdir(exist_ok=True)
        marker = markers / f"{dataset}_{date}.json"
        if action == "clear":
            if not marker.exists():
                print("No recovery marker exists", file=sys.stderr)
                return 1
            os.environ.update(PUBLICATION_DATASET=dataset, PUBLICATION_DATE=date,
                              PUBLICATION_RUN_ID=str(uuid.uuid4()))
            event("cleared", "recovery", "operator confirmed investigation")
            marker.unlink()
            return 0
        if action != "run":
            raise ValueError("unknown action")
        if marker.exists():
            print(f"Recovery required: inspect {marker} and logs before clearing", file=sys.stderr)
            return 1
        run_id = str(uuid.uuid4())
        os.environ.update(PUBLICATION_DATASET=dataset, PUBLICATION_DATE=date,
                          PUBLICATION_RUN_ID=run_id)
        with marker.open("x", encoding="utf-8") as stream:
            json.dump({"run_id": run_id, "dataset": dataset, "date": date}, stream)
            stream.flush()
            os.fsync(stream.fileno())
        event("started", "attempt")
        script = Path(__file__).parent / f"publish-{dataset.replace('_', '-')}-day.sh"
        child = subprocess.Popen(
            ["bash", str(script), date], start_new_session=True, pass_fds=(lock.fileno(),)
        )
        def forward(signum, _frame):
            os.killpg(child.pid, signum)
        signal.signal(signal.SIGTERM, forward)
        signal.signal(signal.SIGINT, forward)
        status = child.wait()
        event("completed" if status == 0 else "failed", "attempt", f"exit={status}")
        if status == 0:
            marker.unlink()
        else:
            print(f"Recovery required: {marker}", file=sys.stderr)
        return status


if __name__ == "__main__":
    sys.exit(main())
