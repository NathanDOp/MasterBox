import os

import psycopg2
from psycopg2.extras import RealDictCursor

DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_USER = os.getenv('DB_USER', 'postgres')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'postgres')
DATA_DB_NAME = os.getenv('DATA_DB_NAME', 'masterbox_data')


def get_data_connection():
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DATA_DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            cursor_factory=RealDictCursor,
        )
        conn.autocommit = False
        return conn
    except psycopg2.OperationalError as exc:
        raise RuntimeError(
            'PostgreSQL data database is unavailable. Start PostgreSQL and verify DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, and DATA_DB_NAME.'
        ) from exc


def init_data_database():
    conn = get_data_connection()
    with conn.cursor() as cur:
        cur.execute(
            '''
            CREATE TABLE IF NOT EXISTS items (
                id SERIAL PRIMARY KEY,
                owner_user_id INTEGER NOT NULL,
                name VARCHAR(255) NOT NULL,
                description TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            '''
        )
    conn.commit()
    conn.close()


def get_user_items(owner_user_id):
    conn = get_data_connection()
    with conn.cursor() as cur:
        cur.execute(
            'SELECT * FROM items WHERE owner_user_id = %s ORDER BY id DESC',
            (owner_user_id,),
        )
        items = cur.fetchall()
    conn.close()
    return items


def get_item_for_user(item_id, owner_user_id):
    conn = get_data_connection()
    with conn.cursor() as cur:
        cur.execute(
            'SELECT * FROM items WHERE id = %s AND owner_user_id = %s',
            (item_id, owner_user_id),
        )
        item = cur.fetchone()
    conn.close()
    return item


def create_item(owner_user_id, name, description):
    conn = get_data_connection()
    with conn.cursor() as cur:
        cur.execute(
            'INSERT INTO items (owner_user_id, name, description) VALUES (%s, %s, %s)',
            (owner_user_id, name, description),
        )
    conn.commit()
    conn.close()


def delete_item_for_user(item_id, owner_user_id):
    conn = get_data_connection()
    with conn.cursor() as cur:
        cur.execute(
            'DELETE FROM items WHERE id = %s AND owner_user_id = %s',
            (item_id, owner_user_id),
        )
    conn.commit()
    conn.close()


def get_all_items_for_admin():
    conn = get_data_connection()
    with conn.cursor() as cur:
        cur.execute(
            '''
            SELECT i.*, u.username, u.email
            FROM items i
            JOIN auth_db.users u ON u.id = i.owner_user_id
            ORDER BY i.id DESC
            '''
        )
        items = cur.fetchall()
    conn.close()
    return items
