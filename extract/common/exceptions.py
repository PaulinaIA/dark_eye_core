import logging
import time
from typing import Any, Callable, Dict, Optional

import requests

# --------------------------------------------------------------------------- #
# Excepciones comunes
# --------------------------------------------------------------------------- #

class ExtractorError(Exception):
    """Error genérico de extractores."""


class APIRequestError(ExtractorError):
    """Fallo invocando un endpoint externo."""

    def __init__(self, message: str, *, status_code: int | None = None, payload: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


class ConfigError(ExtractorError):
    """Configuración inválida."""

# --------------------------------------------------------------------------- #
# Utilidades de validación
# --------------------------------------------------------------------------- #

def validate_required_fields(config: Any, **fields: str) -> None:
    for field_name, error_name in fields.items():
        value = getattr(config, field_name, None)
        if not value:
            raise ConfigError(f"{error_name} es requerido")

# --------------------------------------------------------------------------- #
# Utilidades de requests
# --------------------------------------------------------------------------- #

def _increment_failed(stats: Optional[Dict[str, int]]) -> None:
    if stats is not None:
        stats["failed_requests"] = stats.get("failed_requests", 0) + 1


def safe_request(
    func: Callable[[], requests.Response],
    logger: logging.Logger,
    stats: Optional[Dict[str, int]] = None,
    *,
    retries: int = 0,
    retry_delay: float = 0.0,
) -> Any:
    """
    Ejecuta `func` (debe retornar requests.Response) y convierte cualquier error
    en APIRequestError, con logging homogéneo y reintentos opcionales.
    """
    attempt = 0
    while True:
        try:
            response = func()
            response.raise_for_status()
            return response.json() if response.content else {}
        except requests.HTTPError as exc:
            _increment_failed(stats)
            status = exc.response.status_code if exc.response else None
            payload = exc.response.text[:200] if exc.response else ""
            logger.error("HTTP %s: %s | payload=%s", status, exc, payload)
            raise APIRequestError("HTTP error", status_code=status, payload=payload) from exc

        except requests.Timeout as exc:
            _increment_failed(stats)
            logger.error("Timeout: %s", exc)
            if attempt >= retries:
                raise APIRequestError("Request timeout") from exc

        except (requests.ConnectionError, requests.RequestException) as exc:
            _increment_failed(stats)
            logger.error("Request failed: %s", exc)
            if attempt >= retries:
                raise APIRequestError(f"Request failed: {exc}") from exc

        except ValueError as exc:
            _increment_failed(stats)
            logger.error("Invalid JSON response: %s", exc)
            raise APIRequestError("Invalid JSON in response") from exc

        attempt += 1
        logger.warning("Retrying request (%s/%s) in %ss", attempt, retries, retry_delay)
        time.sleep(retry_delay)