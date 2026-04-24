# Unired Internship Backend

This project implements the practical internship tasks from the provided PDF, skipping the `Requirements Pre Internship` section as requested. It includes:

- Card import/export and Django admin tooling
- JSON-RPC transfer microservice with OTP flow
- Caching, logging, request signing, encryption, and rate limiting
- Celery reporting skeleton and developer documentation assets

## Git Workflow

Task `0` asks for a GitHub repo with `staging` and `prod` branches plus PR flow. This local repo is ready for that structure:

1. Create `staging` from the default branch.
2. Create `prod` for production-ready snapshots.
3. Create task branches from `staging`, for example `task_1_cards`.
4. Merge task branches into `staging`, then open a second PR from `staging` to `prod`.

## Setup

1. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

2. Configure environment:

```bash
copy .env.example .env
```

3. Generate a Fernet key if needed:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

4. Apply migrations:

```bash
python manage.py migrate
```

5. Populate default transfer errors:

```bash
python manage.py populate_errors
```

6. Generate sample Excel input:

```bash
python manage.py generate_sample_cards_excel
```

7. Run the app:

```bash
python manage.py runserver
```

## Running Services

- Django server: `python manage.py runserver`
- Celery worker: `celery -A config worker -l info`
- Celery beat: `celery -A config beat -l info`
- Redis: required for real Celery scheduling in non-demo environments

The project uses local memory cache by default so it can run safely without Redis during development.

## API Summary

Single endpoint: `POST /api/rpc/`

Supported JSON-RPC methods:

- `card.info`
- `transfer.create`
- `transfer.confirm`
- `transfer.cancel`
- `transfer.state`
- `transfer.history`

Example `transfer.create` request:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "transfer.create",
  "params": {
    "ext_id": "tr-001",
    "sender_card_number": "8600123412341234",
    "sender_card_expiry": "12/28",
    "receiver_card_number": "8600567812345678",
    "sending_amount": "15000.00",
    "currency": "643"
  }
}
```

## Security Notes

- Card numbers are encrypted at rest with Fernet.
- Request signing is supported through `X-Client-Username` and `request-sign`.
- Incoming payloads are validated with DRF serializers.
- OTP confirmation endpoint is rate-limited.
- Logs avoid raw OTP values and full card numbers.
- Admin access can be restricted per user by allowed IP list.
- Production defaults keep `DEBUG=False` unless explicitly enabled in `.env`.

## Caching, Logging, and Periodic Tasks

- `card.info` responses are cached for 30 seconds.
- RPC methods are decorated with request/response logging including IP, ext_id, and processing time.
- `transfers.tasks.send_transfer_summary` sends card and transfer counts on a schedule.

## Reports and Docs

Additional assets live in `docs/`:

- `architecture.drawio`
- `business_overview.md`
- `postman_collection.json`
- `postman_environment.json`
- `sql_queries.md`

## Postman

Import these files into Postman:

- `docs/postman_collection.json`
- `docs/postman_environment.json`

The collection includes:

- ready-made requests for `card.info`, `transfer.create`, `transfer.confirm`, `transfer.state`, `transfer.history`, and `transfer.cancel`
- a pre-request script that automatically generates the `request-sign` HMAC header when `clientUsername` and `clientSecret` are set in the environment
- test scripts that save `extId` after `transfer.create`

Suggested flow:

1. Run `transfer.create`
2. Read the OTP from the local DB or logs in development
3. Put it into the `otp` environment variable
4. Run `transfer.confirm`
5. Run `transfer.state` or `transfer.history`

## Tests

```bash
python manage.py test
```

## Known Gaps

- Live Telegram delivery is simulated with logs.
- Redis/Celery require external infrastructure for full background execution.
- Cloud deployment and public GitHub PR workflow must be completed against a real remote repository.
