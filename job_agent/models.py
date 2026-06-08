"""Normalized job model shared across all sources."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone

CSV_FIELDS = [
    "title",
    "company",
    "location",
    "salary",
    "job_type",
    "source",
    "url",
    "posted_date",
    "tags",
    "description",
    "scraped_at",
]


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class Job:
    """A single job listing normalized to a common schema."""

    title: str
    company: str = ""
    location: str = ""
    salary: str = ""
    job_type: str = ""
    source: str = ""
    url: str = ""
    posted_date: str = ""
    tags: str = ""
    description: str = ""
    scraped_at: str = field(default_factory=_utcnow_iso)

    def dedup_key(self) -> str:
        """Key used to de-duplicate listings across sources."""
        if self.url:
            return self.url.strip().lower()
        return f"{self.title.strip().lower()}|{self.company.strip().lower()}"

    def to_row(self) -> dict:
        return {k: ("" if v is None else str(v)) for k, v in asdict(self).items()}
