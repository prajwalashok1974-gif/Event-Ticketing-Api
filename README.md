# Event Ticketing API

[![CI](https://github.com/prajwalashok1974-gif/Event-Ticketing-Api/actions/workflows/ci.yml/badge.svg)](https://github.com/prajwalashok1974-gif/Event-Ticketing-Api/actions/workflows/ci.yml)

A FastAPI service for event discovery and ticket reservations. PostgreSQL is the source of truth for inventory; Redis enforces request limits.

## Features

- User registration and JWT bearer authentication.
- Public event listing and detail endpoints; administrator-only event creation.
- Authenticated booking creation, lookup, and cancellation.
- Atomic inventory reservation that prevents overselling under concurrent requests.
- Redis fixed-window rate limiting with `429 Too Many Requests` and `Retry-After`.
- Async SQLAlchemy 2.x persistence, Alembic migrations, Docker Compose, and GitHub Actions.
- Integration tests, including 50 parallel booking requests against a 10-ticket pool.

## How overselling is prevented

Booking service code issues a conditional SQL update that decrements inventory only when `available_tickets >= quantity`. The inventory update and booking insert run in one database transaction. Database check constraints also prevent negative inventory. Cancellation changes the booking status and restores its ticket quantity in one transaction, so repeated cancellation cannot restore tickets twice.

The concurrency test checks for exactly 10 confirmed bookings, 40 conflict responses, and zero remaining tickets when 50 single-ticket requests compete for a 10-ticket pool.

## Technology

- Python 3.11+
- FastAPI and Uvicorn
- SQLAlchemy async ORM and PostgreSQL (`asyncpg`)
- Alembic
- Redis
- pytest, pytest-asyncio, HTTPX, and Ruff
- Docker and Docker Compose

## API

Interactive API documentation is available at `/docs` when the service is running.

| Method | Path | Access | Purpose |
| --- | --- | --- | --- |
| `GET` | `/health` | Public | Check PostgreSQL and Redis connectivity |
| `POST` | `/auth/register` | Public | Create a user |
| `POST` | `/auth/login` | Public | Obtain a JWT access token |
| `GET` | `/events` | Public | List events and ticket availability |
| `GET` | `/events/{event_id}` | Public | Read an event and ticket availability |
| `POST` | `/events` | Administrator | Create an event and ticket pool |
| `POST` | `/bookings` | Authenticated | Reserve tickets |
| `GET` | `/bookings/{booking_id}` | Booking owner | Read a booking |
| `DELETE` | `/bookings/{booking_id}` | Booking owner | Cancel a booking |

Insufficient inventory returns `409 Conflict`. New registrations are not administrators. There is intentionally no public admin-registration route.

## Quick start with Docker Compose

Prerequisites: Docker Desktop (or Docker Engine) with Docker Compose.

1. Clone the repository and enter the project directory:

   ```powershell
   git clone https://github.com/prajwalashok1974-gif/Event-Ticketing-Api.git
   Set-Location Event-Ticketing-Api
   ```

2. Create a local environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

3. Edit `.env`. Set separate, private values for `JWT_SECRET_KEY` and `POSTGRES_PASSWORD`. Set `POSTGRES_PASSWORD_URLENCODED` to the URL-encoded form of the database password. If you choose a URL-safe password containing only letters, digits, `-`, and `_`, the encoded value is the same as the raw value. Never commit `.env`.

4. Build and start the API, PostgreSQL, and Redis:

   ```powershell
   docker compose up --build -d
   docker compose ps
   Invoke-RestMethod http://localhost:8000/health
   ```

   The API container runs `alembic upgrade head` before starting Uvicorn. Open `http://localhost:8000/docs` to explore the API.

Useful local commands:

```powershell
docker compose logs -f api
docker compose down
```

`docker compose down` preserves the database volume. `docker compose down -v` deletes it and all data stored in it; only use that when you intend to reset the local database.

## Run with a local PostgreSQL server

You can use a PostgreSQL server installed on your computer instead of the Compose database. Create a database role and two databases in PostgreSQL or pgAdmin:

```sql
CREATE ROLE event_ticketing_user WITH LOGIN;
CREATE DATABASE event_ticketing OWNER event_ticketing_user;
CREATE DATABASE event_ticketing_test OWNER event_ticketing_user;
```

Set the role password privately in psql with `\password event_ticketing_user`. In `.env`, set `DATABASE_URL` and `TEST_DATABASE_URL` to use that role, password, `localhost:5432`, and their respective database names. URL-encode reserved characters in the password inside these URLs (for example, `@` becomes `%40`). Keep `POSTGRES_PASSWORD` as the raw password; `POSTGRES_PASSWORD_URLENCODED` is for the Compose connection URL.

Redis is still required for the default local configuration. With Docker available, run just the Redis service:

```powershell
docker run --name event-ticketing-redis -p 6379:6379 -d redis:7-alpine
```

The API and local PostgreSQL remain on the host; `REDIS_URL` should be `redis://localhost:6379/0`.

## Run natively on Windows

From the project directory, create a Python environment, install dependencies, apply migrations, and start the API:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Keep the Uvicorn terminal open. Check the service from another PowerShell window:

```powershell
Invoke-RestMethod http://localhost:8000/health
```

## Create an administrator for local development

Register a user through `POST /auth/register`, then promote the intended local admin directly in PostgreSQL:

```sql
UPDATE users
SET is_admin = TRUE
WHERE email = 'admin@example.com';
```

Log in with that user to obtain a bearer token, then use **Authorize** in `/docs` before calling `POST /events`. Do not expose this database update as a public endpoint or use a development-only process for production account provisioning.

## Tests and lint

**Important:** tests drop and recreate tables in `TEST_DATABASE_URL`. It must point to a dedicated database whose name ends with `_test`; never point it at development or production data.

In PowerShell, load the test URL from `.env` into the current terminal and run pytest:

```powershell
$env:TEST_DATABASE_URL = (Get-Content .env | Where-Object { $_ -match '^TEST_DATABASE_URL=' } | Select-Object -First 1) -replace '^TEST_DATABASE_URL=', ''
.\.venv\Scripts\python.exe -m pytest
Remove-Item Env:TEST_DATABASE_URL
```

Run Ruff:

```powershell
.\.venv\Scripts\python.exe -m ruff check .
```

The GitHub Actions workflow runs Ruff and pytest against a PostgreSQL service on pushes and pull requests.

## Concurrency demo

Start the API, create an event with a limited ticket pool, and obtain a bearer token. Then run the demo from the project directory:

```powershell
.\.venv\Scripts\python.exe scripts\concurrency_demo.py --base-url http://localhost:8000 --token YOUR_BEARER_TOKEN --event-id YOUR_EVENT_ID --requests 50 --quantity 1
```

The demo prints confirmed, sold-out, and unexpected response counts. The configured rate limit is 60 requests per minute by default; ensure the demo's requests fit within the current window.

## Configuration

Copy `.env.example` to `.env`; keep the latter private.

| Variable | Purpose |
| --- | --- |
| `APP_NAME` | FastAPI application title |
| `ENVIRONMENT` | Set to `production` for production secret validation |
| `DATABASE_URL` | SQLAlchemy async PostgreSQL connection URL |
| `TEST_DATABASE_URL` | Isolated test database URL; database name must end in `_test` |
| `REDIS_URL` | Redis connection URL |
| `JWT_SECRET_KEY` | Secret used to sign access tokens; production requires at least 32 characters |
| `JWT_ALGORITHM` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime |
| `RATE_LIMIT_REQUESTS` | Maximum requests allowed in a window |
| `RATE_LIMIT_WINDOW_SECONDS` | Fixed-window duration |
| `RATE_LIMIT_BYPASS` | Bypass rate limiting only for controlled tests/troubleshooting |
| `POSTGRES_DB` | Compose PostgreSQL database name |
| `POSTGRES_USER` | Compose PostgreSQL role |
| `POSTGRES_PASSWORD` | Raw password used to initialize the Compose database |
| `POSTGRES_PASSWORD_URLENCODED` | URL-encoded password used in the Compose API connection URL |

If Redis is configured but unavailable, rate-limited requests fail with `503`; the limiter does not silently disable itself. The health endpoint reports the database and Redis status.

## Deployment

The repository includes a Dockerfile that listens on the platform-provided `PORT` and runs Alembic migrations before starting the API. Deployment is not automatic. Before using Render or another host, manually create the web service, PostgreSQL, and Redis resources; configure production environment variables and a strong, unique JWT secret in the hosting dashboard; then verify `/health` and `/docs`. Review current service limits and pricing in your own provider account. Never commit production secrets.

## Security notes

- `.env` is ignored by Git; commit only the placeholder `.env.example`.
- Use different secrets for PostgreSQL and JWT signing.
- Use a unique random JWT secret in production.
- New users are not administrators.
- The test fixture refuses database names that do not end in `_test`.
