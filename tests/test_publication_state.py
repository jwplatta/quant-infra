import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "services/publish-lakehouse/state.py"


class PublicationStateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.script = self.root / "state.py"
        self.script.write_text(SOURCE.read_text())
        (self.root / "publish-options-day.sh").write_text('exit "${TEST_STATUS:-0}"\n')
        self.env = dict(os.environ, PUBLISH_LOG_DIR=str(self.root / "logs"))

    def run_state(self, *args, status="0"):
        return subprocess.run([sys.executable, str(self.script), *args],
                              env=dict(self.env, TEST_STATUS=status), capture_output=True, text=True)

    def test_failed_attempt_blocks_retry_until_clear(self):
        args = ("options", "2026-11-23")
        self.assertEqual(self.run_state("run", *args, status="1").returncode, 1)
        marker = self.root / "logs/publication-recovery/options_2026-11-23.json"
        self.assertTrue(marker.exists())
        self.assertEqual(self.run_state("run", *args).returncode, 1)
        self.assertEqual(self.run_state("clear", *args).returncode, 0)
        self.assertEqual(self.run_state("run", *args).returncode, 0)
        self.assertFalse(marker.exists())
        lines = (self.root / "logs/publication-state.jsonl").read_text().splitlines()
        self.assertEqual([json.loads(line)["status"] for line in lines],
                         ["started", "failed", "cleared", "started", "completed"])

    def test_lock_rejects_overlap(self):
        logs = self.root / "logs"
        logs.mkdir()
        with (logs / ".publication.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            result = self.run_state("run", "options", "2026-11-23")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Another publication", result.stderr)


if __name__ == "__main__":
    unittest.main()
