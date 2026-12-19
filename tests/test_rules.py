import unittest
from logwatch.logparse import LogEvent
from logwatch.rules import classify, squash, seen_key


def ev(ts, message, topics=None):
    return LogEvent(ts, topics or ["dns", "error"], message)


class TestClassify(unittest.TestCase):
    def test_classify_critical(self):
        self.assertEqual(classify(ev("2026-12-19 12:00:00", "router rebooted by user", ["system", "info"])), "critical")

    def test_classify_security(self):
        e = ev("2026-12-19 12:00:00", "login failure for user admin from 185.220.1.1 via ssh", ["system", "error", "critical"])
        self.assertEqual(classify(e), "security")

    def test_classify_dns(self):
        e = ev("2026-12-19 12:00:00", "DoH server connection error: timeout waiting data")
        self.assertEqual(classify(e), "dns")

    def test_classify_tunnel(self):
        e = ev("2026-12-19 12:00:00", "ovpn-mt-x: disconnected", ["ovpn", "info"])
        self.assertEqual(classify(e), "tunnel")

    def test_classify_routine(self):
        e = ev("2026-12-19 12:00:00", "assigned 10.1.1.5 to client", ["dhcp", "info"])
        self.assertIsNone(classify(e))


class TestSquash(unittest.TestCase):
    def test_single(self):
        events = [("dns", ev("2026-12-19 12:00:00", "m1"))]
        self.assertEqual(squash(events), [("dns", events[0][1], 1)])

    def test_group_count_and_representative(self):
        events = [
            ("dns", ev("2026-12-19 12:00:00", "m1")),
            ("dns", ev("2026-12-19 12:00:01", "m1")),
            ("dns", ev("2026-12-19 12:00:02", "m1")),
        ]
        out = squash(events)
        self.assertEqual(len(out), 1)
        kind, rep, count = out[0]
        self.assertEqual((kind, count), ("dns", 3))
        self.assertEqual(rep.ts, "2026-12-19 12:00:00")

    def test_two_groups_order_and_representatives(self):
        events = [
            ("dns", ev("2026-12-19 12:00:00", "m1")),
            ("dns", ev("2026-12-19 12:00:01", "m1")),
            ("tunnel", ev("2026-12-19 12:00:05", "m2")),
            ("dns", ev("2026-12-19 12:00:09", "m1")),
        ]
        out = squash(events)
        self.assertEqual([(k, r.ts, c) for k, r, c in out], [
            ("dns", "2026-12-19 12:00:00", 2),
            ("tunnel", "2026-12-19 12:00:05", 1),
            ("dns", "2026-12-19 12:00:09", 1),
        ])

    def test_empty(self):
        self.assertEqual(squash([]), [])


class TestSeenKey(unittest.TestCase):
    def test_stable(self):
        e = ev("2026-12-19 12:00:00", "m1")
        self.assertEqual(seen_key("dns", e), seen_key("dns", e))
        self.assertNotEqual(seen_key("dns", e), seen_key("tunnel", e))


if __name__ == "__main__":
    unittest.main()
