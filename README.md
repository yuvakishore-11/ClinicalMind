# ClinicalMind

An LLM-powered agentic pipeline that ingests raw hospital discharge summaries, extracts structured clinical entities, scores patient risk, and exposes results via a Django REST API backed by PostgreSQL.

---

## Architecture

```
Discharge Text (raw)
       │
       ▼
┌──────────────────┐
│  LLM Extractor   │  → GPT-4o-mini or Gemini 1.5 Flash
│  (prompt-eng.)   │  → diagnosis, medications[], follow_up[], risk_level
└──────┬───────────┘
       │
       ▼
┌──────────────────┐
│  Risk Scorer     │  → keyword rules (cardiac, sepsis, stroke…)
│  (rule engine)   │  → final_risk = max(llm_risk, rule_risk)
└──────┬───────────┘
       │
       ▼
┌──────────────────┐
│  Django REST API │  → POST /analyze/  →  PostgreSQL
└──────────────────┘
```

## Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| `POST` | `/analyze/` | Run the full pipeline on a discharge note |
| `GET` | `/analyses/` | List the 50 most recent analyses |
| `GET` | `/analyses/<id>/` | Retrieve a single analysis by ID |

### POST /analyze/ — request

```json
{
  "text": "DISCHARGE SUMMARY\n\nPatient: ..."
}
```

### POST /analyze/ — response (201 Created)

```json
{
  "id": 1,
  "diagnosis": "Acute ST-elevation myocardial infarction (STEMI), anterior wall",
  "secondary_diagnoses": ["Hypertension", "Type 2 diabetes mellitus", "Hyperlipidemia"],
  "medications": ["Aspirin 81 mg daily", "Clopidogrel 75 mg daily", "..."],
  "follow_up": ["Cardiology clinic in 1 week", "Repeat echocardiogram in 6 weeks", "..."],
  "llm_risk": "high",
  "rule_risk": "high",
  "final_risk_level": "high",
  "risk_rationale": "LLM: Life-threatening cardiac event. Rule engine flagged 'high' based on diagnosis keywords.",
  "llm_provider": "openai",
  "created_at": "2024-11-30T10:25:00Z"
}
```

---

## Setup

### Prerequisites

- Python 3.10+
- PostgreSQL 14+
- OpenAI API key **or** Google Gemini API key

### 1. Clone & create virtualenv

```bash
git clone https://github.com/your-username/ClinicalMind.git
cd ClinicalMind
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env`:

```env
SECRET_KEY=your-django-secret-key

DB_NAME=clinicalmind
DB_USER=postgres
DB_PASSWORD=yourpassword
DB_HOST=localhost
DB_PORT=5432

# Pick one:
OPENAI_API_KEY=sk-...
GEMINI_API_KEY=AI...

LLM_PROVIDER=openai   # or "gemini"
```

### 3. Create the database

```bash
psql -U postgres -c "CREATE DATABASE clinicalmind;"
```

### 4. Run migrations

```bash
python manage.py migrate
```

### 5. Start the server

```bash
python manage.py runserver
```

---

## Running the sample notes

Five realistic discharge summaries are in `/samples/`. Process them all with one command:

```bash
python manage.py run_samples
```

Output:

```
Processing 5 sample(s)...

  -> note_01_cardiac.txt ... [HIGH] Acute ST-elevation myocardial infarction (STEMI), anterior wall
  -> note_02_sepsis.txt  ... [HIGH] Sepsis secondary to community-acquired pneumonia
  -> note_03_appendicitis.txt ... [LOW] Acute appendicitis, uncomplicated
  -> note_04_stroke.txt  ... [HIGH] Acute ischemic stroke — left middle cerebral artery territory
  -> note_05_copd.txt    ... [MEDIUM] Acute exacerbation of COPD

Done. Check /analyses/ for saved records.
```

---

## Testing the API manually

```bash
curl -s -X POST http://localhost:8000/analyze/ \
  -H "Content-Type: application/json" \
  -d '{"text": "'"$(cat samples/note_01_cardiac.txt)"'"}' | python -m json.tool
```

---

## Risk Scoring Logic

The engine combines two independent signals and takes the **more conservative (higher)** result:

| Signal | Method |
|--------|--------|
| **LLM risk** | GPT/Gemini assigns `low/medium/high` based on full clinical context |
| **Rule risk** | Keyword matching on diagnosis fields (e.g. `sepsis`, `cardiac arrest`, `stroke` → high) |

Final risk = `max(llm_risk, rule_risk)`

---

## Project Structure

```
ClinicalMind/
├── api/
│   ├── llm_extractor.py       # Prompt engineering + OpenAI/Gemini calls
│   ├── risk_scorer.py         # Rule-based + combined risk engine
│   ├── pipeline.py            # Standalone pipeline runner
│   ├── models.py              # DischargeAnalysis model
│   ├── serializers.py         # DRF serializers
│   ├── views.py               # /analyze/, /analyses/ endpoints
│   ├── urls.py
│   └── management/commands/
│       └── run_samples.py     # Batch-process sample notes
├── clinicalmind/
│   ├── settings.py
│   └── urls.py
├── samples/                   # 5 realistic discharge summaries
├── .env.example
├── requirements.txt
└── README.md
```

---

## Tech Stack

- **Django 6** + **Django REST Framework** — API layer
- **PostgreSQL** — persistence (JSONField for arrays, TextField for clinical text)
- **OpenAI GPT-4o-mini** / **Google Gemini 1.5 Flash** — LLM extraction
- **python-dotenv** — environment configuration
