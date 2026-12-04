# Air Quality Data Pipeline (Thailand)

[![CI](https://github.com/CpatJun/air-quality-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/CpatJun/air-quality-pipeline/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12%20%7C%203.14-blue)
![dbt](https://img.shields.io/badge/dbt--core-1.12-orange)
![Airflow](https://img.shields.io/badge/airflow-3.3-017CEE)

An hourly ELT pipeline that collects air-quality readings from **182 monitoring stations in Thailand** (Air4Thai API) and matching weather data (Open-Meteo API), models them into bronze / silver / gold layers with **dbt on DuckDB**, and is orchestrated by **Airflow in Docker**. Every push runs unit tests and data tests in **GitHub Actions**.

The whole stack runs locally and costs **nothing**: no paid cloud services.

---

## Architecture

```mermaid
flowchart LR
    subgraph sources["Sources (REST APIs)"]
        A["Air4Thai API<br/>PM2.5, PM10, O3, CO, NO2, SO2"]
        O["Open-Meteo API<br/>temperature, humidity, rain, wind"]
    end

    subgraph airflow["Airflow (Docker) - every hour at :15"]
        I1["ingest_air4thai"] --> I2["ingest_open_meteo"] --> D["dbt_build"]
    end

    subgraph warehouse["DuckDB warehouse"]
        B[("Bronze<br/>raw JSON files<br/>partitioned by date/hour")]
        S["Silver (dbt staging)<br/>stg_air4thai<br/>stg_open_meteo"]
        G["Gold (dbt marts)<br/>fct_air_quality_hourly<br/>dim_station"]
    end

    A --> I1
    O --> I2
    I1 --> B
    I2 --> B
    B --> S --> G
    D -.runs.-> S
    G --> M["Metabase<br/>(optional BI layer)"]
```

| Layer | What it holds |
|---|---|
| **Bronze** | Raw API responses saved as JSON, untouched, partitioned as `date=YYYY-MM-DD/hour=HH`. Any transformation can be re-run from here. |
| **Silver** | Flattened, typed, cleaned rows. Negative sentinel values (`-1`, `-999`) become `NULL`. Duplicates removed: one row per station per measured hour. |
| **Gold** | Star schema: `fct_air_quality_hourly` (air quality + weather + `is_stale` flag) joined to `dim_station` (name, area, coordinates). |

---

## Tech Stack

| Tool | Used for |
|---|---|
| **Python** (`requests`, `urllib3` Retry) | API ingestion with retry and exponential backoff |
| **DuckDB** | Local analytical warehouse; reads JSON directly with SQL |
| **dbt Core** + `dbt-duckdb` | Transformations, data tests, documentation, lineage |
| **Apache Airflow 3** | Hourly scheduling, task dependencies, retries |
| **Docker / Docker Compose** | Reproducible Airflow and Metabase environments |
| **pytest** | Unit tests with fake HTTP sessions (no real API calls) |
| **GitHub Actions** | CI: pytest + `dbt build` on sample data for every push |
| **Metabase** (optional) | BI layer on the gold tables; SQL for each dashboard card in `metabase/queries/` |

---

## Data Quality

**27 automated tests** run on every push.

| Type | Count | Examples |
|---|---|---|
| dbt data tests | 18 | `unique` / `not_null` keys, `relationships` (fact → dimension, weather → station), PM2.5 within 0–1000, humidity within 0–100 |
| pytest unit tests | 9 | batching of API requests, station-ID pairing, single-location API response, HTTP error handling, Bronze file paths, Thai text encoding |

`dbt build` acts as a **data quality gate**: if any silver-layer test fails, the gold tables are skipped, so bad data never reaches the dashboard.

---

## Challenges & Solutions

**1. Late-arriving data — join coverage 19% → 100%**
Air4Thai publishes readings 1–2 hours late, while Open-Meteo's `current` endpoint returns weather for *now*. Joining on the measured hour matched only 19% of rows. Switching to Open-Meteo's `hourly` data with a 6-hour lookback (`past_hours=6`) gives every reading a matching weather hour: **100% coverage**.

**2. Stale stations — up to 52 days old**
The API returns each station's *latest* reading without saying how old it is. Profiling found 8 of 182 stations still reporting values up to 52 days old. `is_stale` flags them by comparing each station's latest reading with the newest reading across all stations (not with `now()`), so the result is **deterministic and idempotent**.

**3. Incomplete TLS chain on Linux**
The Air4Thai server does not send its intermediate certificates. Windows fetches them automatically; the Linux container fails with `CERTIFICATE_VERIFY_FAILED`. Instead of disabling verification, the missing Let's Encrypt intermediates (YR1, YR2, Root YR cross-signed by ISRG Root X1) were verified with `openssl verify` and installed into the image.

**4. Timezone drift between host and container**
The container defaulted to UTC, so Bronze files written by Airflow sorted out of order with files written on Windows, which would break "latest file wins" deduplication. Fixed with `TZ=Asia/Bangkok`.

**5. Cross-OS dbt cache and DuckDB file format**
dbt's partial-parse cache written on Windows crashed dbt inside Linux (`--no-partial-parse` in the DAG). DuckDB 2.0 writes a storage format the Metabase driver (DuckDB 1.5) cannot read, so DuckDB is pinned to `1.5.x` across every tool.

---

## How to Run

**Requirements:** Python 3.12+, Docker Desktop (only for Airflow / Metabase).

```bash
git clone https://github.com/CpatJun/air-quality-pipeline.git
cd air-quality-pipeline

python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# 1. Ingest (Air4Thai first: Open-Meteo uses its station coordinates)
python src/ingest_air4thai.py
python src/ingest_open_meteo.py

# 2. Transform and test
cd dbt
dbt build --no-partial-parse
cd ..

# 3. Unit tests
python -m pytest -v
```

**Orchestration and BI (optional)** (run one at a time on machines with ~4 GB for Docker):

```bash
docker compose up -d airflow     # http://localhost:8080
docker compose up -d metabase    # http://localhost:3000
docker compose stop              # stop everything
```

In Metabase, add a **DuckDB** database with file `/warehouse/air_quality.duckdb` and **read-only** enabled. Dashboard queries are in [`metabase/queries/`](metabase/queries/).

---

## Project Structure

```
air-quality-pipeline/
├── src/                      # ingestion (API clients, bronze writer, retry session)
├── dbt/
│   ├── models/staging/       # silver: stg_air4thai, stg_open_meteo
│   ├── models/marts/         # gold: fct_air_quality_hourly, dim_station
│   ├── macros/               # clean_num (string → number, sentinels → NULL)
│   └── tests/                # singular data tests
├── dags/                     # Airflow DAG
├── tests/                    # pytest + sample bronze fixtures for CI
├── metabase/queries/         # SQL behind each dashboard card
├── certs/                    # missing Let's Encrypt intermediates (public)
├── Dockerfile                # Airflow + isolated venv for dbt
├── docker-compose.yml        # airflow, metabase
└── .github/workflows/ci.yml  # GitHub Actions
```

---

## Cost

**$0.** Every component is open source and runs locally. GitHub Actions is free for public repositories on standard runners. Open-Meteo is free for non-commercial use (an hourly schedule uses roughly 4,400 of the 10,000 daily calls).

---

## Known Limitations / Production Notes

- Airflow runs in `standalone` mode with authentication disabled and Metabase runs as `root`: acceptable on `localhost` only.
- DuckDB allows one writer at a time; do not run `dbt build` manually while the Airflow DAG is running.
- The installed intermediate certificates are valid until **2028-09-02**.
- Air4Thai exposes only the latest reading, so history starts from the first ingestion run (no backfill).

---

## Data Sources & License

- **Air4Thai** — Pollution Control Department, Thailand ([air4thai.pcd.go.th](http://air4thai.pcd.go.th))
- **Weather data by [Open-Meteo.com](https://open-meteo.com/)** — licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
