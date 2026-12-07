# 🇦🇷 Argentina Macroeconomic Batch ELT Pipeline

[![CI](https://github.com/GaloCoria/ar-macro-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/GaloCoria/ar-macro-pipeline/actions/workflows/ci.yml)

End-to-end **Data Engineering** batch ELT pipeline that ingests daily and monthly Argentine macroeconomic indicators from official and public APIs, persists raw snapshots in **Parquet (Bronze)**, transforms and validates them with **dbt + DuckDB** using a **Medallion Architecture (Bronze → Silver → Gold)** and **Dimensional Star Schema**, and serves analytics in a **Streamlit** dashboard.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph Sources["Public APIs (No Auth Required)"]
        BCRA["BCRA API v4.0<br/>Reservas, Base Monetaria,<br/>BADLAR, TC Mayorista A3500"]
        AD["ArgentinaDatos / DolarApi<br/>Dólares (Oficial, Blue, MEP, CCL...),<br/>Inflación, Riesgo País"]
        INDEC["datos.gob.ar (INDEC)<br/>IPC Nivel General Nacional"]
    end

    subgraph Bronze["Bronze Layer (Data Lake)"]
        PQ["Raw Parquet Files<br/>data/bronze/*.parquet"]
        RAW["DuckDB schema: raw<br/>+ raw._pipeline_runs"]
    end

    subgraph Silver["Silver Layer (dbt Views)"]
        STG["stg_bcra_series<br/>stg_fx_quotes<br/>stg_inflation_monthly<br/>stg_indec_ipc<br/>stg_country_risk"]
    end

    subgraph Gold["Gold Layer (dbt Tables — Star Schema)"]
        DIMS["dim_date<br/>dim_fx_type"]
        FACTS["fct_fx_daily<br/>fct_macro_daily"]
        MART["mart_macro_monthly"]
    end

    subgraph Serving["Consumption & Quality"]
        ST["Streamlit + Plotly<br/>Interactive Dashboard"]
        CI["GitHub Actions<br/>CI + Daily Cron ELT"]
    end

    Sources -->|Python httpx + tenacity| PQ
    PQ -->|Idempotent Load| RAW
    RAW -->|dbt build| STG
    STG -->|dbt build + tests| DIMS
    STG -->|dbt build + tests| FACTS
    FACTS --> MART
    Gold --> ST
    CI -.->|Automated runs & tests| Sources
```

---

## 📊 Data Model (Gold Layer)

| Model | Type | Grain | Key Metrics & Purpose |
| :--- | :--- | :--- | :--- |
| `gold.dim_date` | Dimension | 1 row / calendar day | Year, quarter, month, `month_start`, weekend flag |
| `gold.dim_fx_type` | Dimension | 1 row / FX market | Market display name & category (`Regulated`, `Financial`, `Parallel / Informal`) |
| `gold.fct_fx_daily` | Fact | 1 row / `(date_day, fx_type)` | Buy/sell/mid rates, bid-ask spread %, **FX gap (`brecha cambiaria %`)**, daily % change, 30-day rolling average |
| `gold.fct_macro_daily` | Fact | 1 row / `date_day` | BCRA reserves (M USD), monetary base (M ARS), BADLAR TNA %, A3500, USD Oficial/Blue/MEP/CCL, Blue/MEP/CCL gaps, EMBI+ country risk |
| `gold.mart_macro_monthly` | Mart | 1 row / `month_start` | INDEC IPC index, MoM & YoY inflation %, official MoM devaluation %, **approximate real monthly rate (BADLAR vs CPI)**, monthly avg FX gaps & reserves |

---

## 🚀 Quickstart

### Option 1: Local (Python 3.12+)

```bash
git clone https://github.com/GaloCoria/ar-macro-pipeline.git
cd ar-macro-pipeline

python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -e ".[dev]"

# 1. Run full ELT pipeline (Extract APIs -> Bronze Parquet -> DuckDB -> dbt Silver/Gold + tests)
python -m src.pipeline --step all

# 2. Launch Streamlit dashboard
streamlit run dashboard/app.py
```

### Option 2: Docker Compose

```bash
# Run the batch ELT pipeline to populate ./data/warehouse/ar_macro.duckdb
docker compose run --rm pipeline

# Start the Streamlit dashboard at http://localhost:8501
docker compose up dashboard
```

---

## 🧪 Testing & Code Quality

```bash
# Linter
ruff check .

# Unit tests (offline-safe with mocked HTTP responses via respx)
pytest

# dbt data quality & referential integrity tests
dbt test --profiles-dir dbt_project --project-dir dbt_project
```

---

## 🧠 Key Engineering Decisions

1. **Why DuckDB + Parquet instead of Spark/PostgreSQL?**  
   Daily and monthly Argentine macroeconomic series span ~50K–100K rows. DuckDB provides vectorized OLAP analytics, zero-ops local reproducibility, native Parquet ingestion, and full SQL compatibility with `dbt-duckdb` — without needing a heavy database server.
2. **Idempotency & Deduplication**  
   Re-running the pipeline never creates duplicate records: Bronze tables are refreshed atomically from Parquet snapshots while logging each run in `raw._pipeline_runs`, and Silver `dbt` models deduplicate on natural business keys using `ROW_NUMBER()`.
3. **Separation of Concerns (ELT)**  
   Python handles resilient extraction (`httpx` + `tenacity` exponential backoff + BCRA pagination) and raw Parquet persistence. All business logic (FX gaps, rolling averages, YoY inflation, real interest rate) lives declaratively in version-controlled SQL inside `dbt`, backed by automated schema and singular data quality tests.
4. **Automated CI & Scheduled Runs**  
   - `.github/workflows/ci.yml`: runs `ruff`, `pytest`, and `dbt parse` on every push and PR.
   - `.github/workflows/daily_pipeline.yml`: runs the full ELT pipeline Monday–Friday after Argentine market close.

---

## 📁 Project Structure

```text
ar-macro-pipeline/
├── .github/workflows/       # CI & scheduled daily ELT workflows
├── config/                  # Pydantic settings & API configuration
├── src/
│   ├── extract/             # Modular API extractors (BCRA, ArgentinaDatos, datos.gob.ar)
│   ├── load/                # Bronze Parquet writer & DuckDB loader
│   └── pipeline.py          # CLI orchestrator (extract-load + dbt build)
├── dbt_project/             # dbt-duckdb models (Silver/Gold) & data quality tests
├── dashboard/               # Streamlit + Plotly analytical dashboard
├── tests/                   # pytest unit tests (mocked HTTP + Bronze idempotency)
├── Dockerfile
├── docker-compose.yml
├── Makefile
└── pyproject.toml
```
