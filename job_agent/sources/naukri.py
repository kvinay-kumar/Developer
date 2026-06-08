"""Naukri source adapter (internal search API).

Naukri exposes an internal JSON search API used by its own frontend. It requires
a couple of custom headers (``appid`` / ``systemid``); without them it returns an
error or an anti-bot page. This is far more stable than scraping the HTML.
"""
from __future__ import annotations

from job_agent.models import Job
from job_agent.sources.base import JobSource

API_URL = "https://www.naukri.com/jobapi/v3/search"


class Naukri(JobSource):
    name = "naukri"

    def search(self, title: str, location: str = "", limit: int = 50) -> list[Job]:
        headers = {
            "appid": "109",
            "systemid": "Naukri",
            "Referer": "https://www.naukri.com/",
        }
        params = {
            "noOfResults": str(min(limit, 100)),
            "urlType": "search_by_keyword",
            "searchType": "adv",
            "keyword": title,
            "pageNo": "1",
            "k": title,
            "seoKey": title.lower().replace(" ", "-") + "-jobs",
        }
        if location:
            params["location"] = location
            params["l"] = location

        resp = self.session.get(
            API_URL, params=params, headers=headers, timeout=self.timeout
        )
        resp.raise_for_status()
        try:
            data = resp.json()
        except ValueError as exc:
            raise RuntimeError(
                f"Naukri did not return JSON (likely blocked): {resp.text[:120]!r}"
            ) from exc

        details = data.get("jobDetails") or []
        jobs: list[Job] = []
        for r in details:
            placeholders = {
                p.get("type"): p.get("label") for p in r.get("placeholders", [])
            }
            url = r.get("jdURL", "")
            if url and url.startswith("/"):
                url = "https://www.naukri.com" + url
            jobs.append(
                Job(
                    title=r.get("title", ""),
                    company=r.get("companyName", ""),
                    location=placeholders.get("location", ""),
                    salary=placeholders.get("salary", ""),
                    job_type=r.get("jobType", ""),
                    source=self.name,
                    url=url,
                    posted_date=r.get("footerPlaceholderLabel", "")
                    or r.get("createdDate", ""),
                    tags=", ".join(r.get("tagsAndSkills", "").split(",")),
                    description=(r.get("jobDescription") or "").strip()[:500],
                )
            )
            if len(jobs) >= limit:
                break
        return jobs
