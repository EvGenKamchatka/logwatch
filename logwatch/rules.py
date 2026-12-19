from typing import List, Tuple, Optional
from collections import defaultdict

from .logparse import LogEvent

def classify(ev: LogEvent) -> Optional[str]:
    """
    Классифицирует событие журнала по его теме и содержимому сообщения.

    Args:
        ev (LogEvent): Событие журнала для классификации.

    Returns:
        Optional[str]: Строка с классификацией ("critical", "security", "dns", "tunnel") или None для рутинных событий.
    """
    # Правила классификации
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
    """
    Схлопывает одинаковые события в одно с счётчиком количества.

    Args:
        events (List[Tuple[str, LogEvent]]): Список событий для обработки.

    Returns:
        List[Tuple[str, LogEvent, int]]: Список обработанных событий с количеством.
    """
    result = []  # type: List[Tuple[str, LogEvent, int]]
    current_key = None  # type: Optional[Tuple[str, str]]
    count = 0  # type: int
    for kind, event in events:
        key = (kind, event.message)
        if key == current_key:
            count += 1
        else:
            if current_key:
                first_event = next((e for k, e in events if k == current_key[0]), None)
    if first_event:
        result.append((current_key[0], first_event, count))
            current_key = key
            count = 1
    if current_key:
        result.append((current_key[0], events[0][1], count))  # use first event as representative
    return result
    current_key = None  # type: Optional[Tuple[str, str]]
    count = 0  # type: int
    current_key = None  # type: Optional[Tuple[str, str]]
    current_key = None
    count = 0

    for kind, event in events:
        key = (kind, event.message)
        if key == current_key:
            count += 1
        else:
            if current_key:
                first_event = next((e for k, e in events if k == current_key[0]), None)
    if first_event:
        result.append((current_key[0], first_event, count))
            current_key = key
            count = 1
    if current_key:
        first_event = next((e for k, e in events if k == current_key[0]), None)
    if first_event:
        result.append((current_key[0], first_event, count))
    return result

def seen_key(kind: str, ev: LogEvent) -> str:
    """
    Создаёт стабильный хэш для множества отправленного.

    Args:
        kind (str): Тип события.
        ev (LogEvent): Событие журнала.

    Returns:
        str: Строка с хэшем.
    """
    return f"{kind}:{ev.message}"
