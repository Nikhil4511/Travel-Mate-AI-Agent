# Where your data is stored, and how sign-in and sign-out work

Written from the code (file names are given so you can check each point). Defaults are shown; most can be changed in `.env`.

## 1. Where data lives

| Data | Where | Notes |
|---|---|---|
| Accounts (email, display name, role) | PostgreSQL table `users` | `backend/app/models/user.py` |
| Passwords | `users.password_hash` | Argon2id hash only. The password itself is never stored or logged |
| Login sessions | PostgreSQL `auth_sessions` | Only a keyed hash (HMAC-SHA256) of the session token is stored, never the token |
| Password-reset tokens | `password_reset_tokens` | Hashed, single use, expire after 30 minutes |
| Trips, runs, itineraries, flights, hotels, expenses | PostgreSQL (`trips`, `planning_runs`, `itineraries`, `itinerary_days`, `itinerary_activities`, `flight_options`, `hotel_options`, ...) | Each row belongs to one user. Other users cannot read it |
| Chat with the planner | `conversations`, `messages` | |
| Community tips | `travel_experiences` | Visible to other users on purpose |
| Payments (test mode) | `payments` | Reference ids and status only. No card data is collected |
| Agent run logs | `agent_execution_logs` | |
| Planning job queue, rate-limit counters, short caches (places, rates, flight searches) | Redis | Disposable. No accounts or passwords. The cache is rebuilt from the providers |
| Planning progress checkpoints | PostgreSQL | So a run can pause for a question and resume |
| Uploaded files | none | The app does not take uploads |
| Backups | your own folder or bucket | `scripts/backup_db.sh` writes `backups/*.sql.gz` (mode 600) |

Locally the database files sit in the Docker volume `pgdata` on your computer. On a server they sit on that server's disk (on AWS: the EBS disk of the instance, or RDS if you choose it).

## 2. What leaves your server

Planning needs outside services. Only what each one needs is sent:

- **OpenAI** (through LiteLLM): the trip text (places, dates, travellers, interests). Not your password or email.
- **SerpApi**: airport codes and dates for flights, the hotel place and dates.
- **Open-Meteo, OpenStreetMap / Nominatim**: place names and coordinates.
- **Frankfurter / ExchangeRate-API**: currency codes.
- **LangSmith** (only if you turn it on): traces, redacted by default (`TRACE_REDACTION_ENABLED=true`).
- **Razorpay** (test mode only): a payment link request.

Logs redact keys, tokens and emails (`backend/app/observability/redaction.py`, covered by tests).

## 3. Sign in

1. You enter email and password on the Streamlit page.
2. Streamlit sends them to the backend `POST /auth/login` over the private network. In production Caddy adds HTTPS in front.
3. The backend checks the Argon2id hash. A wrong password adds to a failure counter. After 5 failures the account is locked, for a growing time (15 min, 1 h, 4 h ... up to 24 h). Unknown emails take the same time, so attackers cannot tell which accounts exist. There is also a per-IP limit on `/auth/*`.
4. On success the backend makes a random 256-bit token, stores only its keyed hash in `auth_sessions`, and returns the token once.
5. Streamlit keeps the token in its server-side memory for your browser tab (`frontend/services/session.py`). It is never put in the page, a cookie or the browser's local storage. Every API call sends it as `Authorization: Bearer <token>`.

A session ends when any of these happens:
- you sign out;
- 30 minutes without use (`SESSION_IDLE_TIMEOUT_MINUTES`);
- 7 days after sign-in, however active you are (`SESSION_ABSOLUTE_LIFETIME_HOURS=168`);
- you change or reset your password (all other sessions are revoked);
- you press "sign out everywhere".

## 4. Sign out

- **Sign out** calls `POST /auth/logout`: the backend sets `revoked_at` on that session row, so the token stops working at once, and Streamlit forgets it.
- **Sign out everywhere** (`POST /auth/logout-all`) revokes every session of your user.
- Closing the tab does not call the backend. The session then ends by the 30-minute idle timeout.

## 5. Things to know

- Because the token lives in Streamlit's memory, **restarting the frontend signs everyone out**, and you must run ONE frontend replica (see `docs/DEPLOYMENT.md`).
- Deleting a trip removes its rows. Deleting a user removes their sessions and trips (`ON DELETE CASCADE`).
- There is no "delete my account" button yet. Today it is done by an admin or with SQL.
- Back up PostgreSQL. Redis needs no backup.
