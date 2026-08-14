import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from welcome import app, get_db_connection


def test_homepage_renders():
    client = app.test_client()
    response = client.get('/')
    assert response.status_code == 200
    assert b'MasterBox Dashboard' in response.data


def test_postgres_only_no_sqlite_fallback(monkeypatch):
    def fail_connect(*args, **kwargs):
        raise RuntimeError('Postgres unavailable')

    monkeypatch.setattr('welcome.psycopg2.connect', fail_connect)

    with pytest.raises(RuntimeError, match='Postgres unavailable'):
        get_db_connection()
