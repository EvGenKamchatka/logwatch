"""Текст алертов: шаблонный render и необязательная LLM-сводка через gpt2giga."""
import json
import urllib.request

from .logparse import LogEvent

RED_KINDS = {"critical", "down"}
LLM_TIMEOUT_S = 15
LLM_MODEL = "gigachat/gigachat-2-max"
LLM_PROMPT = ("Перепиши список событий роутеров коротким русским резюме для владельца "
              "сети: сохрани числа, имена роутеров и суть, убери шум. Без вступлений.")


def render(profile: str, items: list) -> str:
    """Шаблонный текст алерта: 🔴/🟡 <profile>, затем «kind: message (×N)»."""
    if not items:
        return ""
    marker = "🔴" if any(kind in RED_KINDS for kind, _, _ in items) else "🟡"
    lines = [f"{marker} {profile}"]
    for kind, ev, count in items:
        suffix = f" (×{count})" if count > 1 else ""
        lines.append(f"{kind}: {ev.message}{suffix}")
    return "\n".join(lines)


def maybe_llm(text: str, gigachat_url: str) -> str:
    """Сводка через gpt2giga; пустой url или любой сбой — исходный текст."""
    if not gigachat_url:
        return text
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": LLM_PROMPT},
            {"role": "user", "content": text},
        ],
    }
    req = urllib.request.Request(
        f"{gigachat_url}/chat/completions", data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=LLM_TIMEOUT_S) as resp:
            data = json.loads(resp.read().decode())
        return data["choices"][0]["message"]["content"].strip() or text
    except Exception:
        return text
