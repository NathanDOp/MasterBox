import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for
import psycopg2
from psycopg2.extras import RealDictCursor

app = Flask(__name__)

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
    except Exception:
        conn = sqlite3.connect('masterbox.db')
        conn.row_factory = sqlite3.Row
        return conn


def init_db():
    conn = get_db_connection()
    if isinstance(conn, psycopg2.extensions.connection):
        with conn.cursor() as cur:
            cur.execute('''
                CREATE TABLE IF NOT EXISTS items (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    description TEXT NOT NULL
                )
            ''')
        conn.commit()
    else:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT NOT NULL
            )
        ''')
        conn.commit()
    conn.close()


@app.before_request
def ensure_db():
    init_db()


@app.route('/')
def welcome():
    conn = get_db_connection()
    if isinstance(conn, psycopg2.extensions.connection):
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM items ORDER BY id DESC')
            items = cur.fetchall()
    else:
        items = conn.execute('SELECT * FROM items ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('dashboard.html', items=items)


@app.route('/add', methods=['GET', 'POST'])
def add_item():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()

        if name and description:
            conn = get_db_connection()
            if isinstance(conn, psycopg2.extensions.connection):
                with conn.cursor() as cur:
                    cur.execute(
                        'INSERT INTO items (name, description) VALUES (%s, %s)',
                        (name, description),
                    )
                conn.commit()
            else:
                conn.execute(
                    'INSERT INTO items (name, description) VALUES (?, ?)',
                    (name, description),
                )
                conn.commit()
            conn.close()

        return redirect(url_for('welcome'))

    return render_template('dashboard.html', items=[])


@app.route('/delete/<int:item_id>', methods=['POST'])
def delete_item(item_id):
    conn = get_db_connection()
    if isinstance(conn, psycopg2.extensions.connection):
        with conn.cursor() as cur:
            cur.execute('DELETE FROM items WHERE id = %s', (item_id,))
        conn.commit()
    else:
        conn.execute('DELETE FROM items WHERE id = ?', (item_id,))
        conn.commit()
    conn.close()
    return redirect(url_for('welcome'))


if __name__ == '__main__':
    app.run(debug=True)
