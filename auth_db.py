import os
import uuid

import psycopg2
from psycopg2.extras import RealDictCursor

DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_USER = os.getenv('DB_USER', 'postgres')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'postgres')
AUTH_DB_NAME = os.getenv('AUTH_DB_NAME', 'masterbox_auth')


def get_auth_connection():
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=AUTH_DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            cursor_factory=RealDictCursor,
        )
        conn.autocommit = False
        return conn
    except psycopg2.OperationalError as exc:
        raise RuntimeError(
            'PostgreSQL auth database is unavailable. Start PostgreSQL and verify DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, and AUTH_DB_NAME.'
        ) from exc


def init_auth_database():
    conn = get_auth_connection()
    with conn.cursor() as cur:
        cur.execute('CREATE EXTENSION IF NOT EXISTS pgcrypto;')
        cur.execute(
            '''
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                user_uuid UUID UNIQUE NOT NULL DEFAULT gen_random_uuid(),
                public_key VARCHAR(64) UNIQUE NOT NULL DEFAULT encode(gen_random_bytes(32), 'hex'),
                email VARCHAR(255) UNIQUE NOT NULL,
                username VARCHAR(255) UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role VARCHAR(20) NOT NULL DEFAULT 'user',
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                locked_until TIMESTAMPTZ,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            '''
        )
        cur.execute(
            '''
            CREATE TABLE IF NOT EXISTS sessions (
                id SERIAL PRIMARY KEY,
                session_id UUID UNIQUE NOT NULL,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                expires_at TIMESTAMPTZ NOT NULL DEFAULT (NOW() + INTERVAL '7 days')
            )
            '''
        )
    conn.commit()
    conn.close()


def generate_user_uuid():
    return str(uuid.uuid4())


def create_user(email, username, password_hash, role='user'):
    conn = get_auth_connection()
    with conn.cursor() as cur:
        cur.execute(
            '''
            INSERT INTO users (user_uuid, public_key, email, username, password_hash, role)
            VALUES (%s, %s, %s, %s, %s, %s)
            ''',
            (generate_user_uuid(), uuid.uuid4().hex, email, username, password_hash, role),
        )
    conn.commit()
    conn.close()


def get_user_by_id(user_id):
    conn = get_auth_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM users WHERE id = %s', (user_id,))
        user = cur.fetchone()
    conn.close()
    return user


def get_user_by_email(email):
    conn = get_auth_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM users WHERE email = %s', (email,))
        user = cur.fetchone()
    conn.close()
    return user


def get_user_by_username(username):
    conn = get_auth_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM users WHERE username = %s', (username,))
        user = cur.fetchone()
    conn.close()
    return user


def get_all_users():
    conn = get_auth_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM users ORDER BY username ASC')
        users = cur.fetchall()
    conn.close()
    return users


def create_session_for_user(user_id):
    token = str(uuid.uuid4())
    conn = get_auth_connection()
    with conn.cursor() as cur:
        cur.execute(
            '''
            INSERT INTO sessions (session_id, user_id, expires_at)
            VALUES (%s, %s, NOW() + INTERVAL '7 days')
            ''',
            (token, user_id),
        )
    conn.commit()
    conn.close()
    return token


def get_user_for_session_token(session_token):
    conn = get_auth_connection()
    with conn.cursor() as cur:
        cur.execute(
            '''
            SELECT u.*
            FROM users u
            INNER JOIN sessions s ON s.user_id = u.id
            WHERE s.session_id = %s AND s.expires_at > NOW()
            ''',
            (session_token,),
        )
        user = cur.fetchone()
    conn.close()
    return user


def delete_session(session_token):
    conn = get_auth_connection()
    with conn.cursor() as cur:
        cur.execute('DELETE FROM sessions WHERE session_id = %s', (session_token,))
    conn.commit()
    conn.close()


def update_user_role(user_id, role):
    conn = get_auth_connection()
    with conn.cursor() as cur:
        cur.execute('UPDATE users SET role = %s WHERE id = %s', (role, user_id))
    conn.commit()
    conn.close()


def increment_failed_attempts(user_id):
    conn = get_auth_connection()
    with conn.cursor() as cur:
        cur.execute(
            '''
            UPDATE users
            SET failed_attempts = failed_attempts + 1,
                locked_until = CASE
                    WHEN failed_attempts + 1 >= 5 THEN NOW() + INTERVAL '15 minutes'
                    ELSE locked_until
                END
            WHERE id = %s
            ''',
            (user_id,),
        )
    conn.commit()
    conn.close()


def reset_failed_attempts(user_id):
    conn = get_auth_connection()
    with conn.cursor() as cur:
        cur.execute(
            'UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = %s',
            (user_id,),
        )
    conn.commit()
    conn.close()


def is_user_locked(user_id):
    conn = get_auth_connection()
    with conn.cursor() as cur:
        cur.execute(
            'SELECT locked_until FROM users WHERE id = %s',
            (user_id,),
        )
        row = cur.fetchone()
    conn.close()
    if row is None or row['locked_until'] is None:
        return False
    return row['locked_until'] > __import__('datetime').datetime.utcnow()
