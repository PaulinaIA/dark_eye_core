from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List

import requests

from extract.common.base import BaseExtractor, BaseExtractorConfig
from extract.common.exceptions import ConfigError, safe_request, validate_required_fields

@dataclass(frozen=True)
class config_abuseipdb(BaseExtractorConfig):
    api_key: str = os.getenv("ABUSEIPDB_API_KEY", "")
    api_url: str = os.getenv("ABUSEIPDB_API_URL", "")
    limit: int = os.getenv("ABUSEIPDB_LIMIT", "")
    confidence_min: int = os.getenv("ABUSEIPDB_CONFIDENCE_MIN", "")

    def validate(self) -> None:
        super().validate()
        validate_required_fields(self, api_key="ABUSEIPDB_API_KEY", api_url="ABUSEIPDB_API_URL", limit="ABUSEIPDB_LIMIT", confidence_min="ABUSEIPDB_CONFIDENCE_MIN")

class AbuseIPDBExtractor(BaseExtractor[config_abuseipdb]):
    logger_name = "extractors.abuseipdb"
    result_filename = "abuseipdb_data.json"

    def extract(self) -> List[dict]:
        endpoint = self.config.api_url
        headers = {"Key": self.config.api_key,"Accept": "application/json",}
        params = {"limit": self.config.limit,"confidenceMinimum": self.config.confidence_min}
        response = safe_request(
            lambda: requests.get(endpoint, params=params, headers=headers, timeout=self.config.timeout),
            self.logger,
            retries=1,
            retry_delay=2,
        )
        return response.get("data", [])