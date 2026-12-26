# AI Ticket Assistant

![CI](https://github.com/ArenSpahija/ticket-assistant/actions/workflows/ci.yml/badge.svg)

A small REST API that helps 1st-level IT support. It takes a support ticket, uses a **local language model (Ollama)** to classify it by **category** and **priority**, and suggests a **first troubleshooting step**. All tickets are stored in a SQL database and can be filtered and analysed.

I built this project based on my experience in 1st-level technical support, where I handled internet, network and router tickets every day. The idea: let an AI do the first triage so support staff can focus on solving the problem.

## Features

- `POST /tickets` – create a ticket; it is classified automatically
- `GET /tickets` – list tickets, filter by `category` or `priority`
- `GET /tickets/{id}` – get one ticket
- `GET /stats` – number of tickets per category and priority
- Interactive API docs at `/docs` (Swagger UI)
- **Reliable fallback:** if the language model is not reachable or returns invalid output, a keyword-based classifier (German and English) takes over, so the API always answers

## Tech stack

| Area | Tools |
|---|---|
| API | Python, FastAPI, pydantic |
| Data | SQLite, SQL |
| AI | Ollama (local LLM, e.g. Llama 3.2), JSON output validated with pydantic |
| Tests | pytest (API tests and classifier tests, LLM mocked) |
| Deployment | Docker, Docker Compose |
| CI | GitHub Actions: runs tests and builds the Docker image on every push |

## Architecture

```
Client ──► FastAPI (app/main.py)
              │
              ├─► Classifier (app/classifier.py)
              │      ├─ 1. Ollama LLM  ──► JSON ──► validated with pydantic
              │      └─ 2. Fallback: keyword rules
              │
              └─► SQLite database (app/db.py)
```

## Quick start

### Option A: Python only (rule-based classifier)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
USE_LLM=false uvicorn app.main:app --reload
```

Open http://localhost:8000/docs and try `POST /tickets`.

### Option B: Docker with a local language model

```bash
docker compose up -d --build
docker compose exec ollama ollama pull llama3.2
```

Then open http://localhost:8000/docs.

### Example

```bash
curl -X POST http://localhost:8000/tickets \
  -H "Content-Type: application/json" \
  -d '{"title": "WLAN im Büro weg", "description": "Der Router blinkt rot, niemand hat Internet. Dringend!"}'
```

```json
{
  "id": 1,
  "title": "WLAN im Büro weg",
  "category": "wifi_router",
  "priority": "high",
  "suggestion": "Router für 30 Sekunden vom Strom trennen, neu starten und prüfen, ob die Status-LEDs normal leuchten.",
  "source": "rules"
}
```

`source` shows whether the result came from the language model (`llm`) or the fallback (`rules`).

## Tests

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest -v
```

The tests use a fresh database for every test and replace the language model with a mock, so they run without Ollama.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `USE_LLM` | `true` | Use the language model (`false` = rules only) |
| `OLLAMA_URL` | `http://localhost:11434` | Address of the Ollama server |
| `OLLAMA_MODEL` | `llama3.2` | Model name |
| `DB_PATH` | `tickets.db` | Path to the SQLite database |

## Next steps

- Simple web interface for creating tickets
- Compare several models (e.g. Llama vs. Mistral) on a set of test tickets
- Detect duplicate tickets
