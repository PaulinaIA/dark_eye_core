from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

@dataclass(slots=True)
class AbuseIPDBRecord:
    ip_address: str
    country_code: str | None
    abuse_confidence: int | None
    last_reported_at: datetime | None
    raw: dict[str, Any] = field(default_factory=dict)

@dataclass(slots=True)
class URLHausRecord:
    url_id: int
    url: str
    url_status: str | None
    host: str | None
    date_added: datetime | None
    threat: str | None
    urlhaus_reference: str | None
    tags: list[str] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)

@dataclass(slots=True)
class OTXRecord:
    pulse_id: int
    indicator: str
    indicator_type: str
    title: str | None
    description: str | None
    content: str | None
    raw: dict[str, Any] = field(default_factory=dict)

@dataclass(slots=True)
class CrossIndicatorRecord:
    indicator: str
    indicator_type: str
    sources: list[str]
    tags: list[str]
    first_seen: datetime | None
    last_seen: datetime | None