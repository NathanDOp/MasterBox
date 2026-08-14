import os
import re
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, abort
from werkzeug.security import check_password_hash, generate_password_hash

from auth_db import (
    create_session_for_user,
    create_user,
    delete_session,
    get_all_users,
    get_user_by_email,
    get_user_by_id,
    get_user_by_username,
    get_user_for_session_token,
    increment_failed_attempts,
    init_auth_database,
    is_user_locked,
    reset_failed_attempts,
    update_user_role,
)
from data_db import (
    create_item,
    delete_item_for_user,
    get_all_items_for_admin,
    get_item_for_user,
    get_user_items,
    init_data_database,
)

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'change-me-in-production')

EMAIL_RE = re.compile(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user_id = session.get('user_id')
        if user_id is None:
            return redirect(url_for('login'))
        user = get_user_by_id(user_id)
        if user is None:
            session.clear()
            return redirect(url_for('login'))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user_id = session.get('user_id')
        if user_id is None:
            return redirect(url_for('login'))
        user = get_user_by_id(user_id)
        if user is None or user['role'] not in ('admin', 'moderator'):
            abort(403)
        return view(*args, **kwargs)

    return wrapped


@app.before_request
def ensure_db():
    init_auth_database()
    init_data_database()


@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return redirect(url_for('dashboard'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = get_user_by_username(username)
        if user is None:
            return render_template('login.html', error='Invalid username or password.')

        if is_user_locked(user['id']):
            return render_template('login.html', error='This account is locked for 15 minutes due to too many failed login attempts.')

        if check_password_hash(user['password_hash'], password):
            reset_failed_attempts(user['id'])
            session['user_id'] = user['id']
            return redirect(url_for('dashboard'))

        increment_failed_attempts(user['id'])
        remaining = 5 - (user['failed_attempts'] + 1)
        if remaining <= 0:
            return render_template('login.html', error='Too many failed attempts. This account is locked for 15 minutes.')
        return render_template('login.html', error=f'Invalid username or password. {remaining} attempts remaining.')

    return render_template('login.html', error=None)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not email or not username or not password or not confirm_password:
            return render_template('register.html', error='Email, username, password, and confirmation are required.')

        if not EMAIL_RE.match(email):
            return render_template('register.html', error='Please enter a valid email address.')

        if get_user_by_email(email):
            return render_template('register.html', error='That email address is already registered.')

        if get_user_by_username(username):
            return render_template('register.html', error='Username already exists.')

        if password != confirm_password:
            return render_template('register.html', error='Passwords do not match. Please retype them correctly.')

        create_user(email, username, generate_password_hash(password), 'user')
        return redirect(url_for('login'))

    return render_template('register.html', error=None)


@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    user = get_user_by_id(session['user_id'])
    items = get_user_items(user['id'])
    return render_template('dashboard.html', items=items, username=user['username'], role=user['role'])


@app.route('/add', methods=['GET', 'POST'])
@login_required
def add_item():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()

        if name and description:
            create_item(session['user_id'], name, description)

        return redirect(url_for('dashboard'))

    current_user = get_user_by_id(session['user_id'])
    return render_template(
        'dashboard.html',
        items=[],
        username=current_user['username'],
        role=current_user['role'],
    )


@app.route('/delete/<int:item_id>', methods=['POST'])
@login_required
def delete_item(item_id):
    if get_item_for_user(item_id, session['user_id']) is None:
        abort(403)
    delete_item_for_user(item_id, session['user_id'])
    return redirect(url_for('dashboard'))


@app.route('/admin/users')
@admin_required
def admin_users():
    users = get_all_users()
    return render_template('admin_users.html', users=users)


@app.route('/admin/items')
@admin_required
def admin_items():
    items = get_all_items_for_admin()
    return render_template('admin_items.html', items=items)


@app.route('/admin/user/<int:user_id>/role', methods=['POST'])
@admin_required
def set_user_role(user_id):
    target = get_user_by_id(user_id)
    if target is None:
        abort(404)

    current = get_user_by_id(session['user_id'])
    if current['role'] == 'moderator' and target['role'] == 'admin':
        abort(403)

    new_role = request.form.get('role', 'user')
    if new_role not in ('user', 'moderator', 'admin'):
        abort(400)

    if current['role'] == 'moderator' and new_role == 'admin':
        abort(403)

    update_user_role(user_id, new_role)
    return redirect(url_for('admin_users'))


if __name__ == '__main__':
    app.run(debug=False)
