"""Pydantic request/response schemas for the Kundali API."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal, Optional

from pydantic import ConfigDict, BaseModel, Field, field_validator, model_validator

from .engine import constants as C
from .i18n import LANGS


class KundaliRequest(BaseModel):
    name: str = Field(default="", max_length=120)

    # Local civil birth date and time, plus the UTC offset in effect then.
    # The frontend resolves the historical offset (incl. DST) from the place.
    year: int = Field(ge=1, le=3000)
    month: int = Field(ge=1, le=12)
    day: int = Field(ge=1, le=31)
    hour: int = Field(ge=0, le=23)
    minute: int = Field(ge=0, le=59)
    second: int = Field(default=0, ge=0, le=59)

    tz_offset_hours: float = Field(
        description="UTC offset in hours for the birth place/time, e.g. 5.5 for IST."
    )
    # IANA zone of the birth place (e.g. "Asia/Kolkata"). Calendar dates are given in it
    # when it agrees with tz_offset_hours at birth; otherwise the fixed offset is used.
    timezone: Optional[str] = Field(default=None, max_length=64)

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    place_label: str = Field(default="", max_length=240)

    ayanamsa: str = Field(default="lahiri")
    node_type: str = Field(default="true")  # "true" | "mean"
    vargas: list[str] = Field(
        default_factory=lambda: ["D1", "D2", "D4", "D7", "D9", "D10", "D24"]
    )
    chart_style: str = Field(default="north")  # UI hint only

    # Optional reference instant for dasha "active" marking (defaults: now UTC).
    asof: Optional[datetime] = None

    # Display language for engine-built sentences (identifiers stay English).
    lang: str = Field(default="en")

    @field_validator("lang")
    @classmethod
    def _valid_lang(cls, v: str) -> str:
        if v not in LANGS:
            raise ValueError(f"lang must be one of {', '.join(LANGS)}")
        return v

    @field_validator("ayanamsa")
    @classmethod
    def _valid_ayanamsa(cls, v: str) -> str:
        if v not in C.AYANAMSA_MODES:
            raise ValueError(f"unknown ayanamsa '{v}'")
        return v

    @field_validator("node_type")
    @classmethod
    def _valid_node(cls, v: str) -> str:
        if v not in ("true", "mean"):
            raise ValueError("node_type must be 'true' or 'mean'")
        return v

    @field_validator("vargas")
    @classmethod
    def _valid_vargas(cls, v: list[str]) -> list[str]:
        supported = ("D1", "D2", "D4", "D7", "D9", "D10", "D24")
        bad = [x for x in v if x not in supported]
        if bad:
            raise ValueError(f"unsupported vargas: {bad}")
        return v or list(supported)

    def birth_datetime_utc(self) -> datetime:
        local = datetime(
            self.year, self.month, self.day,
            self.hour, self.minute, self.second,
        )
        return local - timedelta(hours=self.tz_offset_hours)

    def asof_utc(self) -> Optional[datetime]:
        if self.asof is None:
            return None
        a = self.asof
        if a.tzinfo is not None:
            a = a.astimezone(timezone.utc).replace(tzinfo=None)
        return a


EVENT_TYPES = (
    "Marriage", "Job Change", "Promotion", "Birth of Child",
    "Property Purchase", "Relocation", "Custom",
)


class LifeEvent(BaseModel):
    type: str = Field(description="One of EVENT_TYPES or a custom label.")
    date: str = Field(description="Event date, YYYY-MM-DD.")
    note: str = Field(default="", max_length=200)

    @field_validator("date")
    @classmethod
    def _valid_date(cls, v: str) -> str:
        datetime.strptime(v, "%Y-%m-%d")  # raises if malformed
        return v

    def date_utc_noon(self) -> datetime:
        d = datetime.strptime(self.date, "%Y-%m-%d")
        return d.replace(hour=12)  # noon avoids day-boundary ambiguity


class RectifyRequest(KundaliRequest):
    """Base birth data (inherited) + the rectification window and life events."""
    window_minutes: int = Field(default=30, ge=1, le=240)
    step_minutes: int = Field(default=2, ge=1, le=15)
    events: list[LifeEvent] = Field(min_length=1, max_length=8)
    max_candidates: int = Field(default=12, ge=2, le=30)


class ExportRequest(BaseModel):
    """A fully-computed Kundali (as returned by /api/kundali) plus options.

    The chart math is NOT recomputed here; the engine-produced JSON is rendered.
    Optional AI-authored sections (predictions_markdown, remedies_markdown) may be
    supplied by the frontend after its LLM calls; otherwise the rule-based layers
    already present in the kundali are used.
    """
    kundali: dict
    chart_style: str = Field(default="north")
    rectified: bool = Field(default=False)
    predictions_markdown: Optional[str] = None
    remedies_markdown: Optional[str] = None
    varshaphal_markdown: Optional[str] = None
    # Which optional report sections to include (ids from report.SECTION_IDS);
    # None means all of them.
    sections: Optional[list[str]] = None

    @field_validator("sections")
    @classmethod
    def _known_sections(cls, v: Optional[list[str]]) -> Optional[list[str]]:
        from .report import ALL_SECTIONS
        if v is not None:
            bad = [x for x in v if x not in ALL_SECTIONS]
            if bad:
                raise ValueError(f"unknown report sections: {bad}")
        return v


class MatchRequest(BaseModel):
    """Two birth records for Kundali matching; ``lang`` sets the display language."""
    bride: KundaliRequest
    groom: KundaliRequest
    lang: str = Field(default="en")

    @field_validator("lang")
    @classmethod
    def _valid_lang(cls, v: str) -> str:
        if v not in LANGS:
            raise ValueError(f"lang must be one of {', '.join(LANGS)}")
        return v


class MatchExportRequest(BaseModel):
    """A computed match (as returned by /api/match) to render as a PDF."""
    match: dict


def _iso_date(v: str) -> str:
    from datetime import date as _d
    if not isinstance(v, str) or len(v) != 10:
        raise ValueError("date must be YYYY-MM-DD")
    d = _d.fromisoformat(v)        # raises on an impossible date
    if not 1800 <= d.year <= 2399:
        raise ValueError("year must be between 1800 and 2399")
    return v


class _PlaceDay(BaseModel):
    latitude: float = Field(ge=-65, le=65)     # polar day/night starts near 65.7° with refraction
    longitude: float = Field(ge=-180, le=180)
    tz_offset_hours: float = Field(ge=-14, le=14)
    place_label: str = Field(default="", max_length=240)
    ayanamsa: str = Field(default="lahiri")
    lang: str = Field(default="en")

    @field_validator("lang")
    @classmethod
    def _valid_lang(cls, v: str) -> str:
        if v not in LANGS:
            raise ValueError(f"lang must be one of {', '.join(LANGS)}")
        return v

    @field_validator("ayanamsa")
    @classmethod
    def _valid_ayanamsa(cls, v: str) -> str:
        if v not in C.AYANAMSA_MODES:
            raise ValueError("unknown ayanamsa")
        return v


class KpRulingRequest(BaseModel):
    """KP Ruling Planets for now at a place: coordinates only, no birth data."""
    model_config = ConfigDict(extra="forbid")
    latitude: float = Field(ge=-66, le=66)      # Placidus Ascendant is undefined nearer the poles
    longitude: float = Field(ge=-180, le=180)
    ayanamsa: str = Field(default="lahiri")     # the mode to restore afterwards
    node_type: Literal["true", "mean"] = "true"

    @field_validator("ayanamsa")
    @classmethod
    def _valid_ayanamsa(cls, v: str) -> str:
        if v not in C.AYANAMSA_MODES:
            raise ValueError("unknown ayanamsa")
        return v


class PanchangRequest(_PlaceDay):
    """One civil date at a place (no personal data)."""
    date: str

    @field_validator("date")
    @classmethod
    def _date(cls, v: str) -> str:
        return _iso_date(v)


class MuhurtaRequest(_PlaceDay):
    """Activity search; only the natal Moon's nakshatra and sign index are accepted."""
    activity: str
    start_date: str
    days: int = Field(default=30, ge=1, le=90)
    direction: Optional[str] = None
    natal_nakshatra_index: Optional[int] = Field(default=None, ge=0, le=26)
    natal_moon_sign_index: Optional[int] = Field(default=None, ge=0, le=11)
    # IANA zone of the place: each searched day then gets its own (DST-aware) offset.
    timezone: Optional[str] = Field(default=None, max_length=64)

    @field_validator("timezone")
    @classmethod
    def _tz(cls, v):
        if v is None or v == "":
            return None
        from zoneinfo import ZoneInfo
        try:
            ZoneInfo(v)
        except Exception:  # noqa: BLE001 - any lookup failure means an unknown zone
            raise ValueError("unknown time zone") from None
        return v

    @field_validator("start_date")
    @classmethod
    def _start(cls, v: str) -> str:
        return _iso_date(v)

    @field_validator("activity")
    @classmethod
    def _activity(cls, v: str) -> str:
        from .engine.muhurta import ACTIVITIES
        if v not in ACTIVITIES:
            raise ValueError("unknown activity")
        return v

    @field_validator("direction")
    @classmethod
    def _direction(cls, v):
        if v is not None and v not in ("east", "west", "north", "south"):
            raise ValueError("direction must be east, west, north or south")
        return v

    @model_validator(mode="after")
    def _range_and_direction(self):
        from datetime import date as _d, timedelta
        if (_d.fromisoformat(self.start_date) + timedelta(days=self.days)).year > 2399:
            raise ValueError("the search must end before the year 2400")
        if self.direction is not None and self.activity != "travel":
            raise ValueError("direction applies to travel only")
        return self

    @model_validator(mode="after")
    def _natal_pair(self):
        if (self.natal_nakshatra_index is None) != (self.natal_moon_sign_index is None):
            raise ValueError("give both natal_nakshatra_index and natal_moon_sign_index, or neither")
        return self


class PanchangExportRequest(BaseModel):
    panchang: dict


class PrashnaRequest(_PlaceDay):
    """A horary chart: the moment (UTC, default now) and place only. The question text is
    never sent to the engine, so unknown fields (e.g. a question) are refused."""
    model_config = ConfigDict(extra="forbid")
    at_utc: Optional[str] = Field(default=None, max_length=20)

    @field_validator("at_utc")
    @classmethod
    def _at(cls, v):
        if v is None:
            return None
        import re
        from datetime import datetime as _dt
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?Z", v):
            raise ValueError("at_utc must be UTC ISO time, e.g. 2026-12-14T06:30:00Z")
        t = _dt.fromisoformat(v[:-1])
        if not 1800 <= t.year <= 2399:
            raise ValueError("year must be between 1800 and 2399")
        return v
