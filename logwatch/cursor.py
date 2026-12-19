from .logparse import LogEvent

def new_events(last: LogEvent | None, lines: list[LogEvent]) -> tuple[list[LogEvent], LogEvent | None]:
    if not lines:
        return [], last

    if last is None:
        return [], lines[-1]

    # Find the last event in the current buffer
    for i in range(len(lines)-1, -1, -1):
        if (lines[i].ts, lines[i].message) == (last.ts, last.message):
            # Return events after the last known event
            return lines[i+1:], lines[-1]

    # If last event not found, buffer reset — return all events
    return lines, lines[-1]
