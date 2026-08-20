# MasterBox

MasterBox is a personal data and storage dashboard built with Flask and PostgreSQL. The project is designed around user ownership, authentication, and separation between account data and user-created content.

## Overview

MasterBox lets users:
- create a user account with a valid email and username
- log in securely with password verification
- store and view their own personal items
- maintain separate auth data from their stored content
- access admin or moderator tools when assigned a role

The app intentionally separates authentication from user-generated data so login information is not mixed with the content users store.

## Current architecture

The project is split into a few key pieces:

- Flask app entry point for routes and views
- auth database layer for user accounts, login data, sessions, and roles
- data database layer for user-owned records and future file/image content

This keeps user credentials, roles, and session information separate from the actual content stored by each account.

## Features

- email-based user registration with format validation
- username uniqueness enforcement
- password confirmation during registration
- duplicate prevention for email and username
- random UUID/public key generation for each user
- 5 failed login attempts before a 15-minute lockout
- user session-based access control
- per-user data scoping so one user cannot access another user's records
- admin and moderator roles
- moderator access without admin privilege escalation

## Authentication and data separation

The project uses two database areas:

- auth database: user accounts, password hashes, session data, roles, lockout flags
- data database: personal items and future user-owned files/images

This means login information is not kept in the same place as uploaded or user-generated content.

## PostgreSQL setup

If you are running this in WSL, do the following:

```bash
sudo service postgresql start
sudo -u postgres psql
```

Then create the required databases:

```sql
CREATE DATABASE masterbox_auth;
CREATE DATABASE masterbox_data;
ALTER USER postgres WITH PASSWORD 'postgres';
\q
```

## Environment variables

Set these before running the app:

```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_USER=postgres
export DB_PASSWORD=postgres
export AUTH_DB_NAME=masterbox_auth
export DATA_DB_NAME=masterbox_data
export SECRET_KEY=change-me-in-production
```

## Install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install flask psycopg2-binary werkzeug pytest
```

## Run the application

```bash
python welcome.py
```

Then open:

```text
http://127.0.0.1:5000/
```

## Security notes

- all login data is isolated in the auth database
- user-created data is stored in the data database and filtered by the logged-in user
- routes enforce ownership checks before delete or update actions
- users with moderator access can view user information and stored content, but cannot grant admin access
- admin users can manage role assignment

## Development notes

Run tests with:

```bash
pytest -q
```

## Future plans

The project is structured for growth into a more complete personal storage platform, including:
- file uploading and document management
- image libraries
- user profiles
- more advanced database-side access policies
- expanded admin tooling
