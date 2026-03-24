"""
Authentication utilities - password hashing and JWT tokens
"""
import hashlib
import hmac
import os
import jwt
import datetime
from functools import wraps
from flask import session, redirect, url_for, flash, request, jsonify


SECRET_KEY = os.environ.get('SECRET_KEY', 'ems-super-secret-key-2024-change-in-prod')


def hash_password(password: str) -> str:
    """Hash password using PBKDF2-HMAC-SHA256"""
    salt = os.urandom(32)
    key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return salt.hex() + ':' + key.hex()


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify password against stored hash"""
    try:
        salt_hex, key_hex = stored_hash.split(':')
        salt = bytes.fromhex(salt_hex)
        key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
        return hmac.compare_digest(key.hex(), key_hex)
    except Exception:
        return False


def login_required(f):
    """Decorator: require login"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """Decorator: require admin role"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in.', 'warning')
            return redirect(url_for('auth.login'))
        if session.get('role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('employee.dashboard'))
        return f(*args, **kwargs)
    return decorated


def employee_required(f):
    """Decorator: require employee or admin role"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def get_current_user():
    """Return current session user info"""
    return {
        'id': session.get('user_id'),
        'email': session.get('email'),
        'role': session.get('role'),
        'name': session.get('name'),
        'employee_id': session.get('employee_id'),
        'emp_db_id': session.get('emp_db_id'),
    }
