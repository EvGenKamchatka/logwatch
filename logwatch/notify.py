"""Отправка алертов в Telegram и MAX, захват chat_id через long polling."""
import json
import urllib.request

HTTP_TIMEOUT_S = 10
MAX_BASE = "https://platform-api2.max.ru"
TELEGRAM_BASE = "https://api.telegram.org"


def _post(url: str, token: str, payload: dict) -> bool:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Authorization": token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_S) as resp:
            return 200 <= resp.status < 300
    except Exception:
        return False


def _get_json(url: str, token: str) -> dict | None:
    req = urllib.request.Request(url, headers={"Authorization": token})
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_S) as resp:
            return json.loads(resp.read().decode())
    except Exception:
        return None


def send_all(text: str, secrets: dict, chats: dict) -> dict:
    """Один текст в оба канала; канал без получателей или с ошибкой → False."""
    result = {}
    tg_chats = chats.get("telegram", [])
    result["telegram"] = bool(tg_chats) and all(
        _post(f"{TELEGRAM_BASE}/bot{secrets['TELEGRAM_TOKEN']}/sendMessage",
              secrets["TELEGRAM_TOKEN"], {"chat_id": c, "text": text})
        for c in tg_chats)
    max_chats = chats.get("max", [])
    result["max"] = bool(max_chats) and all(
        _post(f"{MAX_BASE}/messages?chat_id={c}", secrets["MAX_TOKEN"], {"text": text})
        for c in max_chats)
    return result


def fetch_new_chat_ids(channel: str, token: str, offset: int) -> tuple:
    """(новые chat_id, новый offset); при ошибке — ([], прежний offset)."""
    if channel == "telegram":
        data = _get_json(f"{TELEGRAM_BASE}/bot{token}/getUpdates?offset={offset}", token)
        if not data:
            return [], offset
        ids, new_offset = [], offset
        for upd in data.get("result", []):
            chat = upd.get("message", {}).get("chat", {})
            if "id" in chat:
                ids.append(str(chat["id"]))
            new_offset = max(new_offset, int(upd.get("update_id", 0)) + 1)
        return ids, new_offset
    data = _get_json(f"{MAX_BASE}/updates?limit=100&timeout=0" + (f"&marker={offset}" if offset else ""), token)
    if not data:
        return [], offset
    ids = []
    for upd in data.get("updates", []):
        msg = upd
        if not ("sender" in msg and "recipient" in msg):
            for v in upd.values():
                if isinstance(v, dict) and "sender" in v and "recipient" in v:
                    msg = v
                    break
        chat_id = (msg.get("recipient") or {}).get("chat_id") or upd.get("chat_id")
        if chat_id is not None:
            ids.append(str(chat_id))
    new_offset = data.get("marker", offset)
    return ids, new_offset
