from __future__ import annotations
import json
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Callable

from .models import AbuseIPDBRecord, URLHausRecord, OTXRecord

def _load(path: Path) -> tuple[list[dict], datetime | None]:
    with path.open(encoding="utf-8") as fh:
        payload = json.load(fh)
    ts = payload.get("timestamp")
    return payload.get("data", []), datetime.fromisoformat(ts) if ts else None

def _map(rows: list[dict], builder: Callable[[dict, datetime | None], object], ts: datetime | None) -> list:
    return [builder(row, ts) for row in rows]

def _abuse(row: dict, fallback: datetime | None) -> AbuseIPDBRecord:
    last = row.get("lastReportedAt")
    last_dt = datetime.fromisoformat(last.replace("Z", "+00:00")) if last else fallback
    return AbuseIPDBRecord(
        ip_address=row["ipAddress"],
        country_code=row.get("countryCode"),
        abuse_confidence=int(row.get("abuseConfidenceScore") or 0),
        last_reported_at=last_dt,
        raw=row,
    )

def _urlhaus(row: dict, fallback: datetime | None) -> URLHausRecord:
    date_str = row.get("date_added")
    date_added = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S %Z") if date_str else fallback
    return URLHausRecord(
        url_id=int(row["id"]),
        url=row["url"],
        url_status=row.get("url_status"),
        host=row.get("host"),
        date_added=date_added,
        threat=row.get("threat"),
        urlhaus_reference=row.get("urlhaus_reference"),
        tags=row.get("tags") or [],
        raw=row,
    )

def _otx(row: dict, _: datetime | None) -> OTXRecord:
    return OTXRecord(
        pulse_id=int(row["id"]),
        indicator=row["indicator"],
        indicator_type=(row.get("type") or "unknown").lower(),
        title=row.get("title"),
        description=row.get("description"),
        content=row.get("content"),
        raw=row,
    )

def _transform(path: Path, builder: Callable[[dict, datetime | None], object]) -> list:
    rows, ts = _load(path)
    return _map(rows, builder, ts)

transform_abuseipdb = partial(_transform, builder=_abuse)
transform_urlhaus = partial(_transform, builder=_urlhaus)
transform_otx = partial(_transform, builder=_otx)

Transformer = Callable[[Path], list]