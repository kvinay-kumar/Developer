"""Abstract base class for job sources."""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod

import requests

from job_agent.models import Job

logger = logging.getLogger(__name__)

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
}


class JobSource(ABC):
    """Each job portal is implemented as a subclass of JobSource."""

    name: str = "base"

    def __init__(self, timeout: int = 20):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)

    @abstractmethod
    def search(self, title: str, location: str = "", limit: int = 50) -> list[Job]:
        """Return a list of jobs matching ``title``/``location``."""
        raise NotImplementedError

    def safe_search(self, title: str, location: str = "", limit: int = 50) -> list[Job]:
        """Call ``search`` but never raise: log and return [] on failure."""
        try:
            jobs = self.search(title, location=location, limit=limit)
            logger.info("[%s] found %d jobs", self.name, len(jobs))
            return jobs
        except Exception as exc:  # noqa: BLE001 - one source must not kill the run
            logger.warning("[%s] failed: %s", self.name, exc)
            return []
