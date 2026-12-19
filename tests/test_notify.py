import json
import unittest
import urllib.error
from unittest import mock

from logwatch.notify import fetch_new_chat_ids, send_all

SECRETS = {"TELEGRAM_TOKEN": "tt", "MAX_TOKEN": "mt"}
CHATS = {"telegram": ["111"], "max": ["222"]}


def ok_response(payload):
    m = mock.Mock()
    m.status = 200
    m.read.return_value = json.dumps(payload).encode()
    m.__enter__ = lambda s: s
    m.__exit__ = mock.Mock(return_value=False)
    return m


class TestSendAll(unittest.TestCase):
    def test_both_ok(self):
        with mock.patch("logwatch.notify.urllib.request.urlopen", return_value=ok_response({"ok": True})):
            self.assertEqual(send_all("текст", SECRETS, CHATS), {"telegram": True, "max": True})

    def test_max_fails_telegram_lives(self):
        def side(url, **kw):
            if "platform-api2.max.ru" in url.full_url:
                raise urllib.error.URLError("down")
            return ok_response({"ok": True})
        with mock.patch("logwatch.notify.urllib.request.urlopen", side_effect=side):
            self.assertEqual(send_all("текст", SECRETS, CHATS), {"telegram": True, "max": False})

    def test_both_down_no_exception(self):
        with mock.patch("logwatch.notify.urllib.request.urlopen", side_effect=urllib.error.URLError("down")):
            self.assertEqual(send_all("текст", SECRETS, CHATS), {"telegram": False, "max": False})

    def test_no_chats_nothing_sent(self):
        with mock.patch("logwatch.notify.urllib.request.urlopen", return_value=ok_response({"ok": True})) as u:
            self.assertEqual(send_all("текст", SECRETS, {}), {"telegram": False, "max": False})
            u.assert_not_called()


class TestFetchChatIds(unittest.TestCase):
    def test_telegram_two_chats_and_offset(self):
        payload = {"result": [
            {"update_id": 41, "message": {"chat": {"id": 111}}},
            {"update_id": 42, "message": {"chat": {"id": 222}}},
        ]}
        with mock.patch("logwatch.notify.urllib.request.urlopen", return_value=ok_response(payload)):
            ids, offset = fetch_new_chat_ids("telegram", "tt", 0)
        self.assertEqual(sorted(ids), ["111", "222"])
        self.assertEqual(offset, 43)

    def test_max_chat_ids(self):
        payload = {"updates": [
            {"update_type": "message_created",
             "message": {"sender": {"user_id": 1}, "recipient": {"chat_id": 555}, "body": {"text": "привет"}}},
            {"update_type": "bot_started", "chat_id": 777},
        ], "marker": 42}
        with mock.patch("logwatch.notify.urllib.request.urlopen", return_value=ok_response(payload)):
            ids, offset = fetch_new_chat_ids("max", "mt", 0)
        self.assertEqual(sorted(ids), ["555", "777"])
        self.assertEqual(offset, 42)

    def test_error_keeps_offset(self):
        with mock.patch("logwatch.notify.urllib.request.urlopen", side_effect=urllib.error.URLError("x")):
            ids, offset = fetch_new_chat_ids("telegram", "tt", 9)
        self.assertEqual((ids, offset), ([], 9))


if __name__ == "__main__":
    unittest.main()
