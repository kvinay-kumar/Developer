"""RemoteOK source adapter (public JSON API)."""
from __future__ import annotations

from job_agent.models import Job
from job_agent.sources.base import JobSource

API_URL = "https://remoteok.com/api"


class RemoteOK(JobSource):
    name = "remoteok"

    def search(self, title: str, location: str = "", limit: int = 50) -> list[Job]:
        resp = self.session.get(API_URL, timeout=self.timeout)
        resp.raise_for_status()

        # RemoteOK returns plain text (e.g. "Disable your VPN ...") when the
        # request is blocked instead of JSON. Surface that clearly.
        try:
            data = resp.json()
        except ValueError as exc:
            raise RuntimeError(
                f"RemoteOK did not return JSON (likely IP-blocked): "
                f"{resp.text[:120]!r}"
            ) from exc

        # First element is API metadata/legal notice; the rest are jobs.
        records = [r for r in data if isinstance(r, dict) and r.get("position")]

        q = title.lower().strip()
        loc = location.lower().strip()
        jobs: list[Job] = []
        for r in records:
            position = (r.get("position") or "").lower()
            tags = " ".join(r.get("tags") or []).lower()
            if q and q not in position and q not in tags:
                continue
            r_loc = (r.get("location") or "")
            if loc and loc not in r_loc.lower() and loc not in "remote":
                continue
            jobs.append(
                Job(
                    title=r.get("position", ""),
                    company=r.get("company", ""),
                    location=r_loc or "Remote",
                    salary=_salary(r),
                    job_type=", ".join(r.get("tags", [])[:2]),
                    source=self.name,
                    url=r.get("url", ""),
                    posted_date=r.get("date", ""),
                    tags=", ".join(r.get("tags", [])),
                    description=(r.get("description") or "").strip()[:500],
                )
            )
            if len(jobs) >= limit:
                break
        return jobs


def _salary(r: dict) -> str:
    lo, hi = r.get("salary_min"), r.get("salary_max")
    if lo and hi:
        return f"${lo:,} - ${hi:,}"
    return ""
