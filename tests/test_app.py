import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from welcome import app


def test_homepage_renders():
    client = app.test_client()
    response = client.get('/')
    assert response.status_code == 200
    assert b'MasterBox Dashboard' in response.data
