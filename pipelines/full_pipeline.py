from __future__ import annotations

import os
import logging
from pathlib import Path
import sys
from typing import Callable, Type
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

from extract.abuseipdb.extract_abuseipdb import AbuseIPDBExtractor, config_abuseipdb
from extract.otx.extract_otx import OTXExtractor, config_otx
from extract.urlhaus.extract_urlhaus import URLHausExtractor, config_urlhaus
from load.postgres_loader import PostgresLoader
from transform.pipeline import run_transform

logger = logging.getLogger(__name__)

ExtractorFactory = tuple[str, Callable[[], object], Type]

EXTRACTORS: list[tuple[str, Callable[[], object]]] = [
    ("urlhaus", lambda: URLHausExtractor(config_urlhaus())),
    ("abuseipdb", lambda: AbuseIPDBExtractor(config_abuseipdb())),
    ("otx", lambda: OTXExtractor(config_otx())),
]


def run(output_dir: Path = Path("output"), run_extract: bool = True) -> None:
    if run_extract:
        for name, factory in EXTRACTORS:
            extractor = factory()
            result = extractor.run()
            logger.info(
                "Extract %s | registros=%s | output=%s",
                name,
                result["total"],
                result["output_path"],
            )
    result = run_transform(output_dir)
    loader = PostgresLoader(dsn=os.environ["DATABASE_URL"])
    totals = loader.load(
        abuseipdb=result["sources"]["abuseipdb"],
        urlhaus=result["sources"]["urlhaus"],
        otx=result["sources"]["otx"],
        cross=result["cross"],
    )
    logger.info("Load listo | %s", totals)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()