import unittest
from logwatch.logparse import LogEvent
from logwatch.rules import classify, squash

class TestClassify(unittest.TestCase):
    def test_classify_critical(self):
        event = LogEvent("2023-10-01T12:00:00", ["system", "info", "account"], "user rebooted the system")
        self.assertEqual(classify(event), "critical")

    def test_classify_security(self):
        event = LogEvent("2023-10-01T12:00:00", ["system", "error", "critical"], "login failure for user admin from 185.220.1.1 via ssh")
        self.assertEqual(classify(event), "security")

    def test_classify_dns(self):
        event = LogEvent("2023-10-01T12:00:00", ["dns", "error"], "DoH server connection error: timeout waiting data")
        self.assertEqual(classify(event), "dns")

    def test_classify_tunnel(self):
        event = LogEvent("2023-10-01T12:00:00", ["ovpn", "info"], "ovpn-mt-x: disconnected")
        self.assertEqual(classify(event), "tunnel")

    def test_classify_routine(self):
        event = LogEvent("2023-10-01T12:00:00", ["dhcp", "info"], "assigned 10.1.1.5 to client")
        self.assertIsNone(classify(event))

class TestSquash(unittest.TestCase):
    def test_squash_single(self):
        events = [("dns", LogEvent("2023-10-01T12:00:00", ["dns", "error"], "DoH server connection error: timeout waiting data"))]
        self.assertEqual(squash(events), [("dns", events[0][1], 1)])

    def test_squash_multiple(self):
        events = [
            ("dns", LogEvent("2023-10-01T12:00:00", ["dns", "error"], "DoH server connection error: timeout waiting data")),
            ("dns", LogEvent("2023-10-01T12:00:01", ["dns", "error"], "DoH server connection error: timeout waiting data")),
            ("dns", LogEvent("2023-10-01T12:00:02", ["dns", "error"], "DoH server connection error: timeout waiting data")),
        ]
        self.assertEqual(squash(events), [("dns", events[0][1], 3)])

    def test_squash_different_times(self):
        events = [
            ("dns", LogEvent("2023-10-01T12:00:00", ["dns", "error"], "DoH server connection error: timeout waiting data")),
            ("dns", LogEvent("2023-10-01T12:00:01", ["dns", "error"], "DoH server connection error: timeout waiting data")),
        ]
        self.assertEqual(squash(events), [("dns", events[0][1], 2)])
    def test_squash_single(self):
        events = [("dns", LogEvent("2023-10-01T12:00:00", ["dns", "error"], "DoH server connection error: timeout waiting data"))]
        self.assertEqual(squash(events), [("dns", events[0][1], 1)])

    def test_squash_multiple(self):
        events = [
            ("dns", LogEvent("2023-10-01T12:00:00", ["dns", "error"], "DoH server connection error: timeout waiting data")),
            ("dns", LogEvent("2023-10-01T12:00:01", ["dns", "error"], "DoH server connection error: timeout waiting data")),
            ("dns", LogEvent("2023-10-01T12:00:02", ["dns", "error"], "DoH server connection error: timeout waiting data")),
        ]
        self.assertEqual(squash(events), [("dns", events[0][1], 3)])

    def test_squash_different_times(self):
        events = [
            ("dns", LogEvent("2023-10-01T12:00:00", ["dns", "error"], "DoH server connection error: timeout waiting data")),
            ("dns", LogEvent("2023-10-01T12:00:01", ["dns", "error"], "DoH server connection error: timeout waiting data")),
        ]
        self.assertEqual(squash(events), [("dns", events[0][1], 2)])
    def test_squash_single(self):
        events = [("dns", LogEvent("2023-10-01T12:00:00", ["dns", "error"], "DoH server connection error: timeout waiting data"))]
        self.assertEqual(squash(events), [("dns", events[0][1], 1)])

    def test_squash_multiple(self):
        events = [
            ("dns", LogEvent("2023-10-01T12:00:00", ["dns", "error"], "DoH server connection error: timeout waiting data")),
            ("dns", LogEvent("2023-10-01T12:00:01", ["dns", "error"], "DoH server connection error: timeout waiting data")),
            ("dns", LogEvent("2023-10-01T12:00:02", ["dns", "error"], "DoH server connection error: timeout waiting data")),
        ]
        self.assertEqual(squash(events), [("dns", events[0][1], 3)])

    def test_squash_different_times(self):
        events = [
            ("dns", LogEvent("2023-10-01T12:00:00", ["dns", "error"], "DoH server connection error: timeout waiting data")),
            ("dns", LogEvent("2023-10-01T12:00:01", ["dns", "error"], "DoH server connection error: timeout waiting data")),
        ]
        self.assertEqual(squash(events), [("dns", events[0][1], 2)])
    def test_squash_single(self):
        events = [("dns", LogEvent("2023-10-01T12:00:00", ["dns", "error"], "DoH server connection error: timeout waiting data"))]
        self.assertEqual(squash(events), [("dns", events[0][1], 1)])

    def test_squash_multiple(self):
        events = [
            ("dns", LogEvent("2023-10-01T12:00:00", ["dns", "error"], "DoH server connection error: timeout waiting data")),
            ("dns", LogEvent("2023-10-01T12:00:01", ["dns", "error"], "DoH server connection error: timeout waiting data")),
            ("dns", LogEvent("2023-10-01T12:00:02", ["dns", "error"], "DoH server connection error: timeout waiting data")),
        ]
        self.assertEqual(squash(events), [("dns", events[0][1], 3)])

if __name__ == "__main__":
    unittest.main()
