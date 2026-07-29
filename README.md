# MasterBox

MasterBox is a lightweight Python application for storing and managing items in a database-backed dashboard. It is designed to feel like a simple app interface while using PostgreSQL for persistent storage.

## What this program does

MasterBox lets you:
- add new items with a name and description
- view your items in a polished dashboard-style interface
- delete items from the database
- store everything in a database instead of keeping data only in memory

## Setup

### 1. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install flask psycopg2-binary pytest
```

### 3. Run the app

```bash
python welcome.py
```

Then open your browser and go to:

```text
http://127.0.0.1:5000/
```

## Database configuration

The app is configured to use PostgreSQL when available. By default it looks for:
- host: localhost
- port: 5432
- database: masterbox
- user: postgres
- password: postgres

You can override these values with environment variables:

```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=masterbox
export DB_USER=postgres
export DB_PASSWORD=postgres
```

## Development notes

If you want to run the tests:

```bash
pytest -q
```
