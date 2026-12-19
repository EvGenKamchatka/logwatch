import unittest

from logwatch.logparse import LogEvent
from logwatch.state import State


def ev(ts="2026-12-19 12:00:00", message="m1"):
    return LogEvent(ts, ["system", "info"], message)


class TestState(unittest.TestCase):
    def setUp(self):
        import tempfile, os
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "state.json")

    def test_cursor_roundtrip(self):
        s = State(self.path)
        s.set_cursor("mt-x", ev())
        s.save()
        s2 = State(self.path)
        got = s2.get_cursor("mt-x")
        self.assertIsNotNone(got)
        self.assertEqual((got.ts, got.message), ("2026-12-19 12:00:00", "m1"))
        self.assertIsNone(s2.get_cursor("mt-other"))

    def test_chat_ids_roundtrip(self):
        s = State(self.path)
        s.add_chat_id("telegram", "123")
        s.add_chat_id("max", "456")
        s.add_chat_id("telegram", "123")  # дубль не добавляется
        s.save()
        s2 = State(self.path)
        self.assertEqual(s2.get_chat_ids(), {"telegram": ["123"], "max": ["456"]})

    def test_seen_window(self):
        s = State(self.path)
        self.assertFalse(s.was_sent("k1", now=1000.0))
        s.mark_sent("k1", now=1000.0)
        self.assertTrue(s.was_sent("k1", now=1500.0))
        self.assertFalse(s.was_sent("k1", now=1700.0))  # окно 600 с истекло

    def test_pending_alerts(self):
        s = State(self.path)
        s.record_alert("security", "mt-x", "текст", sent_ok=False)
        s.record_alert("dns", "mt-y", "текст2", sent_ok=True)
        pending = s.pending_alerts()
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0]["profile"], "mt-x")
        s.mark_resent(pending[0])
        self.assertEqual(s.pending_alerts(), [])

    def test_missing_file_is_empty_state(self):
        s = State(self.path + ".absent")
        self.assertIsNone(s.get_cursor("mt-x"))
        self.assertEqual(s.get_chat_ids(), {})


if __name__ == "__main__":
    unittest.main()
