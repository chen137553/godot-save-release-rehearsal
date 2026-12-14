"""Integration checks against built EXEs. Run with python -B -m unittest -v."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import rehearse

HERE = Path(__file__).resolve().parent
OLD, NEW, RENAMED = (HERE / "build" / name / "Tidewatch.exe" for name in ("v1", "v2", "renamed"))


class Releases(unittest.TestCase):
    def run_pair(self, new, code, *args):
        child = subprocess.run(
            [sys.executable, "-B", HERE / "rehearse.py", OLD, new, *args],
            capture_output=True, timeout=95,
        )
        self.assertEqual(child.stderr, b"")
        self.assertNotIn(b"app_userdata", child.stdout)
        self.assertNotIn(b"Users", child.stdout)
        report = json.loads(child.stdout)
        self.assertEqual((child.returncode, report["exit_code"]), (code, code))
        return report

    def test_handoff_and_restart(self):
        r = self.run_pair(NEW, 0)
        self.assertTrue(r["same_user_dir"])
        self.assertEqual(r["v1_user_files_after_save"], 1)
        self.assertEqual([p["files_after_probe"] for p in r["processes"][:2]], [0, 0])
        self.assertEqual([p["stage"] for p in r["processes"]],
                         ["v1.probe", "v2.probe", "v1.seed", "v2.upgrade", "v2.restart"])
        self.assertTrue(all(p["exit_code"] == 0 for p in r["processes"]))
        self.assertEqual([c["stage"] for c in r["checks"]],
                         ["v1.save", "v2.load", "v2.save", "v2.restart.load"])
        self.assertEqual([c["actual"]["beacon_lit"] for c in r["checks"]], [False, False, True, True])
        self.assertTrue(all(c["actual"]["has_compass"] for c in r["checks"]))

    def test_rename_loses_compass_despite_clean_exits(self):
        r = self.run_pair(RENAMED, 1)
        self.assertFalse(r["same_user_dir"])
        self.assertEqual((r["status"], r["failure_stage"]), ("progress_mismatch", "v2.load"))
        self.assertTrue(r["expected"]["has_compass"])
        self.assertFalse(r["actual"]["has_compass"])
        self.assertEqual(r["actual"]["status"], "missing")
        self.assertEqual([p["exit_code"] for p in r["processes"]], [0, 0, 0, 0])

    def test_unconfirmed_probe_stops_before_seed(self):
        # Intentionally give V2 a different expected root. APPDATA stays isolated.
        launch = rehearse.launch

        def mismatch(exe, phase, env, root, timeout, event):
            if exe == NEW:
                env["TRIAL_ROOT"] = str(root / "other")
            return launch(exe, phase, env, root, timeout, event)

        with patch.object(rehearse, "launch", mismatch):
            r = rehearse.rehearse(OLD, NEW)
        self.assertEqual((r["exit_code"], r["failure_stage"]), (4, "v2.probe"))
        self.assertEqual([p["stage"] for p in r["processes"]], ["v1.probe", "v2.probe"])

    def test_missing_package(self):
        r = self.run_pair(NEW.with_name("missing.exe"), 2)
        self.assertEqual(r["status"], "launch_failed")
        self.assertFalse(r["processes"])

    def test_deadline(self):
        r = self.run_pair(NEW, 3, "--timeout", "0.0001")
        self.assertEqual(r["status"], "timeout")
        self.assertTrue(r["processes"][-1]["terminated"])


if __name__ == "__main__":
    unittest.main()
