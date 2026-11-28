"""Process-local, bounded history for frontend errors."""
from datetime import datetime, timezone
from threading import Lock


MAX_ERRORS = 10
_lock = Lock()
_entries = []
_next_id = 1


def reset_error_history():
    """Reset the history, primarily for process isolation and tests."""
    global _entries, _next_id
    with _lock:
        _entries = []
        _next_id = 1


def add_error(message):
    """Add text to the newest-first bounded history."""
    global _next_id
    text = str(message)
    with _lock:
        entry = {
            "id": _next_id,
            "message": text,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "acknowledged": False,
        }
        _next_id += 1
        _entries.insert(0, entry)
        del _entries[MAX_ERRORS:]
        return dict(entry)


def get_errors():
    """Return a snapshot of newest-first history entries."""
    with _lock:
        return [dict(entry) for entry in _entries]


def acknowledge_error(entry_id):
    """Mark an entry acknowledged while retaining it."""
    with _lock:
        for entry in _entries:
            if entry["id"] == int(entry_id):
                entry["acknowledged"] = True
                return dict(entry)
    return None


def clear_error(entry_id):
    """Remove one entry from the history."""
    with _lock:
        for index, entry in enumerate(_entries):
            if entry["id"] == int(entry_id):
                removed = _entries.pop(index)
                return dict(removed)
    return None
