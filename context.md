# Job Agent — Project Context

## 1. Problem Statement

Job seekers waste a lot of time manually visiting multiple job portals, repeating
the same searches, and copy-pasting listings into a spreadsheet. Each portal has a
different layout, different filters, and no common export format.

We are building a **Job Agent**: a tool that, given a job **title** (and optional
location/keyword filters), automatically searches multiple job portals, collects
all matching openings, normalizes them into a single schema, de-duplicates them,
and stores the results in a **CSV file** for easy review, filtering, and sharing.

## 2. Goal

> Given a relevant job title, fetch all matching jobs from **Naukri**, **RemoteOK**,
> and **Wellfound**, and save the combined, de-duplicated results to a CSV file.

## 3. Scope

### In scope (v1)
- Search by job **title** / keyword (e.g. "Backend Engineer", "Data Analyst").
- Optional filters: location, remote-only, max results per source.
- Sources:
  - **RemoteOK** — remote tech jobs (public JSON API).
  - **Naukri** — large India-focused portal (internal search API).
  - **Wellfound** (formerly AngelList Talent) — startup jobs.
- Normalize every listing to a common `Job` schema.
- De-duplicate across sources (by URL / title+company).
- Export to a CSV file (path configurable).
- A simple CLI: `python -m job_agent --title "Backend Engineer" --location "Remote" --output jobs.csv`.

### Out of scope (for now)
- Auto-applying to jobs.
- Scheduling / cron (can be added later via the environment blueprint or a scheduler).
- A web UI or database storage (CSV only for v1).
- Resume parsing / matching / scoring.

## 4. Target Data Schema (CSV columns)

Every job, regardless of source, is normalized to:

| Column        | Description                                        |
|---------------|----------------------------------------------------|
| `title`       | Job title                                          |
| `company`     | Hiring company / organization                      |
| `location`    | Location string (or "Remote")                      |
| `salary`      | Salary / compensation if available, else empty     |
| `job_type`    | Full-time / contract / etc. if available           |
| `source`      | `naukri` \| `remoteok` \| `wellfound`              |
| `url`         | Direct link to the listing                         |
| `posted_date` | When the job was posted (ISO date if available)    |
| `tags`        | Comma-separated skills / tags                      |
| `description` | Short description / snippet                         |
| `scraped_at`  | Timestamp when this agent fetched the record (UTC) |

## 5. Architecture

```
job_agent/
  __init__.py
  models.py          # Job dataclass + normalization helpers
  csv_writer.py      # de-dup + write jobs to CSV
  cli.py             # argparse entrypoint (python -m job_agent)
  sources/
    base.py          # JobSource abstract base class
    remoteok.py      # RemoteOK adapter
    naukri.py        # Naukri adapter
    wellfound.py     # Wellfound adapter
```

Design principles:
- **Pluggable sources**: each portal is an adapter implementing
  `JobSource.search(title, location, limit) -> list[Job]`. Adding a new portal =
  adding one file.
- **Resilient**: a failure in one source (network/anti-bot/parse error) is logged
  and skipped; it must not crash the whole run or lose jobs from other sources.
- **Normalized output**: all adapters return the same `Job` schema so the CSV is
  consistent.

## 6. Key Technical Challenges & Decisions

- **Anti-bot protection**: Naukri, RemoteOK, and Wellfound all employ bot
  detection (Cloudflare / DataDome / IP reputation). In this build environment,
  RemoteOK's public API responds with "Disable your VPN to access Remote OK" for
  datacenter IPs. Mitigations:
  - Send realistic browser headers (User-Agent, Accept, Accept-Language).
  - Use each portal's JSON/internal API where one exists (more stable than HTML
    scraping).
  - Allow falling back to a real browser session (Chrome via CDP) when an API is
    IP-blocked.
  - Make each source independently toggleable so a blocked source does not stop
    the others.
- **Naukri**: uses an internal search API
  (`https://www.naukri.com/jobapi/v3/search`) that requires specific headers
  (`appid`, `systemid`). We use this instead of brittle HTML scraping.
- **Wellfound**: protected GraphQL endpoint; may require an authenticated session
  for full results. v1 implements a best-effort adapter with a clear caveat and a
  path to add cookies/auth later.
- **Rate limiting & politeness**: add small delays + a configurable per-source
  result cap to avoid hammering the portals.

## 7. Success Criteria

- Running the CLI with a title produces a CSV with rows from the reachable
  sources, matching the schema above.
- De-duplication removes obvious duplicate listings.
- A blocked/erroring source degrades gracefully (logged, others still produce
  output).

## 8. Roadmap

1. **v1 (this PR scope)**: define the problem (this doc), pluggable architecture,
   the three source adapters, CSV export, CLI.
2. **v2**: browser-session fallback for IP-blocked sources, retries/backoff,
   richer filters (experience, salary range), scheduling.
3. **v3**: dedupe across runs (append + history), notifications, optional DB
   storage, simple dashboard.
