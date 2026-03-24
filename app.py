"""
EMS - Employee Management System
Flask Application Entry Point — MySQL / WAMP Edition
"""
from flask import Flask
from database.db import init_db
from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.employee import employee_bp
from routes.api import api_bp
import os

def create_app():
    app = Flask(__name__, template_folder='templates', static_folder='static')

    # ── Core config ───────────────────────────────────────────────────────
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'ems-secret-key-change-in-prod')

    # ── MySQL / WAMP config  ──────────────────────────────────────────────
    #    Change these to match your WAMP MySQL setup
    app.config['DB_HOST']     = os.environ.get('DB_HOST',     'localhost')
    app.config['DB_PORT']     = int(os.environ.get('DB_PORT', 3306))
    app.config['DB_USER']     = os.environ.get('DB_USER',     'root')
    app.config['DB_PASSWORD'] = os.environ.get('DB_PASSWORD', '')        # WAMP default = blank
    app.config['DB_NAME']     = os.environ.get('DB_NAME',     'ems_db')
    app.config['DEBUG']       = True

    # ── Init DB ───────────────────────────────────────────────────────────
    with app.app_context():
        init_db()

    # ── Blueprints ────────────────────────────────────────────────────────
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp,    url_prefix='/admin')
    app.register_blueprint(employee_bp, url_prefix='/employee')
    app.register_blueprint(api_bp,      url_prefix='/api')

    return app


if __name__ == '__main__':
    app = create_app()
    print("\n" + "="*60)
    print("  EMS - Employee Management System  (MySQL / WAMP)")
    print("  URL  : http://localhost:5000")
    print("  DB   : MySQL → ems_db  (WAMP)")
    print("  Admin: admin@ems.com  /  password")
    print("  Emp  : john.doe@example.com  /  password")
    print("="*60 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)
