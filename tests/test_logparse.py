from unittest import TestCase
from logwatch.logparse import parse_line, LogEvent

class TestLogParse(TestCase):
    def test_parse_account_line(self):
        ev = parse_line("2026-12-19 05:07:08 ovpn,info,account mt-example logged in, 192.0.2.18 from 198.51.100.23")
        self.assertEqual(ev.ts, "2026-12-19 05:07:08")
        self.assertEqual(ev.topics, ["ovpn", "info", "account"])
        self.assertTrue(ev.message.startswith("mt-example logged in"))

    def test_garbage_returns_none(self):
        self.assertIsNone(parse_line(""))
        self.assertIsNone(parse_line("not a log line"))

if __name__ == "__main__":
        unittest.main()

class TestLeadingSpace(TestCase):
    def test_routeros_leading_space(self):
        from logwatch.logparse import parse_line
        ev = parse_line(" 2026-12-19 05:07:08 ovpn,info connected")
        self.assertIsNotNone(ev)
        self.assertEqual(ev.ts, "2026-12-19 05:07:08")
