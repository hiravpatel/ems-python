"""Authentication routes"""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from database.db import get_db
from utils.auth import verify_password
from utils.db_helpers import fetchone

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('admin.dashboard') if session.get('role')=='admin' else url_for('employee.dashboard'))
    return redirect(url_for('auth.login'))


@auth_bp.route('/login', methods=['GET','POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('auth.index'))

    if request.method == 'POST':
        email    = request.form.get('email','').strip().lower()
        password = request.form.get('password','')

        if not email or not password:
            flash('Email and password are required.', 'danger')
            return render_template('auth/login.html', email=email)

        db   = get_db()
        user = fetchone(db, "SELECT * FROM users WHERE email=%s AND is_active=1", (email,))

        if not user or not verify_password(password, user['password_hash']):
            flash('Invalid email or password.', 'danger')
            return render_template('auth/login.html', email=email)

        with db.cursor() as cur:
            cur.execute("UPDATE users SET last_login=NOW() WHERE id=%s", (user['id'],))
        db.commit()

        session.clear()
        session['user_id'] = user['id']
        session['email']   = user['email']
        session['role']    = user['role']

        if user['role'] == 'admin':
            session['name']        = 'Admin User'
            session['employee_id'] = 'ADM-001'
            session['emp_db_id']   = None
            return redirect(url_for('admin.dashboard'))
        else:
            emp = fetchone(db,
                "SELECT e.*, d.name AS dept_name FROM employees e "
                "LEFT JOIN departments d ON e.department_id=d.id "
                "WHERE e.user_id=%s", (user['id'],))
            if emp:
                session['name']        = f"{emp['first_name']} {emp['last_name']}"
                session['employee_id'] = emp['employee_id']
                session['emp_db_id']   = emp['id']
            return redirect(url_for('employee.dashboard'))

    return render_template('auth/login.html', email='')


@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))
