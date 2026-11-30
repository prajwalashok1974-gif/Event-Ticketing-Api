# Event Ticketing API

FastAPI service for event discovery and ticket reservations. PostgreSQL is the source of truth for inventory, and each reservation decrements its ticket pool with a conditional atomic update inside the same transaction that writes the booking.

## Local setup

1. Copy `.env.example` to `.env`.
2. Set `JWT_SECRET_KEY` and `POSTGRES_PASSWORD` to locally generated values. Use URL-safe characters for `POSTGRES_PASSWORD`, and keep `.env` private.
3. Start the stack with `docker compose up --build`.
4. Open `http://localhost:8000/docs`; check service health at `/health`.

The API container applies Alembic migrations before starting. To run tests, create a separate PostgreSQL database (for Docker Compose, run `docker compose exec db createdb -U postgres event_ticketing_test`), set `TEST_DATABASE_URL` to it, then install development dependencies and run `pytest`. The test fixture refuses to drop tables unless that database name ends in `_test`.

## API overview

- `POST /auth/register` and `POST /auth/login`
- `GET /events` and `GET /events/{event_id}`
- `POST /events` (administrator token required)
- `POST /bookings`, `GET /bookings/{booking_id}`, and `DELETE /bookings/{booking_id}`
- `GET /health`

New users are not administrators. After registering the intended admin account, deliberately grant it access through PostgreSQL, for example `UPDATE users SET is_admin = TRUE WHERE email = 'admin@example.com';`. Do not expose an unauthenticated admin-registration path.

## Concurrency and limits

Ticket reservations use a conditional SQL update requiring `available_tickets >= quantity`, with database check constraints preventing negative inventory. Cancellation restores inventory in the same transaction as the booking status change. The integration suite includes 50 simultaneous reservations against a 10-ticket pool and expects 10 confirmations and 40 conflict responses.

Redis enforces a configurable fixed-window request limit and returns `429` with `Retry-After`. If Redis is configured but unavailable, requests fail with `503` rather than silently bypassing the limiter. Set `RATE_LIMIT_BYPASS=true` only for isolated tests or local troubleshooting.

## CI and deployment

GitHub Actions runs Ruff and the PostgreSQL-backed pytest suite.

### Render deployment

Deployment is a manual step; this repository does not create external resources or configure an account.

1. Push the repository to GitHub and create a Render PostgreSQL instance and Redis/Key Value instance in your Render account.
2. Create a Render web service from the repository using the Dockerfile. The container applies Alembic migrations before starting and listens on Render's `PORT`.
3. Configure these environment variables in the service dashboard:
   - `ENVIRONMENT=production`
   - `DATABASE_URL` using the PostgreSQL internal URL with the `postgresql+asyncpg://` scheme
   - `REDIS_URL` from the Redis/Key Value service
   - `JWT_SECRET_KEY` with a newly generated random value of at least 32 characters
   - `RATE_LIMIT_REQUESTS` and `RATE_LIMIT_WINDOW_SECONDS` as desired
4. Deploy, then check `/health` and the API docs. Do not copy production secrets into this repository.

Before provisioning, review current Render pricing, service availability, and database retention limits in your own account. Free services can have usage limits or expire; keep the local Docker workflow available.