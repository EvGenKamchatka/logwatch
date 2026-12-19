import subprocess
import unittest
from unittest import mock

from logwatch.collect import Runner, collect_log
from logwatch.config import Router

R = Router(profile="mt-x", name="MT-X", host="192.0.2.1")


def fake_run(rc=0, stdout="", stderr=""):
    def _run(*a, **kw):
        return subprocess.CompletedProcess(a[0], rc, stdout, stderr)
    return _run


class TestCollectLog(unittest.TestCase):
    def test_ok_returns_lines(self):
        with mock.patch("logwatch.collect.subprocess.run", fake_run(stdout="l1\nl2\n")):
            status, lines = collect_log(R, "ros-ro", "profiles.ini")
        self.assertEqual(status, "ok")
        self.assertEqual(lines, ["l1", "l2"])

    def test_permission_denied_is_auth_error(self):
        with mock.patch("logwatch.collect.subprocess.run", fake_run(rc=255, stderr="Permission denied (publickey,password).")):
            status, lines = collect_log(R, "ros-ro", "profiles.ini")
        self.assertEqual(status, "auth_error")
        self.assertEqual(lines, [])

    def test_timeout_is_unreachable(self):
        with mock.patch("logwatch.collect.subprocess.run", side_effect=subprocess.TimeoutExpired("ssh", 30)):
            status, lines = collect_log(R, "ros-ro", "profiles.ini")
        self.assertEqual(status, "unreachable")
        self.assertEqual(lines, [])

    def test_rc_nonzero_is_unreachable(self):
        with mock.patch("logwatch.collect.subprocess.run", fake_run(rc=1, stderr="boom")):
            status, _ = collect_log(R, "ros-ro", "profiles.ini")
        self.assertEqual(status, "unreachable")

    def test_output_capped_at_500_lines(self):
        big = "\n".join(f"line{i}" for i in range(1000))
        with mock.patch("logwatch.collect.subprocess.run", fake_run(stdout=big)):
            status, lines = collect_log(R, "ros-ro", "profiles.ini")
        self.assertEqual(len(lines), 500)
        self.assertEqual(lines[-1], "line999")


class TestRunner(unittest.TestCase):
    def test_five_fails_then_down_once(self):
        r = Runner()
        for i in range(4):
            self.assertIsNone(r.note("mt-x", "unreachable", 100.0 + i * 60))
        self.assertEqual(r.note("mt-x", "unreachable", 400.0), "down")
        self.assertIsNone(r.note("mt-x", "unreachable", 460.0))

    def test_recovery_reports_duration(self):
        r = Runner()
        for i in range(5):
            r.note("mt-x", "unreachable", i * 60.0)
        self.assertEqual(r.note("mt-x", "ok", 600.0), "up:360")

    def test_auth_error_is_not_down(self):
        r = Runner()
        for i in range(6):
            self.assertIsNone(r.note("mt-x", "auth_error", i * 60.0))

    def test_flap_below_threshold_is_silent(self):
        r = Runner()
        self.assertIsNone(r.note("mt-x", "unreachable", 0.0))
        self.assertIsNone(r.note("mt-x", "unreachable", 60.0))
        self.assertIsNone(r.note("mt-x", "ok", 120.0))
        self.assertIsNone(r.note("mt-x", "unreachable", 180.0))


if __name__ == "__main__":
    unittest.main()
