"""Unit tests for the job agent (no network: source HTTP calls are mocked)."""
from __future__ import annotations

import csv

from job_agent.csv_writer import dedupe, write_jobs_to_csv
from job_agent.models import CSV_FIELDS, Job
from job_agent.sources.remoteok import RemoteOK


class _FakeResp:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload

    @property
    def text(self):
        return str(self._payload)


def test_dedupe_by_url_and_title_company():
    jobs = [
        Job(title="Eng", company="A", url="http://x/1"),
        Job(title="Eng", company="A", url="http://x/1"),  # dup by url
        Job(title="Eng", company="A"),                    # unique: no url -> title+company key
        Job(title="Eng", company="B"),
    ]
    assert len(dedupe(jobs)) == 3


def test_write_csv_has_schema_and_rows(tmp_path):
    out = tmp_path / "jobs.csv"
    n = write_jobs_to_csv([Job(title="Dev", company="Acme", source="remoteok")], str(out))
    assert n == 1
    with open(out, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert list(rows[0].keys()) == CSV_FIELDS
    assert rows[0]["title"] == "Dev"
    assert rows[0]["scraped_at"]  # auto-populated


def test_remoteok_parsing_and_filtering(monkeypatch):
    payload = [
        {"legal": "notice"},  # metadata element (no "position")
        {
            "position": "Senior Python Developer",
            "company": "RemoteCo",
            "location": "Worldwide",
            "tags": ["python", "backend"],
            "url": "https://remoteok.com/jobs/1",
            "date": "2024-01-01",
            "salary_min": 100000,
            "salary_max": 150000,
            "description": "  Build things.  ",
        },
        {
            "position": "Frontend Engineer",
            "company": "Other",
            "tags": ["react"],
            "url": "https://remoteok.com/jobs/2",
        },
    ]
    src = RemoteOK()
    monkeypatch.setattr(src.session, "get", lambda *a, **k: _FakeResp(payload))

    jobs = src.search("python", limit=10)
    assert len(jobs) == 1
    job = jobs[0]
    assert job.title == "Senior Python Developer"
    assert job.company == "RemoteCo"
    assert job.salary == "$100,000 - $150,000"
    assert job.source == "remoteok"
    assert job.tags == "python, backend"


def test_safe_search_never_raises(monkeypatch):
    src = RemoteOK()

    def boom(*a, **k):
        raise RuntimeError("blocked")

    monkeypatch.setattr(src.session, "get", boom)
    assert src.safe_search("python") == []
