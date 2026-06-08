# Job Agent

Collect jobs for a given title from **Naukri**, **RemoteOK**, and **Wellfound**,
normalize them into a single schema, de-duplicate, and save the results to a CSV.

See [`context.md`](./context.md) for the full problem statement, scope, data
schema, and architecture.

## Install

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python -m job_agent --title "Backend Engineer" --location "Remote" \
    --sources remoteok,naukri,wellfound --limit 50 --output jobs.csv
```

Options:

| Flag         | Description                                          | Default                        |
|--------------|------------------------------------------------------|--------------------------------|
| `--title`    | Job title / keyword to search (required).            | —                              |
| `--location` | Optional location filter.                            | `""`                           |
| `--sources`  | Comma-separated subset of sources.                   | `remoteok,naukri,wellfound`    |
| `--limit`    | Max results per source.                              | `50`                           |
| `--output`   | Output CSV path.                                     | `jobs.csv`                     |
| `-v`         | Verbose / debug logging.                             | off                            |

The resulting CSV has these columns:

```
title, company, location, salary, job_type, source, url, posted_date, tags, description, scraped_at
```

## Notes on anti-bot protection

Naukri, RemoteOK, and Wellfound all employ bot/IP-reputation detection. From some
networks (e.g. datacenter IPs) a source may be blocked — RemoteOK, for example,
responds with *"Disable your VPN to access Remote OK"*. The agent is resilient:
each source is independent, and a blocked/erroring source is logged and skipped so
the others still produce output. For Wellfound you can supply a logged-in session
cookie via the `WELLFOUND_COOKIE` environment variable for better results.

## Architecture

```
job_agent/
  models.py          # Job dataclass + CSV schema
  csv_writer.py      # de-dup + CSV export
  cli.py             # argparse entrypoint (python -m job_agent)
  sources/
    base.py          # JobSource base class (resilient safe_search)
    remoteok.py      # RemoteOK adapter
    naukri.py        # Naukri adapter
    wellfound.py     # Wellfound adapter
```

Adding a new portal = add one file under `sources/` implementing
`JobSource.search(title, location, limit) -> list[Job]` and register it in
`cli.SOURCES`.
