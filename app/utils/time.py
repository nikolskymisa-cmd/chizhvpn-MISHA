from __future__ import annotations
import datetime

def now_utc() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)

def parse_iso(s: str) -> datetime.datetime | None:
    try:
        dt = datetime.datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt
    except Exception:
        return None

def to_epoch_ms(dt: datetime.datetime) -> int:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return int(dt.timestamp() * 1000)
