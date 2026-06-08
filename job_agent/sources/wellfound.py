"""Wellfound (formerly AngelList Talent) source adapter.

Wellfound serves job data through a Cloudflare-protected GraphQL endpoint that
generally requires an authenticated browser session for full results. v1 ships a
best-effort adapter that hits the public job-search page's embedded data. When
the request is blocked it raises a clear error so the run can continue with the
other sources.

To enable authenticated scraping later, populate ``WELLFOUND_COOKIE`` in the
environment (the ``cookie`` header from a logged-in browser session).
"""
from __future__ import annotations

import json
import os
import re

from job_agent.models import Job
from job_agent.sources.base import JobSource

SEARCH_URL = "https://wellfound.com/role/r/{role}"


class Wellfound(JobSource):
    name = "wellfound"

    def search(self, title: str, location: str = "", limit: int = 50) -> list[Job]:
        role = title.lower().strip().replace(" ", "-")
        url = SEARCH_URL.format(role=role)

        headers = {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }
        cookie = os.environ.get("WELLFOUND_COOKIE")
        if cookie:
            headers["Cookie"] = cookie

        resp = self.session.get(url, headers=headers, timeout=self.timeout)
        resp.raise_for_status()

        jobs = self._parse_next_data(resp.text, limit)
        if not jobs and "captcha" in resp.text.lower():
            raise RuntimeError("Wellfound returned a captcha/anti-bot page")
        return jobs

    def _parse_next_data(self, html: str, limit: int) -> list[Job]:
        """Wellfound is a Next.js app; job data is embedded as JSON in the page."""
        match = re.search(
            r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
            html,
            re.DOTALL,
        )
        if not match:
            return []
        try:
            blob = json.loads(match.group(1))
        except ValueError:
            return []

        jobs: list[Job] = []
        for listing in _walk_for_jobs(blob):
            jobs.append(
                Job(
                    title=listing.get("title", ""),
                    company=listing.get("company", ""),
                    location=listing.get("location", ""),
                    salary=listing.get("salary", ""),
                    source=self.name,
                    url=listing.get("url", ""),
                    description=(listing.get("description") or "")[:500],
                )
            )
            if len(jobs) >= limit:
                break
        return jobs


def _walk_for_jobs(node, _depth: int = 0):
    """Yield dicts that look like job listings from arbitrary nested JSON."""
    if _depth > 8:
        return
    if isinstance(node, dict):
        title = node.get("title") or node.get("jobTitle")
        if title and ("slug" in node or "id" in node) and (
            "startups" in node or "company" in node or "companyName" in node
        ):
            company = node.get("companyName") or ""
            comp = node.get("company") or node.get("startup")
            if isinstance(comp, dict):
                company = comp.get("name", company)
            slug = node.get("slug") or node.get("id")
            yield {
                "title": title,
                "company": company,
                "location": node.get("location") or node.get("locationNames") or "",
                "salary": node.get("compensation") or node.get("salary") or "",
                "url": f"https://wellfound.com/jobs/{slug}" if slug else "",
                "description": node.get("description") or "",
            }
        for v in node.values():
            yield from _walk_for_jobs(v, _depth + 1)
    elif isinstance(node, list):
        for v in node:
            yield from _walk_for_jobs(v, _depth + 1)
