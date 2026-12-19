from dataclasses import dataclass
from typing import Optional

import re

@dataclass
class LogEvent:
    ts: str
    topics: list[str]
    message: str

def parse_line(raw: str) -> Optional[LogEvent]:
    # Regular expression to match the log line format
    pattern = r'^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s+(\S+)\s+(.*)$'
    match = re.match(pattern, raw)
    if match:
        timestamp, topics_str, message = match.groups()
        topics = topics_str.split(',')
        return LogEvent(ts=timestamp, topics=topics, message=message)
    return None