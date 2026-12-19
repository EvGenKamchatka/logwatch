"""Состояние logwatch в одном JSON-файле с атомарной перезаписью."""
import json
import os
import time

from .logparse import LogEvent

SEEN_WINDOW_S = 600


class State:
    """Курсоры журналов, счётчики неудач, получатели, отправленное, алерты."""

    def __init__(self, path: str):
        self.path = path
        self._data = {"cursors": {}, "fails": {}, "chats": {}, "seen": {}, "alerts": []}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self._data.update(json.load(f))

    def save(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False)
        os.replace(tmp, self.path)

    def get_cursor(self, profile: str):
        cur = self._data["cursors"].get(profile)
        if cur is None:
            return None
        return LogEvent(cur["ts"], cur["topics"], cur["message"])

    def set_cursor(self, profile: str, ev: LogEvent):
        self._data["cursors"][profile] = {"ts": ev.ts, "topics": ev.topics, "message": ev.message}

    def get_fails(self, profile: str) -> int:
        return self._data["fails"].get(profile, 0)

    def set_fails(self, profile: str, n: int):
        self._data["fails"][profile] = n

    def get_chat_ids(self) -> dict:
        return {k: list(v) for k, v in self._data["chats"].items()}

    def add_chat_id(self, channel: str, chat_id: str):
        chats = self._data["chats"].setdefault(channel, [])
        if chat_id not in chats:
            chats.append(chat_id)

    def was_sent(self, key: str, now: float) -> bool:
        sent_at = self._data["seen"].get(key)
        return sent_at is not None and now - sent_at < SEEN_WINDOW_S

    def mark_sent(self, key: str, now: float):
        self._data["seen"][key] = now

    def record_alert(self, kind: str, profile: str, text: str, sent_ok: bool):
        self._data["alerts"].append({
            "ts": time.time(), "kind": kind, "profile": profile,
            "text": text, "sent_ok": sent_ok, "resent": False,
        })

    def pending_alerts(self) -> list:
        return [a for a in self._data["alerts"] if not a["sent_ok"] and not a["resent"]]

    def mark_resent(self, alert: dict):
        alert["resent"] = True
