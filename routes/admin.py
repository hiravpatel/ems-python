"""Admin routes"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from database.db import get_db
from utils.auth import admin_required, get_current_user, hash_password
from utils.helpers import format_date, format_time, get_month_name, calculate_days, next_employee_id
from utils.db_helpers import fetchone, fetchall, execute, fetchone_val
import datetime

admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    db = get_db()
    now = datetime.datetime.now()
    total_emp   = fetchone_val(db, "SELECT COUNT(*) FROM employees")
    active_emp  = fetchone_val(db, "SELECT COUNT(*) FROM employees WHERE status='active'")
    dept_count  = fetchone_val(db, "SELECT COUNT(*) FROM departments")
    payroll_sum = fetchone_val(db, "SELECT COALESCE(SUM(net_salary),0) FROM payroll WHERE month=%s AND year=%s",
                               (now.month, now.year)) or 0
    recent_emps   = fetchall(db, "SELECT e.*,d.name AS dept_name FROM employees e LEFT JOIN departments d ON e.department_id=d.id ORDER BY e.created_at DESC LIMIT 5")
    pending_leaves= fetchone_val(db, "SELECT COUNT(*) FROM leave_requests WHERE status='pending'") or 0
    dept_stats    = fetchall(db, "SELECT d.name,COUNT(e.id) AS emp_count FROM departments d LEFT JOIN employees e ON d.id=e.department_id AND e.status='active' GROUP BY d.id ORDER BY emp_count DESC")
    today_att     = fetchall(db, """
        SELECT e.first_name,e.last_name,d.name AS dept_name,
               a.clock_in,a.clock_out,a.hours_worked,COALESCE(a.status,'absent') AS status
        FROM employees e
        LEFT JOIN departments d ON e.department_id=d.id
        LEFT JOIN attendance a ON e.id=a.employee_id AND a.date=CURDATE()
        WHERE e.status='active' LIMIT 10""")
    return render_template('admin/dashboard.html',
        total_emp=total_emp, active_emp=active_emp, dept_count=dept_count,
        payroll_sum=payroll_sum, recent_emps=recent_emps, pending_leaves=pending_leaves,
        dept_stats=dept_stats, today_att=today_att,
        current_user=get_current_user(), format_date=format_date, format_time=format_time)


@admin_bp.route('/employees')
@admin_required
def employees():
    db = get_db()
    search      = request.args.get('search','')
    dept_filter = request.args.get('dept','')
    stat_filter = request.args.get('status','')
    page        = int(request.args.get('page',1))
    per_page    = 10

    where, params = ["1=1"], []
    if search:
        where.append("(CONCAT(e.first_name,' ',e.last_name) LIKE %s OR e.email LIKE %s OR e.employee_id LIKE %s)")
        params += [f'%{search}%']*3
    if dept_filter:
        where.append("d.name=%s"); params.append(dept_filter)
    if stat_filter:
        where.append("e.status=%s"); params.append(stat_filter)

    w = " AND ".join(where)
    base = f"FROM employees e LEFT JOIN departments d ON e.department_id=d.id WHERE {w}"
    total   = fetchone_val(db, f"SELECT COUNT(*) {base}", params) or 0
    emps    = fetchall(db, f"SELECT e.*,d.name AS dept_name {base} ORDER BY e.created_at DESC LIMIT %s OFFSET %s",
                       params + [per_page, (page-1)*per_page])
    depts   = fetchall(db, "SELECT * FROM departments ORDER BY name")
    return render_template('admin/employees.html',
        emps=emps, depts=depts, total=total, page=page,
        total_pages=max(1,(total+per_page-1)//per_page), per_page=per_page,
        search=search, dept_filter=dept_filter, status_filter=stat_filter,
        current_user=get_current_user(), format_date=format_date, format_time=format_time)


@admin_bp.route('/employees/add', methods=['GET','POST'])
@admin_required
def add_employee():
    db    = get_db()
    depts = fetchall(db, "SELECT * FROM departments ORDER BY name")
    if request.method == 'POST':
        fn      = request.form['first_name'].strip()
        ln      = request.form['last_name'].strip()
        email   = request.form['email'].strip().lower()
        phone   = request.form.get('phone','').strip()
        dept_id = request.form['department_id']
        pos     = request.form['position'].strip()
        sal     = float(request.form['salary'])
        jd      = request.form['join_date']
        status  = request.form.get('status','active')

        if fetchone(db, "SELECT id FROM employees WHERE email=%s", (email,)):
            flash('An employee with this email already exists.','danger')
            return render_template('admin/add_employee.html', depts=depts, current_user=get_current_user())

        pw_hash = hash_password('password')
        execute(db, "INSERT INTO users (email,password_hash,role) VALUES (%s,%s,'employee')", (email,pw_hash))
        uid    = fetchone_val(db, "SELECT id FROM users WHERE email=%s", (email,))
        emp_id = next_employee_id(db)
        execute(db, """INSERT INTO employees
            (employee_id,user_id,first_name,last_name,email,phone,department_id,position,salary,join_date,status)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (emp_id,uid,fn,ln,email,phone,dept_id,pos,sal,jd,status))
        flash(f'{fn} {ln} ({emp_id}) added! Login: {email} / password','success')
        return redirect(url_for('admin.employees'))
    return render_template('admin/add_employee.html', depts=depts, current_user=get_current_user())


@admin_bp.route('/employees/<int:emp_id>')
@admin_required
def view_employee(emp_id):
    db  = get_db()
    emp = fetchone(db, "SELECT e.*,d.name AS dept_name FROM employees e LEFT JOIN departments d ON e.department_id=d.id WHERE e.id=%s", (emp_id,))
    if not emp:
        flash('Employee not found.','danger'); return redirect(url_for('admin.employees'))
    payroll      = fetchall(db, "SELECT * FROM payroll WHERE employee_id=%s ORDER BY year DESC,month DESC LIMIT 6", (emp_id,))
    leave_history= fetchall(db, "SELECT * FROM leave_requests WHERE employee_id=%s ORDER BY created_at DESC LIMIT 5", (emp_id,))
    att_rows     = fetchall(db, "SELECT status,COUNT(*) AS cnt FROM attendance WHERE employee_id=%s GROUP BY status", (emp_id,))
    att = {r['status']: r['cnt'] for r in att_rows}
    return render_template('admin/view_employee.html',
        emp=emp, payroll=payroll, leave_history=leave_history, att=att,
        current_user=get_current_user(), format_date=format_date, get_month_name=get_month_name)


@admin_bp.route('/employees/<int:emp_id>/edit', methods=['GET','POST'])
@admin_required
def edit_employee(emp_id):
    db  = get_db()
    emp = fetchone(db, "SELECT * FROM employees WHERE id=%s", (emp_id,))
    if not emp:
        flash('Employee not found.','danger'); return redirect(url_for('admin.employees'))
    depts = fetchall(db, "SELECT * FROM departments ORDER BY name")
    if request.method == 'POST':
        execute(db, """UPDATE employees SET first_name=%s,last_name=%s,phone=%s,
            department_id=%s,position=%s,salary=%s,join_date=%s,status=%s WHERE id=%s""",
            (request.form['first_name'],request.form['last_name'],request.form.get('phone',''),
             request.form['department_id'],request.form['position'],
             float(request.form['salary']),request.form['join_date'],
             request.form['status'],emp_id))
        flash('Employee updated.','success')
        return redirect(url_for('admin.view_employee', emp_id=emp_id))
    return render_template('admin/edit_employee.html', emp=emp, depts=depts, current_user=get_current_user())


@admin_bp.route('/employees/<int:emp_id>/delete', methods=['POST'])
@admin_required
def delete_employee(emp_id):
    execute(get_db(), "UPDATE employees SET status='inactive' WHERE id=%s", (emp_id,))
    flash('Employee deactivated.','success')
    return redirect(url_for('admin.employees'))


# ── ATTENDANCE ───────────────────────────────────────────────────────────────
@admin_bp.route('/attendance')
@admin_required
def attendance():
    db          = get_db()
    date_filter = request.args.get('date', datetime.date.today().isoformat())
    dept_filter = request.args.get('dept','')
    where,params= ["e.status='active'"], [date_filter]
    if dept_filter:
        where.append("d.name=%s"); params.append(dept_filter)
    w = " AND ".join(where)
    records = fetchall(db, f"""
        SELECT e.first_name,e.last_name,e.employee_id,d.name AS dept_name,
               a.clock_in,a.clock_out,a.hours_worked,COALESCE(a.status,'absent') AS status
        FROM employees e
        LEFT JOIN departments d ON e.department_id=d.id
        LEFT JOIN attendance a ON e.id=a.employee_id AND a.date=%s
        WHERE {w} ORDER BY e.first_name""", params)
    depts   = fetchall(db, "SELECT * FROM departments ORDER BY name")
    present = sum(1 for r in records if r['status']=='present')
    absent  = sum(1 for r in records if r['status']=='absent')
    on_leave= sum(1 for r in records if r['status']=='leave')
    return render_template('admin/attendance.html',
        records=records, depts=depts, date_filter=date_filter, dept_filter=dept_filter,
        present=present, absent=absent, on_leave=on_leave, current_user=get_current_user(), format_time=format_time)


# ── PAYROLL ──────────────────────────────────────────────────────────────────
@admin_bp.route('/payroll')
@admin_required
def payroll():
    db  = get_db()
    now = datetime.datetime.now()
    month = int(request.args.get('month', now.month))
    year  = int(request.args.get('year',  now.year))
    records = fetchall(db, """
        SELECT p.*,e.first_name,e.last_name,e.employee_id,d.name AS dept_name
        FROM payroll p JOIN employees e ON p.employee_id=e.id
        LEFT JOIN departments d ON e.department_id=d.id
        WHERE p.month=%s AND p.year=%s ORDER BY e.first_name""", (month,year))
    total_paid    = sum(r['net_salary'] for r in records if r['status']=='paid')
    total_pending = sum(r['net_salary'] for r in records if r['status']=='pending')
    return render_template('admin/payroll.html',
        records=records, month=month, year=year,
        total_paid=total_paid, total_pending=total_pending,
        get_month_name=get_month_name, current_user=get_current_user())


@admin_bp.route('/payroll/process', methods=['POST'])
@admin_required
def process_payroll():
    db    = get_db()
    month = int(request.form['month'])
    year  = int(request.form['year'])
    emps  = fetchall(db, "SELECT id,salary FROM employees WHERE status='active'")
    count = 0
    for emp in emps:
        if fetchone(db,"SELECT id FROM payroll WHERE employee_id=%s AND month=%s AND year=%s",
                    (emp['id'],month,year)):
            continue
        base=float(emp['salary']); allow=round(base*.10,2); deduct=round(base*.04,2)
        execute(db, """INSERT INTO payroll
            (employee_id,month,year,basic_salary,allowances,deductions,net_salary,status,processed_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,'pending',NOW())""",
            (emp['id'],month,year,base,allow,deduct,base+allow-deduct))
        count += 1
    flash(f'Payroll processed for {get_month_name(month)} {year}. {count} records generated.','success')
    return redirect(url_for('admin.payroll', month=month, year=year))


@admin_bp.route('/payroll/<int:pay_id>/mark-paid', methods=['POST'])
@admin_required
def mark_paid(pay_id):
    execute(get_db(), "UPDATE payroll SET status='paid',paid_at=NOW() WHERE id=%s", (pay_id,))
    return redirect(request.referrer or url_for('admin.payroll'))


# ── LEAVE ────────────────────────────────────────────────────────────────────
@admin_bp.route('/leave')
@admin_required
def leave():
    db            = get_db()
    status_filter = request.args.get('status','')
    where,params  = ["1=1"],[]
    if status_filter:
        where.append("lr.status=%s"); params.append(status_filter)
    w = " AND ".join(where)
    records = fetchall(db, f"""
        SELECT lr.*,e.first_name,e.last_name,e.employee_id,d.name AS dept_name
        FROM leave_requests lr JOIN employees e ON lr.employee_id=e.id
        LEFT JOIN departments d ON e.department_id=d.id
        WHERE {w} ORDER BY lr.created_at DESC""", params)
    pending_count = fetchone_val(db,"SELECT COUNT(*) FROM leave_requests WHERE status='pending'") or 0
    return render_template('admin/leave.html',
        records=records, status_filter=status_filter, pending_count=pending_count,
        format_date=format_date, current_user=get_current_user())


@admin_bp.route('/leave/<int:leave_id>/approve', methods=['POST'])
@admin_required
def approve_leave(leave_id):
    execute(get_db(), "UPDATE leave_requests SET status='approved',admin_remarks=%s,approved_by=%s WHERE id=%s",
            (request.form.get('remarks',''), session['user_id'], leave_id))
    flash('Leave approved.','success')
    return redirect(url_for('admin.leave'))


@admin_bp.route('/leave/<int:leave_id>/reject', methods=['POST'])
@admin_required
def reject_leave(leave_id):
    execute(get_db(), "UPDATE leave_requests SET status='rejected',admin_remarks=%s,approved_by=%s WHERE id=%s",
            (request.form.get('remarks',''), session['user_id'], leave_id))
    flash('Leave rejected.','info')
    return redirect(url_for('admin.leave'))