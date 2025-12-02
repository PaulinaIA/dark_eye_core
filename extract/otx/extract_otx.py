from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List
from datetime import datetime, timedelta

import requests

from extract.common.base import BaseExtractor, BaseExtractorConfig
from extract.common.exceptions import ConfigError, safe_request, validate_required_fields

@dataclass(frozen=True)
class config_otx(BaseExtractorConfig):
    api_key: str = os.getenv("OTX_API_KEY", "")
    api_url: str = os.getenv("OTX_API_URL", "")
    limit: int = int(os.getenv("OTX_LIMIT", ""))
    modified_since_hours: int = int(os.getenv("OTX_MODIFIED_SINCE_HOURS", "6"))

    def validate(self) -> None:
        super().validate()
        validate_required_fields(self,api_key="OTX_API_KEY",api_url="OTX_API_URL",limit="OTX_LIMIT")

class OTXExtractor(BaseExtractor[config_otx]):
    logger_name = "extractors.otx"
    result_filename = "otx_data.json"

    def extract(self) -> List[dict]:
        endpoint = self.config.api_url
        cutoff = (datetime.utcnow() - timedelta(hours=self.config.modified_since_hours)).isoformat(timespec="seconds") + "Z"
        headers = {
            "X-OTX-API-KEY": self.config.api_key,
            "Accept": "application/json",
            "User-Agent": "dark-eye-core/1.0",
        }
        params = {"limit": self.config.limit, "modified_since": cutoff}
        response = safe_request(
            lambda: requests.get(endpoint, params=params, headers=headers, timeout=self.config.timeout),
            self.logger,
            retries=1,
            retry_delay=2,
        )
        # OTX retorna los resultados en el campo "results" para endpoints de pulses
        # Para otros endpoints puede variar, ajusta según el endpoint específico
        return response.get("results", [])