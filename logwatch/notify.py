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
        _post(f"{MAX_BASE}/messages", secrets["MAX_TOKEN"], {"chat_id": c, "text": text})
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
    data = _get_json(f"{MAX_BASE}/chats", token)
    if not data:
        return [], offset
    # Диалоги уже существуют — /updates у соседнего бота на том же токене
    # может съедать сообщения, поэтому chat_id берём из списка чатов.
    ids = [str(ch["chat_id"]) for ch in data.get("chats", []) if ch.get("chat_id") is not None]
    return ids, offset
