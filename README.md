# SyncBody

Personal health tracker powered by your Apple Watch data. A chat interface that reads your exported HealthKit data, tracks diet intake, and helps you stay on top of your fitness goals.

## Features

- **Chat with your health data** — Ask questions like "how many steps today" or "how was my sleep this week" in natural language
- **Diet logging** — Log meals through conversation; AI estimates calories and tracks macros
- **Weight plans** — Set a target weight and timeline; the agent tracks daily progress
- **Apple Watch integration** — Parses `export.xml` from the iOS Health app (supports all HealthKit data types: steps, heart rate, sleep, energy, SpO₂, workouts, etc.)
- **Live weather** — Pulls real-time weather from Open-Meteo (free, no API key). Set your city in the header
- **PubMed search** — Search biomedical literature via NCBI E-utilities
- **Multi-user** — Each person gets a separate data directory and isolated conversation history
- **Dashboard** — ECharts visualizations for steps, heart rate, calorie balance, and weight trends

## Architecture

| Layer | Stack |
|-------|-------|
| Frontend | Next.js 15 + React 19 + ECharts 5 + Tailwind CSS |
| Backend | FastAPI (Python) + LangChain + LangGraph |
| LLM | Claude / DeepSeek (Anthropic-compatible API) |
| Structured DB | SQLite (steps, heart rate, energy, sleep, diet, plans) |
| Vector DB | ChromaDB (long-term conversation memory for RAG) |
| External APIs | Open-Meteo (weather), NCBI E-utilities (PubMed) |

## Project Structure

```
SyncBody/
├── frontend/                    # Next.js 15
│   └── src/
│       ├── app/                 # App router (layout, page)
│       ├── components/
│       │   ├── chat/            # ChatPanel
│       │   ├── dashboard/       # DashboardPanel, HealthCharts (ECharts)
│       │   └── ui/              # ChatBubble, ChatInput, StatCard
│       └── lib/                 # API client, i18n
│
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── api/                 # REST routes (chat, health)
│   │   ├── agent/
│   │   │   ├── health_agent.py  # LangGraph ReAct agent
│   │   │   ├── tools.py         # 13 tool functions
│   │   │   └── memory.py        # Short-term + ChromaDB RAG
│   │   ├── core/config.py       # Pydantic Settings
│   │   ├── db/sqlite_client.py  # Database connection
│   │   ├── models/schemas.py    # Pydantic models
│   │   └── services/
│   │       ├── health_service.py   # Health data CRUD
│   │       ├── weather_service.py  # Open-Meteo integration
│   │       └── pubmed_service.py   # NCBI E-utilities
│   ├── scripts/
│   │   ├── applehealthdata.py   # export.xml parser (streaming, handles GB files)
│   │   └── init_db.py           # Schema migration + data import
│   └── data/                    # (gitignored) raw, processed, sqlite, chroma
│
├── scripts/                     # setup.sh, dev.sh, import_health.sh
└── docker-compose.yml
```

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js 22+
- LLM API key (Anthropic or DeepSeek)
- Apple Health export (`export.xml` from the iOS Health app)

### 1. Install dependencies

```bash
cd backend && pip install -r requirements.txt
cd ../frontend && npm install
```

### 2. Set up environment

```bash
cp backend/.env.example backend/.env
```

Edit `backend/.env`:

```env
# Anthropic
ANTHROPIC_API_KEY=sk-ant-xxx
LLM_MODEL=claude-sonnet-4-20250514

# Or DeepSeek (Anthropic-compatible)
# ANTHROPIC_API_KEY=sk-xxx
# ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic
# LLM_MODEL=deepseek-v4-pro
```

### 3. Import your Apple Health data

Export from iPhone: Health app → profile icon → Export All Health Data → unzip.

```bash
# Place the export directory under data/raw/<user_id>/
# The directory must contain export.xml

bash scripts/import_health.sh /path/to/apple_health_export flt
```

This runs three steps:
1. `applehealthdata.py` — streams through the XML, writes a CSV
2. `init_db.py --import-csv` — loads CSV into SQLite tables
3. `init_db.py --refresh` — materializes the daily summary view

### 4. Start development servers

```bash
bash scripts/dev.sh
```

- Frontend: http://localhost:3000
- Backend: http://localhost:8000
- API docs: http://localhost:8000/docs

### Docker

```bash
ANTHROPIC_API_KEY=sk-xxx docker compose up -d
```

## Agent Tools

The LLM has access to 13 tools that query the database and external APIs:

| Tool | Description |
|------|-------------|
| `get_today_stats` | Daily health summary |
| `get_week_summary` | 7-day trend |
| `get_weight_trend` | Weight history |
| `get_recent_heart_rate` | Heart rate data |
| `log_food` | Record a meal |
| `get_today_diet` | List today's meals |
| `create_weight_loss_plan` | Create a calorie-targeted plan |
| `check_plan_progress` | Check current plan |
| `analyze_sleep_quality` | Sleep pattern analysis |
| `get_health_advice` | Context-aware suggestions |
| `get_weather` | Real-time weather for a city |
| `set_default_city` | Save default city |
| `search_pubmed` | Search biomedical literature |

## Database

SQLite at `backend/data/sqlite/syncbody.db`. Tables:

- `users` — profile info extracted from XML `<Me>` element
- `daily_steps`, `heart_rate`, `energy_burned`, `sleep_analysis`, `oxygen_saturation`, `body_weight` — HealthKit records
- `diet_log` — meals recorded through chat
- `workouts` — workout sessions
- `weight_plans` — weight loss plans created by the agent
- `daily_health_summary` — materialized daily view joining all metrics

## Multi-user

Each person's data lives in a subdirectory under `data/raw/`:

```
data/raw/
├── alice/export.xml
└── bob/export.xml
```

Import each user, then switch from the header dropdown. Data and conversations are fully isolated per user.

## Adding a new user

```bash
bash scripts/import_health.sh /path/to/their_export their_name
```

## License

MIT
