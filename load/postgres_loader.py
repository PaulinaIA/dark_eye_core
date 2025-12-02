# load/postgres_loader.py
from __future__ import annotations

import json
from dataclasses import asdict
from typing import Iterable
from datetime import datetime


import psycopg
from psycopg.rows import dict_row

from transform.models import (
    AbuseIPDBRecord,
    URLHausRecord,
    OTXRecord,
    CrossIndicatorRecord,
)


class PostgresLoader:
    def __init__(
        self,
        dsn: str,
    ) -> None:
        self.dsn = dsn
    
    @staticmethod
    def _json(data: dict) -> str:
        def convert(value):
            if isinstance(value, datetime):
                return value.isoformat()
            return value
        return json.dumps(data, default=convert)

    def load(
        self,
        abuseipdb: Iterable[AbuseIPDBRecord],
        urlhaus: Iterable[URLHausRecord],
        otx: Iterable[OTXRecord],
        cross: Iterable[CrossIndicatorRecord],
    ) -> dict[str, int]:
        with psycopg.connect(self.dsn, row_factory=dict_row) as conn:
            conn.execute("BEGIN")
            self._init_schema(conn)
            totals = {
                "abuseipdb": self._load_abuseipdb(conn, abuseipdb),
                "urlhaus": self._load_urlhaus(conn, urlhaus),
                "otx": self._load_otx(conn, otx),
                "cross": self._load_cross(conn, cross),
            }
            conn.commit()
        return totals

    # --- schema -----------------------------------------------------------------

    def _init_schema(self, conn: psycopg.Connection) -> None:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS abuseipdb_reports (
                ip_address TEXT PRIMARY KEY,
                country_code TEXT,
                abuse_confidence INTEGER,
                last_reported_at TIMESTAMPTZ,
                raw JSONB
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS urlhaus_urls (
                url_id BIGINT PRIMARY KEY,
                url TEXT NOT NULL,
                url_status TEXT,
                host TEXT,
                date_added TIMESTAMPTZ,
                threat TEXT,
                urlhaus_reference TEXT,
                tags TEXT[],
                raw JSONB
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS otx_indicators (
                pulse_id BIGINT PRIMARY KEY,
                indicator TEXT NOT NULL,
                indicator_type TEXT NOT NULL,
                title TEXT,
                description TEXT,
                content TEXT,
                raw JSONB
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cross_indicators (
                indicator TEXT NOT NULL,
                indicator_type TEXT NOT NULL,
                sources TEXT[] NOT NULL,
                tags TEXT[],
                first_seen TIMESTAMPTZ,
                last_seen TIMESTAMPTZ,
                PRIMARY KEY (indicator, indicator_type)
            )
            """
        )

    # --- loaders ----------------------------------------------------------------

    def _load_abuseipdb(
        self,
        conn: psycopg.Connection,
        records: Iterable[AbuseIPDBRecord],
    ) -> int:
        total = 0
        for rec in records:
            conn.execute(
                """
                INSERT INTO abuseipdb_reports (
                    ip_address, country_code, abuse_confidence,
                    last_reported_at, raw
                )
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (ip_address) DO UPDATE SET
                    country_code = EXCLUDED.country_code,
                    abuse_confidence = EXCLUDED.abuse_confidence,
                    last_reported_at = GREATEST(
                        abuseipdb_reports.last_reported_at,
                        EXCLUDED.last_reported_at
                    ),
                    raw = EXCLUDED.raw
                """,
                (
                    rec.ip_address,
                    rec.country_code,
                    rec.abuse_confidence,
                    rec.last_reported_at,
                    #json.dumps(asdict(rec)),
                    self._json(asdict(rec)),
                ),
            )
            total += 1
        return total

    def _load_urlhaus(
        self,
        conn: psycopg.Connection,
        records: Iterable[URLHausRecord],
    ) -> int:
        total = 0
        for rec in records:
            conn.execute(
                """
                INSERT INTO urlhaus_urls (
                    url_id, url, url_status, host, date_added,
                    threat, urlhaus_reference, tags, raw
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (url_id) DO UPDATE SET
                    url = EXCLUDED.url,
                    url_status = EXCLUDED.url_status,
                    host = EXCLUDED.host,
                    date_added = EXCLUDED.date_added,
                    threat = EXCLUDED.threat,
                    urlhaus_reference = EXCLUDED.urlhaus_reference,
                    tags = EXCLUDED.tags,
                    raw = EXCLUDED.raw
                """,
                (
                    rec.url_id,
                    rec.url,
                    rec.url_status,
                    rec.host,
                    rec.date_added,
                    rec.threat,
                    rec.urlhaus_reference,
                    rec.tags,
                    #json.dumps(asdict(rec)),
                    self._json(asdict(rec)),
                ),
            )
            total += 1
        return total

    def _load_otx(
        self,
        conn: psycopg.Connection,
        records: Iterable[OTXRecord],
    ) -> int:
        total = 0
        for rec in records:
            conn.execute(
                """
                INSERT INTO otx_indicators (
                    pulse_id, indicator, indicator_type, title, description, content, raw
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (pulse_id) DO UPDATE SET
                    indicator = EXCLUDED.indicator,
                    indicator_type = EXCLUDED.indicator_type,
                    title = EXCLUDED.title,
                    description = EXCLUDED.description,
                    content = EXCLUDED.content,
                    raw = EXCLUDED.raw
                """,
                (
                    rec.pulse_id,
                    rec.indicator,
                    rec.indicator_type,
                    rec.title,
                    rec.description,
                    rec.content,
                    #json.dumps(asdict(rec)),
                    self._json(asdict(rec)),
                ),
            )
            total += 1
        return total

    def _load_cross(
        self,
        conn: psycopg.Connection,
        records: Iterable[CrossIndicatorRecord],
    ) -> int:
        total = 0
        for rec in records:
            conn.execute(
                """
                INSERT INTO cross_indicators (
                    indicator, indicator_type, sources, tags, first_seen, last_seen
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (indicator, indicator_type) DO UPDATE SET
                    sources = ARRAY(SELECT DISTINCT UNNEST(
                        cross_indicators.sources || EXCLUDED.sources
                    )),
                    tags = ARRAY(SELECT DISTINCT UNNEST(
                        COALESCE(cross_indicators.tags, '{}'::text[])
                        || COALESCE(EXCLUDED.tags, '{}'::text[])
                    )),
                    first_seen = LEAST(
                        cross_indicators.first_seen,
                        EXCLUDED.first_seen
                    ),
                    last_seen = GREATEST(
                        cross_indicators.last_seen,
                        EXCLUDED.last_seen
                    )
                """,
                (
                    rec.indicator,
                    rec.indicator_type,
                    rec.sources,
                    rec.tags,
                    rec.first_seen,
                    rec.last_seen,
                ),
            )
            total += 1
        return total