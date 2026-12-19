from dataclasses import dataclass
from typing import Optional

import re

@dataclass
class LogEvent:
    ts: str
    topics: list[str]
    message: str

def parse_line(raw: str) -> Optional[LogEvent]:
    # RouterOS печатает строки журнала с ведущим пробелом — снимаем его
    pattern = r'^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s+(\S+)\s+(.*)$'
    match = re.match(pattern, raw.strip())
    if match:
        timestamp, topics_str, message = match.groups()
        topics = topics_str.split(',')
        return LogEvent(ts=timestamp, topics=topics, message=message)
    return None