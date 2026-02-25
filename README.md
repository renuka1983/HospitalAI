# Hospital Analytics Platform

A full-stack 14-module analytics platform for hospitals combining clinical intelligence, operational efficiency, quality tracking, financial optimisation, and population health management.

**Frontend**: React + Vite + Tailwind CSS  
**Backend**: FastAPI + Python 3.11+

## Quick Start (Development)

```bash
# 1. Backend setup
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux/Mac
pip install -r requirements.txt
copy .env.example .env         # Windows  (cp on Linux/Mac)
python -m uvicorn src.main:app --reload --port 9000

# 2. Frontend setup (new terminal)
cd frontend
npm install
npm run dev
# Opens at http://localhost:3000 — proxies /api calls to backend
```

### Production Build

```bash
# Build React frontend
cd frontend && npm run build && cd ..

# Start backend (serves frontend from frontend/dist)
python -m uvicorn src.main:app --host 0.0.0.0 --port 9000
# Visit http://localhost:9000
```

### With Docker

```bash
docker-compose up --build
```

## Modules

| # | Module | Endpoint Prefix | Description |
|---|--------|-----------------|-------------|
| 1 | Diagnosis Prediction | `/api/v1/diagnosis` | ICD-10 prediction from symptoms, vitals, labs |
| 2 | Patient Clustering | `/api/v1/clustering` | K-means phenotyping and cohort analysis |
| 3 | Clinical Recommendations | `/api/v1/recommendations` | Evidence-based next-best-action CDS |
| 4 | Patient Monitoring | `/api/v1/monitoring` | Real-time alerts, NEWS scoring, sepsis/AKI detection |
| 5 | Operational Efficiency | `/api/v1/operations` | Bed management, staffing, supply chain, ED throughput |
| 6 | Quality & Compliance | `/api/v1/quality` | Core measures, safety events, CMS compliance |
| 7 | Revenue Cycle | `/api/v1/financial` | Coding optimisation, denial management, cost analysis |
| 8 | Infection Control | `/api/v1/infection-control` | HAI surveillance, outbreak detection, antimicrobial stewardship |
| 9 | Advanced Analytics | `/api/v1/analytics` | Readmission/sepsis/LOS prediction, treatment comparison, NLP |
| 10 | Patient Engagement | `/api/v1/engagement` | Education, reminders, satisfaction, engagement scoring |
| 11 | Telehealth | `/api/v1/telehealth` | Virtual visits, remote patient monitoring |
| 12 | Workforce | `/api/v1/workforce` | Staff registry, training, performance management |
| 13 | Population Health | `/api/v1/population-health` | Risk stratification, SDOH, outreach campaigns |
| 14 | Data Integration | `/api/v1/integration` | HL7 parsing, MPI, data quality monitoring |

## Super Admin & Administration

The platform includes a full administration suite accessible by `super_admin`, `admin`, and `it_admin` roles.

**Default login**: `admin@hospital.ai` / `admin123`

| Feature | Route | Description |
|---------|-------|-------------|
| Login | `/login` | JWT authentication with role-based access |
| User Management | `/admin/users` | Create, edit, deactivate users with 7 role types |
| Doctor Profiles | `/admin/doctors` | Clinical profiles: specialty, license, NPI, department |
| Data Sources | `/admin/connections` | Connect to PostgreSQL, MySQL, MSSQL, Elasticsearch, Redis, REST API, FHIR, SFTP, FTP, SMTP, S3, Azure Blob, GCS |
| Data Mapping | `/admin/mapping` | Introspect source schemas, map source columns to target entities, run sync jobs |
| Audit Log | `/admin/audit` | Full audit trail of all administrative actions |

**Roles**: `super_admin`, `admin`, `doctor`, `nurse`, `finance`, `analyst`, `it_admin`

## Project Structure

```
Hospital_AI/
├── frontend/               # React SPA
│   ├── src/
│   │   ├── api/            # Axios API clients (client.js + admin.js)
│   │   ├── components/     # Shared UI (Sidebar, Header, AuthContext, etc.)
│   │   └── pages/          # 21 pages (Dashboard + 14 modules + 5 admin + Login)
│   ├── vite.config.js      # Dev proxy to backend
│   └── package.json
├── config/                 # Application settings
│   └── settings.py
├── src/
│   ├── main.py             # FastAPI entry point + SPA serving
│   ├── api/                # Route handlers (modules + auth + admin + connections + mapping)
│   ├── engines/            # Business logic (one per module)
│   ├── models/             # Pydantic schemas
│   ├── services/           # Database, caching, auth utilities
│   └── utils/              # Logging, validators
├── tests/                  # Pytest test suite
├── docs/                   # Module specifications & guides
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Frontend Pages

| Page | Route | Features |
|------|-------|----------|
| Login | `/login` | JWT authentication, demo credentials hint |
| Dashboard | `/` | Stats overview, alerts, department occupancy chart, module status |
| Diagnosis Prediction | `/diagnosis` | Symptom/vitals/labs form, ICD-10 predictions with confidence bars |
| Patient Clustering | `/clustering` | Cluster distribution pie chart, cohort details table |
| Clinical Recommendations | `/recommendations` | Generate evidence-based recommendations with urgency levels |
| Patient Monitoring | `/monitoring` | Real-time vitals check, NEWS score indicator, alert cards |
| Operations | `/operations` | Discharge readiness, staffing optimisation, supply chain |
| Quality & Compliance | `/quality` | Core measures dashboard, safety event reporting |
| Revenue Cycle | `/financial` | Coding analysis, case cost, readmission financial impact |
| Infection Control | `/infection` | HAI reporting, surveillance summary, antimicrobial review |
| Advanced Analytics | `/analytics` | Readmission risk, LOS prediction, clinical NLP |
| Patient Engagement | `/engagement` | Engagement scoring, education, feedback |
| Telehealth & RPM | `/telehealth` | Session scheduling, RPM readings, utilisation |
| Workforce | `/workforce` | Staff registry, training management, overdue reports |
| Population Health | `/population` | SDOH assessment, outreach campaigns, stratification |
| Data Integration | `/integration` | HL7 parsing, MPI management, data quality checks |
| User Management | `/admin/users` | CRUD users, role assignment, active/inactive toggle |
| Doctor Profiles | `/admin/doctors` | Clinical profile management per doctor user |
| Data Sources | `/admin/connections` | 14 connection types, test connectivity, credential management |
| Data Mapping | `/admin/mapping` | Schema introspection, field mapping, sync job runner |
| Audit Log | `/admin/audit` | Full administrative action history |

## Running Tests

```bash
pytest tests/ -v
```

## API Documentation

- **Swagger UI**: http://localhost:9000/docs
- **ReDoc**: http://localhost:9000/redoc
- **Health Check**: http://localhost:9000/health

## Technology Stack

**Frontend**
- React 19 + Vite 7
- Tailwind CSS 4
- React Router 7
- Recharts (data visualisation)
- Lucide React (icons)
- Axios (HTTP client)

**Backend**
- Python 3.11+
- FastAPI (async REST API)
- scikit-learn (ML models)
- pandas / numpy (data processing)
- SQLAlchemy (async ORM, PostgreSQL)
- Redis (caching)
- Elasticsearch (full-text search)
- Docker (containerised deployment)

## License

Proprietary - Hospital Analytics Platform.
