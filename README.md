# INTELLIQ
### Multi-Sector Intelligence & Analytics Platform

**From fragmented information to decision-ready intelligence.**

INTELLIQ is an analyst-first data intelligence platform designed to transform fragmented datasets into structured, validated and decision-ready insights.

It combines Python-based data processing, PostgreSQL storage, SQL analytical modelling, automated testing and interactive business intelligence applications.

The architecture is designed to support future analytical applications across energy, water, waste, food and agriculture, mobility and the built environment.

**Version:** 1.0.0
**Demonstration dataset:** Brazilian E-Commerce Public Dataset by Olist

---

## 1. Project Objectives

- Build modular and reproducible data analytics pipelines.
- Ingest, clean, standardise and validate structured datasets.
- Store source data in PostgreSQL.
- Develop SQL-based analytical models.
- Identify commercial, operational and customer-level trends.
- Investigate data-quality and financial reconciliation exceptions.
- Deliver insights through interactive dashboards.

## 2. Implemented Capabilities

### Python Analytics and Data Engineering
- Modular ingestion, cleaning, transformation and validation components.
- Centralised pipeline logging.
- Data validation and exception handling.
- Atomic CSV and JSON report exports.
- Automated testing using pytest.

### PostgreSQL Data Layer
- PostgreSQL integration using SQLAlchemy and psycopg.
- Raw data ingestion across nine Olist datasets.
- Chunk-based CSV loading.
- Separate raw and analytics schemas.
- SQL analytical views designed to avoid aggregation fan-out and double-counting.

### SQL Analytical Models

| Analytical View | Purpose |
|---|---|
| `v_order_revenue` | Order-level revenue and payment aggregation |
| `v_delivery_performance` | Delivery and fulfilment performance |
| `v_customer_summary` | Customer-level purchasing summary |
| `v_category_revenue` | Product category revenue analysis |
| `v_payment_reconciliation` | Financial mismatches and data completeness exceptions |

### Streamlit Dashboard

Five interactive sections:

1. Executive Overview
2. Sales & Category
3. Customer Intelligence
4. Delivery & Logistics
5. Financial Reconciliation

## 3. Demonstration Dataset

Version 1.0.0 uses the Brazilian E-Commerce Public Dataset by Olist.

| Dataset | Records |
|---|---:|
| Customers | 99,441 |
| Geolocation | 1,000,163 |
| Orders | 99,441 |
| Order items | 112,650 |
| Payments | 103,886 |
| Reviews | 99,224 |
| Products | 32,951 |
| Sellers | 3,095 |
| Category translation | 71 |
| **Total** | **1,550,922** |

**Ingestion validation:** All nine datasets passed independent CSV-to-PostgreSQL row-count reconciliation.

Olist is the demonstration dataset for this release. It does not represent completed multi-sector production ingestion or live Indian public-sector data integration.

## 4. Technology Stack

| Technology | Application |
|---|---|
| Python | Data processing and analytics |
| pandas | Data manipulation |
| NumPy | Numerical operations |
| SQL | Analytical modelling |
| PostgreSQL | Relational data storage |
| SQLAlchemy | Database connectivity |
| psycopg | PostgreSQL driver |
| Streamlit | Interactive dashboard |
| Plotly | Data visualisation |
| pytest | Automated testing |
| Git & GitHub | Version control |

## 5. Project Architecture

```text
intelliq/
├── app/
│   └── dashboard.py
├── data/
│   └── olist/
├── scripts/
│   └── verify_database_ingestion.py
├── sql/
│   ├── 01_analytics_views.sql
│   └── 02_customer_summary_fix.sql
├── src/
│   └── intelliq/
│       ├── analysis/
│       ├── cleaning/
│       ├── database/
│       │   ├── __init__.py
│       │   ├── connection.py
│       │   └── loader.py
│       ├── ingestion/
│       ├── output/
│       ├── pipeline/
│       └── validation/
├── tests/
├── .env.example
├── .gitignore
├── pyproject.toml
├── requirements.txt
└── README.md
```

## 6. Local Setup

### Prerequisites
- Python 3.12 or compatible version.
- PostgreSQL.
- Git.
- Olist demonstration CSV datasets.

### Clone the repository

```bash
git clone https://github.com/chawlavats03-lab/intelliq.git
cd intelliq
```

### Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Configure environment variables

Create a local `.env` file using `.env.example` as a reference.

```env
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/intelliq
```

Replace the placeholder with your local PostgreSQL credentials. Never commit `.env` or expose database credentials.

### Create the database

```sql
CREATE DATABASE intelliq;
```

### Place demonstration datasets

Place the nine original Olist CSV files in:

```text
data/olist/
```

### Load source datasets

```powershell
python -c "from intelliq.database.loader import load_all_datasets; load_all_datasets()"
```

### Create analytical SQL views

Execute the SQL scripts against the `intelliq` database:

```powershell
psql -U postgres -d intelliq -f sql/01_analytics_views.sql
psql -U postgres -d intelliq -f sql/02_customer_summary_fix.sql
```

### Verify database ingestion

```powershell
python scripts/verify_database_ingestion.py
```

### Launch the dashboard

```powershell
streamlit run app/dashboard.py
```

Open `http://localhost:8501` in your browser.

## 7. Testing and Validation

The current automated test suite contains **35 passing tests**.

Run:

```powershell
python -m pytest -q
```

If Windows temporary-directory permissions cause issues:

```powershell
python -m pytest -q --basetemp=.pytest_temp -p no:cacheprovider
```

Check dependency consistency:

```powershell
python -m pip check
```

Verify database ingestion:

```powershell
python scripts/verify_database_ingestion.py
```

### Latest verified results

| Validation | Result |
|---|---|
| Automated tests | 35 passed |
| Dependency consistency | No broken requirements |
| Dataset reconciliation | 9 of 9 passed |
| Total records reconciled | 1,550,922 |

## 8. Data Governance Principles

1. Source-first data collection.
2. Preservation of original raw data.
3. Documented transformation procedures.
4. Explicit data validation rules.
5. Separation of raw and analytical data layers.
6. Traceability between source datasets and analytical outputs.
7. Reproducible analytical workflows.
8. Transparent identification of data-quality exceptions.

## 9. Multi-Sector Expansion Roadmap

| Sector | Planned Analytical Focus |
|---|---|
| Energy | Renewable capacity, generation and energy transition |
| Water | Water supply, wastewater treatment and sewage infrastructure |
| Waste | Waste generation, processing and resource recovery |
| Food & Agriculture | Crop area, production and yield |
| Mobility | Vehicle registrations and EV adoption |
| Built Environment | Urban infrastructure and development |

Future priorities include additional sector-specific ingestion connectors, source registries, advanced data-quality monitoring, pipeline orchestration, cloud deployment and further BI integrations.

These are future expansion objectives, not completed production capabilities in v1.0.0.

## 10. Repository

**GitHub:** https://github.com/chawlavats03-lab/intelliq

---

*INTELLIQ — Building structured intelligence from fragmented data.*