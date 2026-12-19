import unittest

from logwatch.logparse import LogEvent
from logwatch.main import run_cycle
from logwatch.state import State


class FakeDeps:
    def __init__(self, statuses, logs):
        self.statuses = statuses  # profile -> status
        self.logs = logs          # profile -> list[str]
        self.sent = []

    def collect_log(self, router, ros_ro, profiles_ini):
        return self.statuses.get(router.profile, "ok"), self.logs.get(router.profile, [])

    def send_all(self, text, secrets, chats):
        self.sent.append(text)
        return {"telegram": True, "max": True}

    def fetch_new_chat_ids(self, channel, token, offset):
        return [], offset

    def maybe_llm(self, text, url):
        return text

    def now(self):
        return self._now

    _now = 1000.0


def router(profile):
    from logwatch.config import Router
    return Router(profile=profile, name=profile.upper(), host="192.0.2.1")


def state():
    import os, tempfile
    return State(os.path.join(tempfile.mkdtemp(), "state.json"))


SECRETS = {"TELEGRAM_TOKEN": "t", "MAX_TOKEN": "m", "GIGACHAT_URL": ""}
CHATS_LINE = "2026-12-19 12:00:00 system,error,critical login failure for user admin from 185.220.1.1 via ssh"


class TestRunCycle(unittest.TestCase):
    def test_new_security_event_sent(self):
        st = state()
        deps = FakeDeps({"mt-x": "ok"}, {"mt-x": ["2026-12-19 11:00:00 system,info boot"]})
        run_cycle([router("mt-x")], st, SECRETS, deps)  # первый опрос — история молчит
        self.assertEqual(deps.sent, [])
        deps.logs["mt-x"].append(CHATS_LINE)
        run_cycle([router("mt-x")], st, SECRETS, deps)
        self.assertEqual(len(deps.sent), 1)
        self.assertIn("login failure", deps.sent[0])

    def test_down_alert_once(self):
        st = state()
        deps = FakeDeps({"mt-x": "unreachable"}, {})
        for _ in range(5):
            run_cycle([router("mt-x")], st, SECRETS, deps)
            deps._now += 60
        down = [t for t in deps.sent if "нет связи" in t]
        self.assertEqual(len(down), 1)
        run_cycle([router("mt-x")], st, SECRETS, deps)  # шестой цикл — без дубля
        self.assertEqual(len([t for t in deps.sent if "нет связи" in t]), 1)

    def test_auth_error_is_not_down(self):
        st = state()
        deps = FakeDeps({"mt-x": "auth_error"}, {})
        for _ in range(6):
            run_cycle([router("mt-x")], st, SECRETS, deps)
            deps._now += 60
        self.assertFalse(any("нет связи" in t for t in deps.sent))
        self.assertTrue(any("учётк" in t for t in deps.sent))

    def test_no_new_lines_no_sends(self):
        st = state()
        deps = FakeDeps({"mt-x": "ok"}, {"mt-x": ["2026-12-19 11:00:00 system,info boot"]})
        run_cycle([router("mt-x")], st, SECRETS, deps)
        run_cycle([router("mt-x")], st, SECRETS, deps)
        self.assertEqual(deps.sent, [])

    def test_same_event_resent_within_window_only_once(self):
        st = state()
        deps = FakeDeps({"mt-x": "ok"}, {"mt-x": ["2026-12-19 11:00:00 system,info boot"]})
        run_cycle([router("mt-x")], st, SECRETS, deps)
        deps.logs["mt-x"] = deps.logs["mt-x"] + [CHATS_LINE]
        run_cycle([router("mt-x")], st, SECRETS, deps)
        # тот же текст журнала пришёл повторно (роутер отдал то же окно)
        run_cycle([router("mt-x")], st, SECRETS, deps)
        self.assertEqual(len(deps.sent), 1)


if __name__ == "__main__":
    unittest.main()


class TestPendingResend(unittest.TestCase):
    def test_resend_does_not_duplicate(self):
        st = state()
        st.add_chat_id("telegram", "111")
        st.record_alert("critical", "mt-x", "текст", sent_ok=False)
        deps = FakeDeps({"mt-x": "ok"}, {"mt-x": []})
        run_cycle([router("mt-x")], st, SECRETS, deps)
        self.assertEqual(len(st._data["alerts"]), 1)  # пересылка не плодит записей
        self.assertEqual(st.pending_alerts(), [])
        self.assertEqual(deps.sent, ["текст"])

    def test_no_chats_no_resend(self):
        st = state()
        st.record_alert("critical", "mt-x", "текст", sent_ok=False)
        deps = FakeDeps({"mt-x": "ok"}, {"mt-x": []})
        run_cycle([router("mt-x")], st, SECRETS, deps)
        self.assertEqual(deps.sent, [])  # без получателей не дёргаем API
        self.assertEqual(len(st.pending_alerts()), 1)
