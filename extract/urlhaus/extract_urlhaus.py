from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List

import requests

from extract.common.base import BaseExtractor, BaseExtractorConfig
from extract.common.exceptions import ConfigError, safe_request

@dataclass(frozen=True)
class config_urlhaus(BaseExtractorConfig):

    api_key: str = os.getenv("URLHAUS_API_KEY", "")
    api_url: str = os.getenv("URLHAUS_API_URL", "",)
    limit: int = os.getenv("URLHAUS_LIMIT", "")

    def validate(self) -> None:
        super().validate()

class URLHausExtractor(BaseExtractor[config_urlhaus]):
    logger_name = "extractors.urlhaus"
    result_filename = "urlhaus_data.json"

    def extract(self) -> List[dict]:
        endpoint = self.config.api_url
        headers = {
            "Auth-Key": self.config.api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "dark-eye-core/1.0",
        }
        params = {"limit": self.config.limit}  
        response = safe_request(
            lambda: requests.get(endpoint, params=params, headers=headers, timeout=self.config.timeout),  
            self.logger,
            retries=1,
            retry_delay=2,
        )
        return response.get("urls", response.get("data", []))