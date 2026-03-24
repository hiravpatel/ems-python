"""API routes"""
from flask import Blueprint, jsonify, request, Response
from database.db import get_db
from utils.auth import admin_required
from utils.helpers import get_month_name
from utils.db_helpers import fetchone, fetchall, fetchone_val
from utils.pdf_gen import generate_salary_slip_pdf
import datetime

api_bp = Blueprint('api', __name__)


@api_bp.route('/stats')
@admin_required
def stats():
    db  = get_db()
    now = datetime.datetime.now()
    return jsonify({
        'total_employees':  fetchone_val(db,"SELECT COUNT(*) FROM employees"),
        'active_employees': fetchone_val(db,"SELECT COUNT(*) FROM employees WHERE status='active'"),
        'departments':      fetchone_val(db,"SELECT COUNT(*) FROM departments"),
        'monthly_payroll':  fetchone_val(db,"SELECT COALESCE(SUM(net_salary),0) FROM payroll WHERE month=%s AND year=%s",(now.month,now.year)) or 0,
        'pending_leaves':   fetchone_val(db,"SELECT COUNT(*) FROM leave_requests WHERE status='pending'") or 0,
    })


@api_bp.route('/payroll/<int:pay_id>/slip')
@admin_required
def admin_download_slip(pay_id):
    db  = get_db()
    pay = fetchone(db,"SELECT * FROM payroll WHERE id=%s",(pay_id,))
    if not pay: return jsonify({'error':'Not found'}),404
    emp = fetchone(db,"SELECT e.*,d.name AS dept_name FROM employees e LEFT JOIN departments d ON e.department_id=d.id WHERE e.id=%s",(pay['employee_id'],))
    pdf_bytes  = generate_salary_slip_pdf(emp, pay)
    month_name = get_month_name(pay['month'])
    filename   = f"Salary_Slip_{emp['employee_id']}_{month_name}_{pay['year']}.pdf"
    return Response(pdf_bytes, mimetype='application/pdf',
                    headers={'Content-Disposition':f'attachment; filename="{filename}"'})


@api_bp.route('/departments')
def departments():
    return jsonify(fetchall(get_db(),"SELECT * FROM departments ORDER BY name"))


@api_bp.route('/employees/search')
@admin_required
def search_employees():
    q = request.args.get('q','')
    return jsonify(fetchall(get_db(),"""
        SELECT e.id,e.employee_id,e.first_name,e.last_name,e.email,e.position,e.status,d.name AS dept_name
        FROM employees e LEFT JOIN departments d ON e.department_id=d.id
        WHERE CONCAT(e.first_name,' ',e.last_name) LIKE %s OR e.email LIKE %s LIMIT 10""",
        (f'%{q}%',f'%{q}%')))
