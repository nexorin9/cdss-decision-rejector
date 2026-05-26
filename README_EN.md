# CDSS Decision Rejector Demo

## Project Overview

CDSS (Clinical Decision Support System) Decision Rejector Demo - showcases the "rejectability" and "traceability" design of AI-assisted conclusions in CIS (Clinical Information System).

Target Users:
- **Doctors**: Rational Drug Use Override operations (response to rational drug use warnings)
- **Nurses**: ICU Alert NEWS/SOFA score responses
- **Quality Control Office**: Audit review (Override records and ICU alert records)

## Core Features

### 1. Rational Drug Use Override Workflow

When doctors use antibacterial drugs or advanced antibiotics, the AI system provides an audit conclusion (block/warning/log only). Doctors can choose to Override (override AI recommendation) and fill in the reason. Override operations are recorded in JSONL audit logs for flight inspections and internal audits.

### 2. ICU Alert NEWS/SOFA Scores with Confidence Distribution

In the nurse station scenario, after entering patient physiological indicators, the system calculates NEWS and SOFA scores, displaying confidence distribution instead of a single threshold trigger. Confidence distribution divides alerts into four levels: critical/high/medium/low, assisting nurses in making response decisions.

### 3. CDSS Scenario Configuration Query

IT department can view configuration of each CDSS scenario, including mandatory manual confirmation conditions (days/dosage/score thresholds) and AI audit strictness levels.

## Technical Architecture

- **Backend**: Python FastAPI
- **Frontend**: Vue3 Single File Component (HTML/JS)
- **Data**: JSON format mock data
- **Audit**: JSONL format log append write

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Start service
uvicorn main:app --reload
```

## Demo Paths

### 1. Rational Drug Use Override Interaction

After starting the service, access: `http://127.0.0.1:8000/static/index.html`

Flow:
1. View AI warning display area (drug name, dosage, AI recommendation content, audit level)
2. Select Override reason category (preset categories + free text)
3. Submit Override, generate audit report preview
4. Export audit report as JSONL file

### 2. ICU Alert Confidence Panel

Access: `http://127.0.0.1:8000/static/icu-panel.html`

Flow:
1. Enter NEWS score factors (respiratory rate, SpO2, supplemental oxygen, mental status, temperature, systolic blood pressure)
2. View confidence distribution bar chart (critical/high/medium/low four levels)
3. Select nurse response action (defer confirmation/respond)

### 3. CDSS Configuration Query

Access: `http://127.0.0.1:8000/static/config-query.html`

View CDSS scenario configurations (antibacterial drugs, advanced antibiotics, chemotherapy drugs, blood transfusion reactions, traditional Chinese medicine injections).

### 4. Audit Log Query

Access: `http://127.0.0.1:8000/static/audit-query.html`

Filter and query Override records by time range, department, doctor ID, with JSONL export support.

## API Documentation

### POST /override
Submit Override record

```bash
curl -X POST http://127.0.0.1:8000/override \
  -H "Content-Type: application/json" \
  -d '{"doctor_id":"D001","order_id":"O12345","ai_conclusion":"拦截","override_reason":"患者个体差异","confidence_change":"无变化"}'
```

### GET /override
Query Override records (supports time range, department, doctor ID filtering)

### POST /icu-alert
Submit ICU scoring data, calculate confidence distribution

### GET /icu-alert/{patient_id}
Query latest score and confidence distribution for specified patient

### GET /config
Get all CDSS scenario configurations

### GET /config/{scene_id}
Get specified scenario configuration

## Directory Structure

```
cdss-decision-rejector/
├── README.md
├── requirements.txt
├── .gitignore
├── buymeacoffee.png
├── main.py                 # FastAPI main entry
├── src/
│   ├── api/
│   │   ├── models.py       # Pydantic models
│   │   ├── routes.py       # API routes
│   │   └── __init__.py
│   ├── engine/
│   │   ├── audit_logger.py # JSONL audit log
│   │   ├── icu_scorer.py   # NEWS/SOFA scoring
│   │   └── confidence.py   # Confidence distribution
│   └── data/
│       ├── mock_orders.py  # Mock order data
│       ├── mock_icu.py     # Mock ICU data
│       └── mock_config.py  # CDSS configuration data
├── static/
│   ├── index.html          # Rational Drug Use Override page
│   ├── icu-panel.html      # ICU confidence panel
│   ├── config-query.html   # Configuration query page
│   ├── audit-query.html    # Audit log query page
│   └── css/
│       └── style.css       # Stylesheet
├── data/                   # Runtime data (audit_logs.jsonl)
└── tests/                  # Unit tests
```
