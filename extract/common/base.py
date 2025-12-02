from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Generic, List, TypedDict, TypeVar

class ExtractorResult(TypedDict):
    total: int
    output_path: str

@dataclass(frozen=True)
class BaseExtractorConfig:
    output_dir: Path = Path("output")
    timeout: int = 30

    def validate(self) -> None:
        if not self.output_dir:
            raise ValueError("output_dir no puede estar vacío.")


TConfig = TypeVar("TConfig", bound=BaseExtractorConfig)


class BaseExtractor(ABC, Generic[TConfig]):

    logger_name: str = "extractors.base"
    result_filename: str = "data.json"

    def __init__(self, config: TConfig):
        self.config = config
        self.config.validate()
        self.logger = logging.getLogger(self.logger_name)
        self.config.output_dir.mkdir(parents=True, exist_ok=True)

    @abstractmethod
    def extract(self) -> List[dict]:
        """Cada extractor concreto debe implementar la descarga de datos."""
        raise NotImplementedError

    def save(self, data: List[dict]) -> Path:
        payload = {
            "timestamp": datetime.utcnow().isoformat(timespec="seconds"),
            "total": len(data),
            "data": data,
        }
        output = self.config.output_dir / self.result_filename
        with output.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
        self.logger.info("Resultados guardados en %s", output)
        return output

    def run(self) -> ExtractorResult:
        records = self.extract()
        output_path = self.save(records)
        return {
            "total": len(records),
            "output_path": str(output_path),
        }