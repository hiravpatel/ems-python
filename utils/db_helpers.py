"""
Thin wrappers so routes can call fetchone/fetchall/execute
without sprinkling cursor boilerplate everywhere.
"""

def fetchone(db, sql, params=()):
    with db.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()

def fetchall(db, sql, params=()):
    with db.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()

def execute(db, sql, params=()):
    with db.cursor() as cur:
        cur.execute(sql, params)
    db.commit()

def fetchone_val(db, sql, params=()):
    """Return the first value of the first row (scalar)."""
    row = fetchone(db, sql, params)
    if row is None:
        return None
    return list(row.values())[0]

import decimal

def to_float(rows):
    """
    Recursively convert decimal.Decimal values in a list of dicts to float.
    Call this on any fetchall/fetchone result that contains DECIMAL columns.
    """
    if isinstance(rows, list):
        return [_convert(r) for r in rows]
    return _convert(rows)

def _convert(row):
    if row is None:
        return None
    return {
        k: float(v) if isinstance(v, decimal.Decimal) else v
        for k, v in row.items()
    }