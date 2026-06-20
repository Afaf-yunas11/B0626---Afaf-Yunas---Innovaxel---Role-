# Event Registration System

Production-style FastAPI application for creating events, registering users, viewing availability, and cancelling registrations.
# Website Live At:
https://event-registration-system-production-de12.up.railway.app/
## Project Overview

This project implements the Event Registration System from the assessment brief using:

- FastAPI
- SQLAlchemy ORM
- Pydantic
- SQLite
- Jinja2 templates
- Bootstrap 5

## Features

- Create events with validation for unique name, future date, and positive seat count
<img width="1717" height="758" alt="image" src="https://github.com/user-attachments/assets/22598a6f-f37f-4121-bcaa-69c0092d18ba" />
<img width="1742" height="857" alt="image" src="https://github.com/user-attachments/assets/210bede9-1a71-47e7-b754-2b8b8f45909e" />

- Register users for events with duplicate and capacity checks
<img width="1688" height="662" alt="image" src="https://github.com/user-attachments/assets/5b56f1e5-e7cc-4611-9ca6-68c7e658d72b" />

- View event statistics including available seats and active registration totals
- Cancel registrations and automatically free seats
- 
<img width="1712" height="572" alt="image" src="https://github.com/user-attachments/assets/615523b3-fa22-43ac-ad02-0397a3b9ef40" />

- Browse a Bootstrap-based dashboard and form-driven pages
- Swagger docs at `/docs` and ReDoc at `/redoc`
- Pytest coverage for the core business rules

## Architecture

Project structure:

```text
event_registration/
├── app/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── services.py
│   ├── dependencies.py
│   ├── routes/
│   │   ├── events.py
│   │   └── registrations.py
│   └── utils/
│       ├── datetime.py
│       └── validators.py
├── templates/
├── static/
├── tests/
├── requirements.txt
├── render.yaml
└── README.md
```

Design choices:

- Routes stay thin and delegate business rules to the service layer.
- Available seats are calculated dynamically from active registrations.
- SQLite writes for registration use `BEGIN IMMEDIATE` to reduce overbooking risk.
- Dependency injection is used for database sessions and services.

## Database Design

### `events`

- `id` INTEGER PRIMARY KEY
- `name` TEXT UNIQUE NOT NULL
- `total_seats` INTEGER NOT NULL
- `event_date` DATETIME NOT NULL
- `created_at` DATETIME NOT NULL

### `registrations`

- `id` INTEGER PRIMARY KEY
- `user_name` TEXT NOT NULL
- `event_id` INTEGER NOT NULL
- `registered_at` DATETIME NOT NULL
- `status` TEXT NOT NULL

Constraints:

- `UNIQUE(name)` on events
- `UNIQUE(user_name, event_id)` on registrations
- `status` values are `ACTIVE` and `CANCELLED`

## API Endpoints

- `GET /` dashboard UI
- `GET /events` list events, supports `?upcoming=true` and `?sort=date`
- `POST /events` create event
- `GET /events/create` create-event page
- `GET /register` registration page
- `POST /register` register from form
- `POST /registrations` register via API
- `GET /events/{event_id}/registrations` active registrations page
- `POST /registrations/{registration_id}/cancel` cancel registration via API
- `POST /events/{event_id}/registrations/{registration_id}/cancel` cancel from UI

## Validation Rules

### Event

- Name is required, trimmed, minimum 3 characters, and unique
- Total seats must be an integer greater than zero
- Event date must be a future datetime

### Registration

- User name is required, trimmed, and minimum 2 characters
- Event must exist
- Event must not be full
- A user cannot register twice for the same event

## Race Condition Handling

Registration creation uses a transaction with SQLite `BEGIN IMMEDIATE` before checking seat availability and inserting the registration. This serializes competing writes so seat counts stay accurate and overbooking is prevented in the supported SQLite deployment model.

## Testing Instructions

Run the automated tests with:

```bash
python -m pytest -q
```

Current coverage includes:

- Event creation
- Duplicate event rejection
- Invalid date rejection
- Registration success
- Duplicate registration rejection
- Full event rejection
- Unknown event rejection
- Available seat calculation
- Cancellation flow
- Unknown registration rejection

## Deployment Instructions

The repository includes [render.yaml](C:/Users/Afaf/Documents/Event_Manager/render.yaml:1) for Render deployment.

Typical deployment settings:

- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

## Setup Instructions

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the application:

```bash
uvicorn app.main:app --reload
```

4. Open:

- App UI: `http://127.0.0.1:8000/`
- Swagger docs: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
