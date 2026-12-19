from typing import List, Tuple, Optional

from .logparse import LogEvent

def classify(ev: LogEvent) -> Optional[str]:
    """Класс события журнала: critical, security, dns, tunnel или None (рутина)."""
    if "rebooted" in ev.message:
        return "critical"
    if "login failure" in ev.message:
        return "security"
    if "DoH" in ev.message and "dns" in ev.topics:
        return "dns"
    if "ovpn" in ev.topics and "disconnected" in ev.message:
        return "tunnel"
    return None

def squash(events: List[Tuple[str, LogEvent]]) -> List[Tuple[str, LogEvent, int]]:
    """Подряд идущие одинаковые (kind, message) схлопываются в (kind, первое событие группы, количество)."""
    result = []  # type: List[Tuple[str, LogEvent, int]]
    current_key = None  # type: Optional[Tuple[str, str]]
    first_event = None  # type: Optional[LogEvent]
    count = 0
    for kind, event in events:
        key = (kind, event.message)
        if key == current_key:
            count += 1
        else:
            if current_key is not None:
                result.append((current_key[0], first_event, count))
            current_key = key
            first_event = event
            count = 1
    if current_key is not None:
        result.append((current_key[0], first_event, count))
    return result

def seen_key(kind: str, ev: LogEvent) -> str:
    """Стабильный ключ события для множества отправленного."""
    return f"{kind}:{ev.message}"
