"""Pydantic request/response schemas for the Kundali API."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from pydantic import BaseModel, Field, field_validator

from .engine import constants as C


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

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    place_label: str = Field(default="", max_length=240)

    ayanamsa: str = Field(default="lahiri")
    node_type: str = Field(default="true")  # "true" | "mean"
    vargas: list[str] = Field(default_factory=lambda: ["D1", "D2", "D9", "D10"])
    chart_style: str = Field(default="north")  # UI hint only

    # Optional reference instant for dasha "active" marking (defaults: now UTC).
    asof: Optional[datetime] = None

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
        bad = [x for x in v if x not in ("D1", "D2", "D9", "D10")]
        if bad:
            raise ValueError(f"unsupported vargas: {bad}")
        return v or ["D1", "D2", "D9", "D10"]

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
