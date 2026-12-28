# WorkIndex

WorkIndex explores hiring demand, skills and advertised salaries across **21,123 Indian tech job postings**. It covers six role categories in a snapshot collected on 10 June 2025. The results describe that sample and cannot establish current vacancies or hiring trends.

## What the data shows

| Question | Finding |
| --- | --- |
| Where did freshers have the most opportunities by role? | Data Analyst accounted for 494 of 1,285 fresher-eligible postings (38.44%). |
| Which skill appeared most often? | Python appeared in 3,740 postings (17.71%). |
| Which skill pair appeared most often? | Machine Learning and Python appeared together in 1,051 postings (4.98%). |
| How much salary information was available? | 2,058 postings (9.74%) had a valid annual salary range. The median midpoint was ₹14.5 lakh per year. |

Salary figures describe the subset with valid ranges. Fresher postings are included in early-career totals. A posting can list several skills, so skill percentages can sum to more than 100%.

## Explore the application

- Filter the dashboard by role, location, experience and work mode.
- Compare skills, skill pairs, company profiles and salary distributions.
- Select skills to see matching postings and estimate how an additional skill changes coverage. Match scores measure overlap with recorded skills, not hiring probability.
- Inspect individual postings and export seven CSV report types.

## Architecture

| Component | Implementation |
| --- | --- |
| Data preparation | Python scripts for inspection, cleaning, validation and exploratory analysis |
| Database | MySQL 8, normalized job and skill tables, indexes and skill-pair summaries |
| API | FastAPI, SQLAlchemy, PyMySQL and Pydantic |
| Frontend | React, TypeScript, Vite, TanStack Query, Tailwind CSS and Recharts |

The [SQL catalogue](sql/analysis_queries.sql) contains 103 analytical queries. The [OpenAPI specification](docs/openapi.json) describes 24 API operations.

## Performance and validation

The benchmark compared 14 selected queries on the same dataset. The sum of their median runtimes fell from 37,770 ms at baseline to 16,587 ms after optimization and 2,726 ms in the final stage. This represents a **92.78% reduction** across the benchmark. Individual results vary. The benchmark checks reported equivalent results for all 14 queries.

The recorded local integration run passed 21 tests. The tests use a running API and expect the original dataset.

## Run locally on Windows

The recorded development environment used Python 3.11, Node.js 20.19.4 and MySQL 8. The repository excludes the dataset, database credentials and generated reports. A working dashboard requires a populated MySQL database. A fresh clone alone cannot reproduce the results.

### Prepare the backend

From the repository root, run these commands once.

```powershell
Set-Location .\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Set the database connection values in the local `.env`. Keep credentials out of version control. The [schema](sql/schema.sql), [import script](backend/app/database/import_data.py) and [summary definitions](sql/analytics_summary_tables.sql) document the database structure and loading logic. The import requires the prepared source data.

### Start the API

In the activated backend terminal with the populated database configured, run the following.

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Visit [API documentation](http://127.0.0.1:8000/docs) or [health check](http://127.0.0.1:8000/api/v1/health).

### Start the frontend

In a second terminal at the repository root, run the following.

```powershell
Set-Location .\frontend
npm ci
npm run dev
```

Open [WorkIndex](http://127.0.0.1:5173). The Vite development server proxies API requests to port 8000.

### Verify the build and API

Run `npm run build` from `frontend`. With the API running, execute the integration tests from a separate activated backend terminal.

```powershell
python -m unittest discover -s tests -p "test_api_integration.py" -v
```

## Author

Shrikant Khadse
