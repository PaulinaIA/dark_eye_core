from __future__ import annotations

import json
import logging
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from .models import AbuseIPDBRecord, URLHausRecord, OTXRecord, CrossIndicatorRecord
from .normalizers import transform_abuseipdb, transform_urlhaus, transform_otx

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SourceConfig:
    name: str
    filename: str
    transformer: Callable[[Path], list]


class SourceRunner:
    def __init__(self, configs: list[SourceConfig], output_dir: Path) -> None:
        self.configs = configs
        self.output_dir = output_dir

    def run(self) -> dict[str, list]:
        results: dict[str, list] = {}
        for config in self.configs:
            path = self.output_dir / config.filename
            records = config.transformer(path)
            results[config.name] = records
            logger.info("Transform %s | %s registros", config.name, len(records))
        return results


class CrossBuilder:
    def build(self, per_source: dict[str, list]) -> list[CrossIndicatorRecord]:
        bucket: dict[tuple[str, str], CrossIndicatorRecord] = {}

        for source, records in per_source.items():
            for record in records:
                indicator_type, indicator, first, last, tags = self._pivot(record)
                if not indicator:
                    continue
                key = (indicator_type, indicator.lower())
                if key not in bucket:
                    bucket[key] = CrossIndicatorRecord(
                        indicator=indicator,
                        indicator_type=indicator_type,
                        sources=[source],
                        tags=list(tags),
                        first_seen=first,
                        last_seen=last,
                    )
                else:
                    cross = bucket[key]
                    if source not in cross.sources:
                        cross.sources.append(source)
                    cross.tags = sorted(set(cross.tags + list(tags)))
                    cross.first_seen = self._min_dt(cross.first_seen, first)
                    cross.last_seen = self._max_dt(cross.last_seen, last)

        return [record for record in bucket.values() if len(record.sources) > 1]

    def _pivot(self, record) -> tuple[str, str | None, datetime | None, datetime | None, list[str]]:
        if isinstance(record, AbuseIPDBRecord):
            return "ip", record.ip_address, record.last_reported_at, record.last_reported_at, []
        if isinstance(record, URLHausRecord):
            return "ip", record.host, record.date_added, record.date_added, record.tags
        if isinstance(record, OTXRecord):
            return record.indicator_type, record.indicator, None, None, []
        raise TypeError(f"No sé pivotear {type(record)}")

    @staticmethod
    def _min_dt(a: datetime | None, b: datetime | None) -> datetime | None:
        values = [dt for dt in (a, b) if dt]
        return min(values) if values else None

    @staticmethod
    def _max_dt(a: datetime | None, b: datetime | None) -> datetime | None:
        values = [dt for dt in (a, b) if dt]
        return max(values) if values else None


class Serializer:
    @staticmethod
    def records(records: list) -> list[dict[str, Any]]:
        payload: list[dict[str, Any]] = []
        for record in records:
            data = asdict(record)
            for key, value in list(data.items()):
                if isinstance(value, datetime):
                    data[key] = value.isoformat()
            payload.append(data)
        return payload

    @staticmethod
    def cross(records: list[CrossIndicatorRecord]) -> list[dict[str, Any]]:
        return [
            {
                **asdict(record),
                "first_seen": record.first_seen.isoformat() if record.first_seen else None,
                "last_seen": record.last_seen.isoformat() if record.last_seen else None,
            }
            for record in records
        ]


class Writer:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir

    def write_sources(self, per_source: dict[str, list]) -> None:
        for name, records in per_source.items():
            self._dump(f"{name}_records.json", Serializer.records(records))

    def write_cross(self, cross: list[CrossIndicatorRecord]) -> None:
        self._dump("cross_indicators.json", Serializer.cross(cross))

    def _dump(self, filename: str, data: list[dict[str, Any]]) -> None:
        payload = {
            "timestamp": datetime.utcnow().isoformat(timespec="seconds"),
            "total": len(data),
            "data": data,
        }
        path = self.output_dir / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)


class TransformPipeline:
    def __init__(self, output_dir: Path = Path("output")) -> None:
        self.output_dir = output_dir
        self.runner = SourceRunner(
            configs=[
                SourceConfig("abuseipdb", "abuseipdb_data.json", transform_abuseipdb),
                SourceConfig("urlhaus", "urlhaus_data.json", transform_urlhaus),
                SourceConfig("otx", "otx_data.json", transform_otx),
            ],
            output_dir=output_dir,
        )
        self.cross_builder = CrossBuilder()
        self.writer = Writer(output_dir)

    def run(self) -> dict[str, Any]:
        per_source = self.runner.run()
        cross = self.cross_builder.build(per_source)
        self.writer.write_sources(per_source)
        self.writer.write_cross(cross)

        logger.info(
            "Transform listo | abuseipdb=%s | urlhaus=%s | otx=%s | cross=%s",
            len(per_source["abuseipdb"]),
            len(per_source["urlhaus"]),
            len(per_source["otx"]),
            len(cross),
        )
        return {"sources": per_source, "cross": cross}


def run_transform(output_dir: Path = Path("output")) -> dict[str, Any]:
    return TransformPipeline(output_dir).run()