# NL-to-Regex Data Processor

Upload a CSV or Excel file, describe a pattern in plain english ("find email
addresses"), and it replaces every match. An LLM turns the description into a
regex and the replace runs on PySpark so it holds up on files with millions of
rows. It all happens in the background — you get a job id back immediately and
the UI polls for progress, so nothing blocks on a big file.

Stack: Django + DRF, Celery + Redis (broker, result backend and cache), PySpark
in local mode, Postgres, and a React frontend (Vite + Tailwind + TanStack Query).

## Run with docker

Need Docker Desktop.

```
cp .env.example .env      # add your GEMINI_API_KEY
docker compose up --build
```

Then open http://localhost:8080. Give Docker at least ~4GB of memory or Spark can
get killed on a large file. First build takes a few minutes (the worker image
bundles Spark + Java).

## Run locally

Need Python, Node, a JDK (11 or 17 for Spark), and Redis and Postgres running.
Three terminals:

```
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver

celery -A config worker -l info --pool=solo    # --pool=solo on mac

cd frontend && npm install && npm run dev
```

Open http://localhost:5173.

A Gemini key is free from Google AI Studio. The LLM only runs once per unique
prompt (the result is cached in redis), so even a huge file is a single tiny
call — Spark does all the row work, the LLM never touches your data.

To make a big test file:

```
python scripts/gen_data.py 1000000 files/million_test.csv
```

I tested with 1M and 10M rows. 1M runs in about 8 seconds locally.

## Design notes

- Postgres instead of sqlite, because the worker writes progress to the same row
  the API is reading and sqlite locks on concurrent writes.
- Spark runs in `local[*]` mode. Real partitions and parallelism, just on one
  machine instead of a cluster. The replace is a narrow transform (no shuffle),
  so the partition count is basically just how much parallelism you get. Small
  files get repartitioned to ~2x the cores so they don't run single-threaded.
- The result is written as Parquet and paged back to the browser. A hidden
  row-id column added at read time keeps the original order, since Spark shuffles
  rows around when it repartitions.
- Generated regexes are cached in redis and validated before use (compile check
  plus a guard against catastrophic-backtracking patterns), since they come from
  an LLM and get applied to every row.
- Progress is real. Spark is lazy so the work only happens on `write()`, so I run
  the write on a thread and poll Spark's task counters to get an actual
  percentage instead of faking it.

## Limitations

- Regex only does structural patterns (emails, dates, phone numbers). Something
  semantic like "male names" doesn't work — there's no character pattern for
  meaning, so the LLM ends up matching everything.
- The result endpoint loads the whole Parquet file to serve one page. Fine at the
  sizes here, but for tens of millions it should read Parquet row-groups
  directly. There's a reset button to clear old jobs while working.
- No public deploy. It's 5 services and Spark's memory doesn't fit the free tiers
  I tried without getting killed, so it runs with `docker compose`.
