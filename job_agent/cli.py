"""Command-line entrypoint for the job agent.

Usage:
    python -m job_agent --title "Backend Engineer" --location "Remote" \
        --sources remoteok,naukri,wellfound --limit 50 --output jobs.csv
"""
from __future__ import annotations

import argparse
import logging
import sys

from job_agent.csv_writer import write_jobs_to_csv
from job_agent.models import Job
from job_agent.sources.base import JobSource
from job_agent.sources.naukri import Naukri
from job_agent.sources.remoteok import RemoteOK
from job_agent.sources.wellfound import Wellfound

SOURCES: dict[str, type[JobSource]] = {
    "remoteok": RemoteOK,
    "naukri": Naukri,
    "wellfound": Wellfound,
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="job_agent",
        description="Collect jobs for a title from multiple portals into a CSV.",
    )
    parser.add_argument("--title", required=True, help="Job title / keyword to search.")
    parser.add_argument("--location", default="", help="Optional location filter.")
    parser.add_argument(
        "--sources",
        default=",".join(SOURCES),
        help=f"Comma-separated sources. Available: {', '.join(SOURCES)}.",
    )
    parser.add_argument(
        "--limit", type=int, default=50, help="Max results per source (default 50)."
    )
    parser.add_argument(
        "--output", default="jobs.csv", help="Output CSV path (default jobs.csv)."
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Enable debug logging."
    )
    return parser


def run(args: argparse.Namespace) -> int:
    selected = [s.strip() for s in args.sources.split(",") if s.strip()]
    unknown = [s for s in selected if s not in SOURCES]
    if unknown:
        logging.error("Unknown source(s): %s. Available: %s", unknown, list(SOURCES))
        return 2

    all_jobs: list[Job] = []
    for name in selected:
        source = SOURCES[name]()
        all_jobs.extend(source.safe_search(args.title, args.location, args.limit))

    if not all_jobs:
        logging.warning("No jobs collected from any source.")

    written = write_jobs_to_csv(all_jobs, args.output)
    print(f"Saved {written} unique jobs to {args.output}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
