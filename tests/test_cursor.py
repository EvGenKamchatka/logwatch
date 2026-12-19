from logwatch.logparse import LogEvent
from logwatch.cursor import new_events

import unittest

class TestCursor(unittest.TestCase):

    def test_first_poll(self):
        # First poll should return no events and set the cursor to the last event
        events = [LogEvent("2023-10-01T12:00:00", ["info"], "Event 1"),
                 LogEvent("2023-10-01T12:01:00", ["warning"], "Event 2")]
        new, cursor = new_events(None, events)
        self.assertEqual(new, [])
        self.assertEqual(cursor, events[-1])

    def test_subsequent_poll(self):
        # Subsequent poll should return new events since the last cursor
        last = LogEvent("2023-10-01T12:01:00", ["warning"], "Event 2")
        events = [LogEvent("2023-10-01T12:00:00", ["info"], "Event 1"),
                 LogEvent("2023-10-01T12:01:00", ["warning"], "Event 2"),
                 LogEvent("2023-10-01T12:02:00", ["error"], "Event 3")]
        new, cursor = new_events(last, events)
        self.assertEqual(new, [events[2]])
        self.assertEqual(cursor, events[-1])

    def test_buffer_reset(self):
        # If buffer resets, should return all events and set cursor to last
        last = LogEvent("2023-10-01T12:01:00", ["warning"], "Event 2")
        events = [LogEvent("2023-10-01T12:00:00", ["info"], "Event 1"),
                 LogEvent("2023-10-01T12:02:00", ["error"], "Event 3")]
        new, cursor = new_events(last, events)
        self.assertEqual(new, events)
        self.assertEqual(cursor, events[-1])

    def test_empty_events(self):
        # Empty events should return no new events and keep the same cursor
        last = LogEvent("2023-10-01T12:01:00", ["warning"], "Event 2")
        new, cursor = new_events(last, [])
        self.assertEqual(new, [])
        self.assertEqual(cursor, last)

if __name__ == '__main__':
    unittest.main()
