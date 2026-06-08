"""De-duplicate jobs and write them to a CSV file."""
from __future__ import annotations

import csv
import logging

from job_agent.models import CSV_FIELDS, Job

logger = logging.getLogger(__name__)


def dedupe(jobs: list[Job]) -> list[Job]:
    seen: set[str] = set()
    unique: list[Job] = []
    for job in jobs:
        key = job.dedup_key()
        if key in seen:
            continue
        seen.add(key)
        unique.append(job)
    return unique


def write_jobs_to_csv(jobs: list[Job], path: str) -> int:
    """Write ``jobs`` (after de-duplication) to ``path``. Returns rows written."""
    unique = dedupe(jobs)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for job in unique:
            writer.writerow(job.to_row())
    logger.info("wrote %d jobs to %s (%d before dedupe)", len(unique), path, len(jobs))
    return len(unique)
