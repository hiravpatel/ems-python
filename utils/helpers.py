"""
General helper utilities  — MySQL / PyMySQL edition
PyMySQL DictCursor already returns plain dicts, so row_to_dict / rows_to_dicts
are simple pass-throughs kept for API compatibility.
"""
import datetime


def get_month_name(month: int) -> str:
    return datetime.date(2000, month, 1).strftime('%B')


def format_date(date_str) -> str:
    if not date_str:
        return '—'
    try:
        if isinstance(date_str, (datetime.date, datetime.datetime)):
            return date_str.strftime('%d %b %Y')
        d = datetime.datetime.strptime(str(date_str)[:10], '%Y-%m-%d')
        return d.strftime('%d %b %Y')
    except Exception:
        return str(date_str)


def calculate_days(start: str, end: str) -> int:
    try:
        s = datetime.datetime.strptime(start, '%Y-%m-%d').date()
        e = datetime.datetime.strptime(end,   '%Y-%m-%d').date()
        return max(1, (e - s).days + 1)
    except Exception:
        return 1


def get_current_month_year():
    now = datetime.datetime.now()
    return now.month, now.year


def next_employee_id(db) -> str:
    """Works with PyMySQL DictCursor connection"""
    with db.cursor() as cur:
        cur.execute("SELECT MAX(CAST(SUBSTRING(employee_id, 5) AS UNSIGNED)) AS mx FROM employees")
        row = cur.fetchone()
        next_num = (row['mx'] or 0) + 1
    return f"EMP-{next_num:03d}"


def attendance_summary(db, employee_db_id: int, month: int = None, year: int = None):
    """Return dict with present / absent / leave / half_day counts"""
    if not month:
        now = datetime.datetime.now()
        month, year = now.month, now.year
    prefix = f"{year}-{month:02d}"
    with db.cursor() as cur:
        cur.execute("""
            SELECT status, COUNT(*) AS cnt
            FROM attendance
            WHERE employee_id=%s AND date LIKE %s
            GROUP BY status
        """, (employee_db_id, f"{prefix}%"))
        rows = cur.fetchall()
    result = {'present': 0, 'absent': 0, 'leave': 0, 'half_day': 0}
    for row in rows:
        if row['status'] in result:
            result[row['status']] = row['cnt']
    return result


# ── PyMySQL already returns dicts — these are kept for import compatibility ──
def row_to_dict(row):
    if row is None:
        return None
    return dict(row)   # already a dict from DictCursor, dict() is safe


def rows_to_dicts(rows):
    return [dict(r) for r in rows] if rows else []


def format_time(t) -> str:
    """
    Safely format a TIME value from MySQL.
    MySQL returns TIME columns as datetime.timedelta — not a string.
    """
    if t is None:
        return '—'
    try:
        if isinstance(t, datetime.timedelta):
            total = int(t.total_seconds())
            h = total // 3600
            m = (total % 3600) // 60
            return f"{h:02d}:{m:02d}"
        if isinstance(t, (datetime.time, datetime.datetime)):
            return t.strftime('%H:%M')
        return str(t)[:5]
    except Exception:
        return str(t)