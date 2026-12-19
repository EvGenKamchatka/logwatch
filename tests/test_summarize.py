import unittest
import urllib.error
from unittest import mock

from logwatch.logparse import LogEvent
from logwatch.summarize import maybe_llm, render


def ev(message, ts="2026-12-19 12:00:00"):
    return LogEvent(ts, ["system", "info"], message)


class TestRender(unittest.TestCase):
    def test_critical_red(self):
        text = render("mt-x", [("critical", ev("router rebooted"), 1)])
        self.assertTrue(text.startswith("🔴"))
        self.assertIn("mt-x", text)
        self.assertIn("router rebooted", text)

    def test_security_yellow_and_count(self):
        text = render("mt-x", [("security", ev("login failure for user admin"), 3)])
        self.assertTrue(text.startswith("🟡"))
        self.assertIn("×3", text)

    def test_no_items(self):
        self.assertEqual(render("mt-x", []), "")


class TestMaybeLlm(unittest.TestCase):
    def test_empty_url_passthrough(self):
        self.assertEqual(maybe_llm("текст", ""), "текст")

    def test_http_error_passthrough(self):
        with mock.patch("logwatch.summarize.urllib.request.urlopen", side_effect=urllib.error.URLError("down")):
            self.assertEqual(maybe_llm("текст", "http://127.0.0.1:8090/v1"), "текст")

    def test_llm_answer(self):
        m = mock.Mock()
        m.status = 200
        import json
        m.read.return_value = json.dumps({"choices": [{"message": {"content": "сводка"}}]}).encode()
        m.__enter__ = lambda s: s
        m.__exit__ = mock.Mock(return_value=False)
        with mock.patch("logwatch.summarize.urllib.request.urlopen", return_value=m):
            self.assertEqual(maybe_llm("текст", "http://127.0.0.1:8090/v1"), "сводка")


if __name__ == "__main__":
    unittest.main()
