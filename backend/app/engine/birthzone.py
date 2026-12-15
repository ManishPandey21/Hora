"""The birth place's time zone, used for every calendar date the chart shows.

Moments (dasha boundaries, Varsha Pravesh, …) are kept as exact UTC instants
("…Z"). Whenever one is turned into a calendar date, that is done in the birth
place's zone, so the screen, the PDF and the AI reading all give the same day.

The zone is the place's IANA zone when the request names one and it agrees
with the birth's UTC offset (it can then follow daylight saving for later
dates); otherwise, e.g. when the offset was typed in by hand, it is the fixed
birth offset. The zone in force is context-local, like the display language:
``build_kundali`` and the PDF set it for their own work, and code outside them
gets UTC, as before.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo


class BirthZone:
    def __init__(self, offset_hours: float = 0.0, name: str | None = None):
        self.offset_hours = offset_hours
        self.name = name
        self._zi = ZoneInfo(name) if name else None

    def local(self, dt_utc: datetime) -> datetime:
        """Naive UTC datetime -> naive wall-clock time at the birth place."""
        if self._zi is not None:
            return dt_utc.replace(tzinfo=timezone.utc).astimezone(self._zi).replace(tzinfo=None)
        return dt_utc + timedelta(hours=self.offset_hours)

    def day(self, x: datetime | str) -> str:
        """YYYY-MM-DD at the birth place for a naive UTC datetime or an ISO instant.
        A plain date string (no time part) is already a calendar date and is returned as is."""
        if isinstance(x, str):
            if "T" not in x:
                return x[:10]
            x = datetime.fromisoformat(x.replace("Z", ""))
        return self.local(x).date().isoformat()


def resolve(offset_hours: float, name: str | None, birth_dt_utc: datetime) -> BirthZone:
    """The named zone if it gives the birth's own offset at the birth moment, else the fixed offset."""
    if name:
        try:
            zi = ZoneInfo(name)
        except Exception:  # noqa: BLE001 - an unknown zone falls back to the offset
            zi = None
        if zi is not None:
            off = birth_dt_utc.replace(tzinfo=timezone.utc).astimezone(zi).utcoffset()
            if off is not None and abs(off.total_seconds() / 3600 - offset_hours) < 1 / 60:
                return BirthZone(offset_hours, name)
    return BirthZone(offset_hours)


def from_meta(meta: dict) -> BirthZone:
    """The zone a computed chart used (charts made before this have only the offset)."""
    name = meta.get("timezone")
    try:
        return BirthZone(float(meta.get("tz_offset_hours") or 0.0), name)
    except Exception:  # noqa: BLE001
        return BirthZone(float(meta.get("tz_offset_hours") or 0.0))


_zone: ContextVar[BirthZone] = ContextVar("hora_birth_zone", default=BirthZone())


def current() -> BirthZone:
    return _zone.get()


def day(x: datetime | str) -> str:
    return _zone.get().day(x)


@contextmanager
def use(zone: BirthZone):
    token = _zone.set(zone)
    try:
        yield zone
    finally:
        _zone.reset(token)
