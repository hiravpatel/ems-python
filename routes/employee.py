"""Employee self-service routes"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, Response
from database.db import get_db
from utils.auth import employee_required, get_current_user
from utils.helpers import format_date, format_time, get_month_name, calculate_days, attendance_summary
from utils.db_helpers import fetchone, fetchall, execute, fetchone_val
from utils.pdf_gen import generate_salary_slip_pdf
from utils.db_helpers import fetchone, fetchall, execute, fetchone_val, to_float

import datetime, calendar

employee_bp = Blueprint('employee', __name__)


def _get_employee(db):
    eid = session.get('emp_db_id')
    if not eid: return None
    return fetchone(db,
        "SELECT e.*,d.name AS dept_name FROM employees e "
        "LEFT JOIN departments d ON e.department_id=d.id WHERE e.id=%s", (eid,))


@employee_bp.route('/dashboard')
@employee_required
def dashboard():
    db  = get_db()
    emp = _get_employee(db)
    if not emp:
        flash('Employee record not found.','danger')
        return redirect(url_for('auth.logout'))
    now        = datetime.datetime.now()
    latest_pay = fetchone(db,"SELECT * FROM payroll WHERE employee_id=%s ORDER BY year DESC,month DESC LIMIT 1",(emp['id'],))
    pay_history= fetchall(db,"SELECT * FROM payroll WHERE employee_id=%s ORDER BY year DESC,month DESC LIMIT 6",(emp['id'],))
    att        = attendance_summary(db, emp['id'], now.month, now.year)
    today_att  = fetchone(db,"SELECT * FROM attendance WHERE employee_id=%s AND date=CURDATE()",(emp['id'],))
    try:
        join  = emp['join_date'] if isinstance(emp['join_date'], datetime.date) else datetime.datetime.strptime(str(emp['join_date'])[:10],'%Y-%m-%d').date()
        years = max(0, round((datetime.date.today()-join).days/365,1))
    except Exception:
        years = 0
    used_leaves  = fetchone_val(db,"SELECT COALESCE(SUM(days),0) FROM leave_requests WHERE employee_id=%s AND status='approved' AND YEAR(start_date)=%s",(emp['id'],now.year)) or 0
    leave_balance= max(0, 20-int(used_leaves))
    pending_leaves=fetchone_val(db,"SELECT COUNT(*) FROM leave_requests WHERE employee_id=%s AND status='pending'",(emp['id'],)) or 0
    return render_template('employee/dashboard.html',
        emp=emp, latest_pay=latest_pay, pay_history=pay_history,
        att=att, today_att=today_att, years=years,
        leave_balance=leave_balance, pending_leaves=pending_leaves,
        current_user=get_current_user(), format_date=format_date, format_time=format_time,
        get_month_name=get_month_name, now=now)


@employee_bp.route('/attendance')
@employee_required
def attendance():
    db  = get_db()
    emp = _get_employee(db)
    now = datetime.datetime.now()
    month = int(request.args.get('month', now.month))
    year  = int(request.args.get('year',  now.year))
    records   = fetchall(db,"SELECT * FROM attendance WHERE employee_id=%s AND DATE_FORMAT(date,'%%Y-%%m')=%s ORDER BY date DESC",
                         (emp['id'], f"{year}-{month:02d}"))
    today_att = fetchone(db,"SELECT * FROM attendance WHERE employee_id=%s AND date=CURDATE()",(emp['id'],))
    att       = attendance_summary(db, emp['id'], month, year)
    cal_data  = calendar.monthcalendar(year, month)
    att_map   = {str(r['date']): r['status'] for r in records}
    return render_template('employee/attendance.html',
        emp=emp, records=records, today_att=today_att, att=att,
        cal=cal_data, att_map=att_map, month=month, year=year, now=now,
        get_month_name=get_month_name, format_date=format_date, format_time=format_time,
        current_user=get_current_user())


@employee_bp.route('/attendance/clock-in', methods=['POST'])
@employee_required
def clock_in():
    db    = get_db()
    emp   = _get_employee(db)
    today = datetime.date.today().isoformat()
    now_t = datetime.datetime.now().strftime('%H:%M:%S')
    existing = fetchone(db,"SELECT * FROM attendance WHERE employee_id=%s AND date=%s",(emp['id'],today))
    if existing and existing['clock_in']:
        flash('Already clocked in today.','warning')
    else:
        execute(db,"""INSERT INTO attendance (employee_id,date,clock_in,status)
            VALUES (%s,%s,%s,'present')
            ON DUPLICATE KEY UPDATE clock_in=%s, status='present'""",
            (emp['id'],today,now_t,now_t))
        flash(f"Clocked in at {now_t[:5]}. Have a great day!",'success')
    return redirect(url_for('employee.attendance'))


@employee_bp.route('/attendance/clock-out', methods=['POST'])
@employee_required
def clock_out():
    db    = get_db()
    emp   = _get_employee(db)
    today = datetime.date.today().isoformat()
    now_t = datetime.datetime.now().strftime('%H:%M:%S')
    record = fetchone(db,"SELECT * FROM attendance WHERE employee_id=%s AND date=%s",(emp['id'],today))
    if not record or not record['clock_in']:
        flash('You must clock in first.','warning')
    elif record['clock_out']:
        flash('Already clocked out today.','warning')
    else:
        # MySQL returns TIME as timedelta; convert both to total seconds
        if isinstance(record['clock_in'], datetime.timedelta):
            ci_secs = int(record['clock_in'].total_seconds())
        else:
            t = datetime.datetime.strptime(str(record['clock_in'])[:8], '%H:%M:%S')
            ci_secs = t.hour*3600 + t.minute*60 + t.second
        co_t    = datetime.datetime.strptime(now_t, '%H:%M:%S')
        co_secs = co_t.hour*3600 + co_t.minute*60 + co_t.second
        hours   = round(max(0, co_secs - ci_secs) / 3600, 2)
        execute(db,"UPDATE attendance SET clock_out=%s,hours_worked=%s WHERE employee_id=%s AND date=%s",
                (now_t,hours,emp['id'],today))
        flash(f"Clocked out at {now_t[:5]}. Worked {hours:.1f} hrs today.",'success')
    return redirect(url_for('employee.attendance'))


@employee_bp.route('/payroll')
@employee_required
def payroll():
    db  = get_db()
    emp = _get_employee(db)
    records = fetchall(db,"SELECT * FROM payroll WHERE employee_id=%s ORDER BY year DESC,month DESC",(emp['id'],))
    return render_template('employee/payroll.html',
        emp=emp, records=records, get_month_name=get_month_name,
        format_date=format_date, current_user=get_current_user())


@employee_bp.route('/payroll/<int:pay_id>/slip')
@employee_required
def download_slip(pay_id):
    db  = get_db()
    emp = _get_employee(db)
    pay = fetchone(db,"SELECT * FROM payroll WHERE id=%s AND employee_id=%s",(pay_id,emp['id']))
    if not pay:
        flash('Salary slip not found.','danger')
        return redirect(url_for('employee.payroll'))
    pdf_bytes = generate_salary_slip_pdf(emp, pay)
    month_name= get_month_name(pay['month'])
    filename  = f"Salary_Slip_{emp['employee_id']}_{month_name}_{pay['year']}.pdf"
    return Response(pdf_bytes, mimetype='application/pdf',
                    headers={'Content-Disposition': f'attachment; filename="{filename}"'})


@employee_bp.route('/leave')
@employee_required
def leave():
    db  = get_db()
    emp = _get_employee(db)
    records      = fetchall(db,"SELECT * FROM leave_requests WHERE employee_id=%s ORDER BY created_at DESC",(emp['id'],))
    used_leaves  = fetchone_val(db,"SELECT COALESCE(SUM(days),0) FROM leave_requests WHERE employee_id=%s AND status='approved' AND YEAR(start_date)=%s",
                               (emp['id'],datetime.datetime.now().year)) or 0
    leave_balance= max(0,20-int(used_leaves))
    return render_template('employee/leave.html',
        emp=emp, records=records, leave_balance=leave_balance,
        format_date=format_date, current_user=get_current_user())


@employee_bp.route('/leave/request', methods=['POST'])
@employee_required
def request_leave():
    db  = get_db()
    emp = _get_employee(db)
    lt  = request.form['leave_type']
    sd  = request.form['start_date']
    ed  = request.form['end_date']
    reason = request.form['reason'].strip()
    if not all([lt,sd,ed,reason]):
        flash('All fields are required.','danger')
        return redirect(url_for('employee.leave'))
    days = calculate_days(sd,ed)
    execute(db,"INSERT INTO leave_requests (employee_id,leave_type,start_date,end_date,days,reason) VALUES (%s,%s,%s,%s,%s,%s)",
            (emp['id'],lt,sd,ed,days,reason))
    flash(f'Leave request submitted for {days} day(s). Pending admin approval.','success')
    return redirect(url_for('employee.leave'))


@employee_bp.route('/profile')
@employee_required
def profile():
    db  = get_db()
    emp = _get_employee(db)
    return render_template('employee/profile.html',
        emp=emp, format_date=format_date, current_user=get_current_user())