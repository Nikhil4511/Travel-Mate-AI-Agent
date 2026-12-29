# TravelMate AI: code guide

Where everything lives and what each part does. Read top to bottom once, then use it as a map.
Paths are relative to the repository root.

## 1. The big picture

```
Browser -> Streamlit frontend -> FastAPI backend -> PostgreSQL (data)
                                       |-> Redis -> ARQ worker -> LangGraph agents -> providers + LLM
```

- The **frontend** never talks to the database or to providers. It only calls the backend REST API.
- The **backend** owns login sessions, trips, payments and every provider call.
- Planning is slow, so the API queues a **planning run**; the **worker** runs the agents, and the frontend polls the run until it is done.

### What happens when you press "Plan my trip"
1. `frontend/components/quick_plan.py` (or create_trip / chat) collects the form and calls the API.
2. `POST /api/.../trips` stores a trip (`backend/app/api/routes/trips.py`).
3. `POST /trips/{id}/runs` creates a planning run and puts a job in Redis (`routes/runs.py`, `services/queue.py`).
4. `backend/app/workers/worker.py` picks the job and starts the LangGraph workflow (`agents/langgraph/graph.py`).
5. Agents research, budget, write the itinerary, a critic reviews it, the final agent saves it.
6. The frontend polls `GET /runs/{id}`; when done it shows the plan (`components/plan_page.py`).

## 2. Top-level folders

| Folder | Purpose |
|---|---|
| `backend/` | FastAPI app, agents, workflow, services, DB migrations, tests |
| `frontend/` | Streamlit pages, components, CSS, tests |
| `adk_service/` | Optional Google ADK specialist (see its README) |
| `deploy/` | Caddy reverse proxy config for production |
| `docs/` | Guides, security audit, decisions (ADRs), screenshots |
| `e2e/` | Playwright end-to-end flows with a fake OpenAI server |
| `scripts/` | Env generator, admin creation, health and live-provider checks, DB backup/restore |
| `docker-compose.yml`, `docker-compose.prod.yml` | Local and production stacks |
| `DEVELOPMENT_LOG.md`, `REQUIREMENTS_CHECKLIST.md` | Honest build history and requirement status |

## 3. Backend (`backend/app/`)

| Folder / file | What it does |
|---|---|
| `main.py` | Creates the FastAPI app, middleware, routes, error handlers |
| `core/config.py` | All settings from environment variables (secrets never in code) |
| `core/security.py` | Password hashing, session tokens, lockout rules |
| `core/error_handlers.py`, `exceptions.py` | One consistent error shape for the API |
| `core/logging.py`, `observability/redaction.py` | Structured logs with secrets redacted |
| `observability/tracing.py` | Optional LangSmith tracing |
| `middleware/` | Request id/context and request body size limit |
| `database/session.py` | Async SQLAlchemy engine and session |
| `models/` | Database tables (see section 5) |
| `schemas/` | Pydantic request/response models. `presentation.py` decides how prices and badges are shown |
| `repositories/trips.py` | Database queries for trips |
| `api/routes/` | HTTP endpoints (section 5) |
| `api/dependencies/` | Current user, rate limit, admin checks |
| `services/` | Everything that talks to the outside world or holds business rules (below) |
| `llm/gateway.py` | One place that calls the LLM through LiteLLM; `tool_loop.py` runs tool-calling; `usage.py` tracks cost |
| `agents/` | The agents (section 4) |
| `tools/travel.py` | Tools the agents can call |
| `workers/worker.py` | ARQ worker that runs planning jobs |

### `services/` in short
- `flights/`, `hotels/`: provider interface (`base.py`), SerpApi implementation, `demo.py` for sample mode. `flights/airports.py` holds the city-to-airport table and `NEARBY`, a curated list of places without an airport (Manali -> Kullu Manali Airport). `flights/gazetteer.py` has offline coordinates of ~150 well-known destinations, used to compute the nearest airports and km. The flight provider adds a plain-words note about which airports it searched.
- `weather/`: Open-Meteo. `currency/`: Frankfurter and ExchangeRate-API. `discovery/`: places (OpenStreetMap, SerpApi maps).
- `websearch/`: DuckDuckGo and Tavily. `images`-style lookups: `research.py`, `destinations.py`.
- `buses.py`: resolves city names with AbhiBus's public city search and builds the results link; shows no fares.
- `payments/razorpay.py`: Razorpay payment links in **test mode only**. Live keys are refused in code.
- `auth.py`, `rate_limit.py`, `cache.py`, `queue.py`, `email.py`, `pdf.py`, `india.py` (India-only checks), `health.py`.
- `planning.py` and `graph_factory.py`: build and start a planning run.

Provider results carry a **provenance** (`live`, `cached_live`, `estimated`, `demo`, `model_knowledge`). The UI shows a badge from it, and missing prices are withheld, never invented.

## 4. Agents and the LangGraph workflow (`backend/app/agents/`)

- `langgraph/graph.py`: the state graph. A **supervisor** decides the next step; every worker returns to the supervisor.
- `langgraph/supervisor.py`: a pure function of the state (easy to test). `state.py`: the shared state. `nodes.py`: one node per agent. `checkpoint.py`: saves state in PostgreSQL so runs can pause and resume. `deps.py`: shared dependencies.

Flow: `coordinator` (understands the request, may ask the user a question) -> `destination`, `weather`, `flights`, `hotels`, `discovery` in parallel -> `budget` -> `itinerary` -> `critic` -> (`revise` if needed) -> `final`.

| Agent file | Job |
|---|---|
| `coordinator.py` | Turns the request into a clear plan, or asks a follow-up |
| `destination.py` / `destination_adk.py` | Destination research (the ADK variant is optional) |
| `weather.py`, `flights.py`, `hotels.py`, `discovery.py` | Fetch and rank real options from providers |
| `selection.py` | Picks among options |
| `budget.py` | Totals in INR with a currency conversion |
| `itinerary.py`, `itinerary_rules.py`, `itinerary_geography.py` | Day-by-day plan with timing and distance rules |
| `critic.py` | Reviews the plan and can send it back for revision |
| `final.py` | Builds the final plan; keeps warnings and data sources |
| `prompts/` | Prompt text for each agent |

Design notes are in `docs/decisions/0002-langgraph-supervisor.md`.

## 5. Database tables and API

Tables (`backend/app/models/`): `users`, `user_preferences`, `auth_sessions`, `password_reset_tokens`, `trips`, `planning_runs`, `itineraries`, `itinerary_days`, `itinerary_activities`, `flight_options`, `hotel_options`, `restaurants`, `saved_places`, `travel_expenses`, `destinations`, `conversations`, `messages`, `agent_execution_logs`, `user_feedback`, `travel_experiences`, `payments`.
Migrations are in `backend/alembic/`. Run them with `alembic upgrade head`.

API groups (`backend/app/api/routes/`):

| File | Endpoints |
|---|---|
| `auth.py` | register, login, logout, logout-all, me, password change/forgot/reset |
| `trips.py` | create, list, get, update, delete, duplicate a trip |
| `runs.py` | start a run, latest run, plan, run status, answer the coordinator's question, trip chat |
| `destinations.py` | destination list and pictures |
| `experiences.py` | community tips |
| `payments.py` | config, create link, list, refresh, signed webhook (test mode) |
| `india.py` | India-only check |
| `buses.py` | `GET /buses/links`: AbhiBus results link for a route and date (no fares stored) |
| `assistant.py` | the chat assistant |
| `admin.py` | admin stats |
| `health.py` | `/health` and `/health/ready` |

Interactive docs while running: http://localhost:8000/docs

## 6. Frontend (`frontend/`)

- `app.py`: entry point. Sets the page, loads the theme and CSS, builds navigation (visitor or signed in).
- `pages/`: one file per screen: `landing` (home form), `auth` (sign in), `dashboard`, `create_trip`, `chat`, `itinerary`, `budget`, `trip_map`, `flights_hotels` (tabs: Flights, Hotels, Trains), `destination`, `explorer`, `saved_trips`, `community`, `checkout` and `payment_done` (test payments), `profile`, `guide` (how to plan, with a video), `legal` (Terms & Privacy), `admin`, `assistant`, `workspace`.
- `components/`: reusable pieces. `shell.py` (header, theme picker, live clock, footer), `ui.py` (badges, notices, cards), `quick_plan.py`, `plan_page.py`, `ideas.py` (trip idea cards), `trains.py` (direct IRCTC link), `buses.py` (AbhiBus, redBus and web-search links), `pictures.py`/`explore_cards.py` (photos), `trip_map.py`, `pdf_button.py`, `layout.py`.
- `services/`: `api_client.py` (calls the backend), `session.py` (login state), `plan.py`/`plan_source.py` (loads a plan), `config.py` (frontend settings from env, e.g. `UI_THEME`), `pdf.py`.
- `utils/`: `theme.py` (theme choice), `assets.py` (loads CSS), `presentation.py` (mirror of the backend price rules, kept identical by a test), `sanitize.py`, `templates.py`, `i18n.py` (English text helper).
- `sample_data/`, `templates/`, `static/`: sample plan used only in preview/tests, HTML templates, fonts, CSS, SVGs and the how-to video.

### Themes and CSS
Two themes: **Indian** and **Sky blue**. Same layout and features, only colours differ. Choose in the header; the choice is kept in `?theme=`. The default comes from `UI_THEME` (`india` or `sky`) in `.env`, or `frontend/services/config.py`.

CSS files (`frontend/static/css/`) load in order from `utils/assets.py`: `tokens.css` (colours/spacing), `base.css`, `components.css`, `skin3d.css`, `motion.css`, `polish.css` (calmer buttons, mobile rules), and `india.css` (only for the Indian theme; it re-points the colour variables, with a dark mode). Restart Streamlit after editing CSS or Python, because the CSS loaders are cached.

### Buses
A Buses pill on the landing page and a Buses tab on Flights & hotels give links to AbhiBus (results for the route and date, via `GET /buses/links`), redBus and a web search. No fares or seats are shown or invented. To add live fares, run `scripts/abhibus_probe.py` on your computer and use its output to write the parser.

### Trains
There is no booking or search for trains. A Trains pill on the landing page and a Trains tab on Flights & hotels open the IRCTC website in a new tab.

## 7. Tests, scripts, deploy

- Backend: `backend/tests/unit`, `integration` (real PostgreSQL and Redis), `security`, `evals`. Run `cd backend && python -m pytest`.
- Frontend: `frontend/tests` (Streamlit AppTest). Run `cd frontend && python -m pytest`.
- Parity test: `backend/tests/unit/test_frontend_presentation_parity.py` keeps the frontend and backend price text identical.
- E2E: `e2e/flows.py` with `e2e/fake_openai.py`.
- Lint/types: `ruff check .` and `mypy` in `backend` and `frontend`. CI is `.github/workflows/ci.yml` (lint, types, bandit, pip-audit, tests, Docker build).
- Scripts: `generate_env.py` (creates `.env`), `create_admin.py`, `doctor.py`, `live_*_check.py` (real provider checks on your machine), `backup_db.sh` / `restore_db.sh`.
- Deploy: `docs/DEPLOYMENT.md` (server with Docker Compose), `docs/RAILWAY_DEPLOY.md`, `deploy/Caddyfile`.

## 8. Where to change what

| I want to... | Edit |
|---|---|
| Fix a wrong airport for a place | `backend/app/services/flights/airports.py` (`NEARBY` or `AIRPORTS`) |
| Change the "No flight" behaviour | `backend/app/agents/langgraph/nodes.py` (`flights`) and `frontend/components/quick_plan.py` |
| Change a colour | `frontend/static/css/tokens.css` (Sky) or `india.css` (Indian) |
| Change a button style | `frontend/static/css/polish.css` |
| Change the home page | `frontend/pages/landing.py` |
| Change the header or footer | `frontend/components/shell.py` |
| Add a page | new file in `frontend/pages/` and register it in `frontend/app.py` |
| Change default theme | `UI_THEME` in `.env` |
| Add an API endpoint | `backend/app/api/routes/` plus a schema in `backend/app/schemas/` |
| Add a table | `backend/app/models/` plus an Alembic migration |
| Change how an agent thinks | `backend/app/agents/prompts/` and the agent file |
| Add a data provider | `backend/app/services/<area>/` (implement `base.py`) |
| Change price display rules | `backend/app/schemas/presentation.py` **and** `frontend/utils/presentation.py` |

## 9. Explaining it in two minutes

TravelMate AI is an India-only travel planner. A Streamlit frontend talks to a FastAPI backend. Planning runs in a background worker, where a LangGraph supervisor coordinates agents for destination, weather, flights, hotels, places, budget and itinerary, with a critic that can ask for a revision. Real data comes from providers such as SerpApi and Open-Meteo, and every price carries a badge saying whether it is live, estimated or AI notes. Missing data is shown as "not available" and never invented. Payments are test mode only. Security includes session auth, rate limits, growing account lockout and redacted logs. It is covered by hundreds of backend and frontend tests and CI.
