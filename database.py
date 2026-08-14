import os
import uuid

import psycopg2
from psycopg2.extras import RealDictCursor

DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'masterbox')
DB_USER = os.getenv('DB_USER', 'postgres')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'postgres')


def get_db_connection():
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            cursor_factory=RealDictCursor,
        )
        conn.autocommit = False
        return conn
    except psycopg2.OperationalError as exc:
        raise RuntimeError(
            'PostgreSQL is not available. Start PostgreSQL and verify DB_HOST, DB_PORT, DB_NAME, DB_USER, and DB_PASSWORD.'
        ) from exc


def init_database():
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute(
            '''
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                user_uuid UUID NOT NULL UNIQUE DEFAULT gen_random_uuid(),
                email VARCHAR(255) UNIQUE NOT NULL,
                username VARCHAR(255) UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role VARCHAR(20) NOT NULL DEFAULT 'user',
                created_at TIMESTAMPTZ DEFAULT NOW()
            )
            '''
        )

        cur.execute(
            '''
            CREATE TABLE IF NOT EXISTS items (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                name VARCHAR(255) NOT NULL,
                description TEXT NOT NULL,
                created_at TIMESTAMPTZ DEFAULT NOW()
            )
            '''
        )
    conn.commit()
    conn.close()


def generate_user_uuid():
    return str(uuid.uuid4())


def get_user_by_username(username):
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM users WHERE username = %s', (username,))
        user = cur.fetchone()
    conn.close()
    return user


def get_user_by_email(email):
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM users WHERE email = %s', (email,))
        user = cur.fetchone()
    conn.close()
    return user


def get_user_by_id(user_id):
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM users WHERE id = %s', (user_id,))
        user = cur.fetchone()
    conn.close()
    return user


def get_all_users():
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM users ORDER BY username ASC')
        users = cur.fetchall()
    conn.close()
    return users


def get_user_items(user_id):
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute(
            'SELECT * FROM items WHERE user_id = %s ORDER BY id DESC',
            (user_id,),
        )
        items = cur.fetchall()
    conn.close()
    return items


def get_all_items():
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute(
            '''
            SELECT i.*, u.username, u.email
            FROM items i
            JOIN users u ON u.id = i.user_id
            ORDER BY i.id DESC
            '''
        )
        items = cur.fetchall()
    conn.close()
    return items


def get_item_for_user(item_id, user_id):
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute(
            'SELECT * FROM items WHERE id = %s AND user_id = %s',
            (item_id, user_id),
        )
        item = cur.fetchone()
    conn.close()
    return item


def update_user_role(user_id, role):
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute(
            'UPDATE users SET role = %s WHERE id = %s',
            (role, user_id),
        )
    conn.commit()
    conn.close()
