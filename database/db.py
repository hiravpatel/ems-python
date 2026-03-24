"""
Database module - MySQL via PyMySQL (WAMP Server)
"""
import pymysql
import pymysql.cursors
from flask import g, current_app


def get_db():
    if 'db' not in g:
        cfg = current_app.config
        g.db = pymysql.connect(
            host=cfg['DB_HOST'],
            port=cfg['DB_PORT'],
            user=cfg['DB_USER'],
            password=cfg['DB_PASSWORD'],
            database=cfg['DB_NAME'],
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False
        )
    return g.db


def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    current_app.teardown_appcontext(close_db)
    cfg = current_app.config
    conn = pymysql.connect(
        host=cfg['DB_HOST'],
        port=cfg['DB_PORT'],
        user=cfg['DB_USER'],
        password=cfg['DB_PASSWORD'],
        database=cfg['DB_NAME'],
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )
    _create_tables(conn)
    _seed_data(conn)
    conn.close()


def _create_tables(conn):
    statements = [
        """CREATE TABLE IF NOT EXISTS users (
            id            INT AUTO_INCREMENT PRIMARY KEY,
            email         VARCHAR(255) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            role          ENUM('admin','employee') NOT NULL DEFAULT 'employee',
            is_active     TINYINT(1) NOT NULL DEFAULT 1,
            created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_login    DATETIME
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        """CREATE TABLE IF NOT EXISTS departments (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            name        VARCHAR(100) NOT NULL UNIQUE,
            description TEXT,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        """CREATE TABLE IF NOT EXISTS employees (
            id            INT AUTO_INCREMENT PRIMARY KEY,
            employee_id   VARCHAR(20) NOT NULL UNIQUE,
            user_id       INT,
            first_name    VARCHAR(100) NOT NULL,
            last_name     VARCHAR(100) NOT NULL,
            email         VARCHAR(255) NOT NULL UNIQUE,
            phone         VARCHAR(30),
            department_id INT,
            position      VARCHAR(150) NOT NULL,
            salary        DECIMAL(12,2) NOT NULL DEFAULT 0,
            join_date     DATE NOT NULL,
            status        ENUM('active','inactive') NOT NULL DEFAULT 'active',
            created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at    DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id)       REFERENCES users(id)       ON DELETE SET NULL,
            FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE SET NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        """CREATE TABLE IF NOT EXISTS attendance (
            id           INT AUTO_INCREMENT PRIMARY KEY,
            employee_id  INT NOT NULL,
            date         DATE NOT NULL,
            clock_in     TIME,
            clock_out    TIME,
            hours_worked DECIMAL(5,2),
            status       ENUM('present','absent','leave','half_day') NOT NULL DEFAULT 'present',
            remarks      TEXT,
            UNIQUE KEY uq_emp_date (employee_id, date),
            FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        """CREATE TABLE IF NOT EXISTS payroll (
            id           INT AUTO_INCREMENT PRIMARY KEY,
            employee_id  INT NOT NULL,
            month        TINYINT NOT NULL,
            year         SMALLINT NOT NULL,
            basic_salary DECIMAL(12,2) NOT NULL,
            allowances   DECIMAL(12,2) DEFAULT 0,
            deductions   DECIMAL(12,2) DEFAULT 0,
            net_salary   DECIMAL(12,2) NOT NULL,
            status       ENUM('pending','paid') NOT NULL DEFAULT 'pending',
            processed_at DATETIME,
            paid_at      DATETIME,
            UNIQUE KEY uq_emp_month_year (employee_id, month, year),
            FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

        """CREATE TABLE IF NOT EXISTS leave_requests (
            id            INT AUTO_INCREMENT PRIMARY KEY,
            employee_id   INT NOT NULL,
            leave_type    ENUM('annual','sick','casual','maternity','unpaid') NOT NULL,
            start_date    DATE NOT NULL,
            end_date      DATE NOT NULL,
            days          INT NOT NULL,
            reason        TEXT NOT NULL,
            status        ENUM('pending','approved','rejected') NOT NULL DEFAULT 'pending',
            admin_remarks TEXT,
            approved_by   INT,
            created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at    DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
            FOREIGN KEY (approved_by) REFERENCES users(id)     ON DELETE SET NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"""
    ]
    with conn.cursor() as cur:
        for sql in statements:
            cur.execute(sql)
    print("  ✅ MySQL tables ready")


def _seed_data(conn):
    from utils.auth import hash_password
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) AS cnt FROM users")
        if cur.fetchone()['cnt'] > 0:
            print("  ℹ️  Data already exists — skipping seed")
            return

    print("  🌱 Seeding sample data...")
    with conn.cursor() as cur:
        depts = [
            ('Engineering','Software development'),('Marketing','Marketing and brand'),
            ('Finance','Financial operations'),('Human Resources','HR operations'),
            ('Operations','Business operations'),('Sales','Sales and development'),
            ('Design','UI/UX and creative'),('Legal','Legal and compliance'),
        ]
        cur.executemany("INSERT IGNORE INTO departments (name,description) VALUES (%s,%s)", depts)

        admin_hash = hash_password('password')
        cur.execute("INSERT IGNORE INTO users (email,password_hash,role) VALUES (%s,%s,'admin')",
                    ('admin@ems.com', admin_hash))
    conn.commit()

    with conn.cursor() as cur:
        cur.execute("SELECT name,id FROM departments")
        dept_ids = {r['name']: r['id'] for r in cur.fetchall()}

        employees_data = [
            ('John','Doe','john.doe@example.com','+1(555)123-4567','Engineering','Senior Developer',5000,'2023-08-15'),
            ('Sarah','Johnson','sarah.j@example.com','+1(555)234-5678','Marketing','Marketing Manager',4500,'2023-09-22'),
            ('Mike','Chen','m.chen@example.com','+1(555)345-6789','Finance','Financial Analyst',6000,'2023-10-01'),
            ('Priya','Rao','p.rao@example.com','+1(555)456-7890','Human Resources','HR Specialist',4000,'2023-11-10'),
            ('Alex','Lee','a.lee@example.com','+1(555)567-8901','Engineering','Junior Developer',3500,'2023-11-12'),
            ('Emily','Davis','e.davis@example.com','+1(555)678-9012','Design','UI/UX Designer',4200,'2023-12-01'),
            ('Robert','Wilson','r.wilson@example.com','+1(555)789-0123','Sales','Sales Executive',3800,'2024-01-05'),
            ('Nina','Patel','n.patel@example.com','+1(555)890-1234','Operations','Operations Manager',5500,'2024-01-15'),
        ]
        emp_pw = hash_password('password')
        for i,(fn,ln,email,phone,dept,pos,sal,jd) in enumerate(employees_data,1):
            cur.execute("INSERT IGNORE INTO users (email,password_hash,role) VALUES (%s,%s,'employee')",
                        (email, emp_pw))
            cur.execute("SELECT id FROM users WHERE email=%s", (email,))
            uid = cur.fetchone()['id']
            status = 'inactive' if email=='p.rao@example.com' else 'active'
            cur.execute("""INSERT IGNORE INTO employees
                (employee_id,user_id,first_name,last_name,email,phone,department_id,position,salary,join_date,status)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (f"EMP-{i:03d}",uid,fn,ln,email,phone,dept_ids[dept],pos,sal,jd,status))
    conn.commit()

    import datetime, random
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM employees WHERE status='active'")
        active_emps = [r['id'] for r in cur.fetchall()]
        today = datetime.date.today()

        for eid in active_emps:
            for offset in range(20):
                d = today - datetime.timedelta(days=offset)
                if d.weekday() >= 5: continue
                r = random.random()
                if r < 0.85:
                    ci = f"{random.randint(8,9):02d}:{random.randint(0,59):02d}:00"
                    co = f"{random.randint(17,18):02d}:{random.randint(0,59):02d}:00"
                    cur.execute("INSERT IGNORE INTO attendance (employee_id,date,clock_in,clock_out,hours_worked,status) VALUES (%s,%s,%s,%s,%s,'present')",
                                (eid,d.isoformat(),ci,co,round(random.uniform(7.5,9.5),2)))
                elif r < 0.92:
                    cur.execute("INSERT IGNORE INTO attendance (employee_id,date,status) VALUES (%s,%s,'absent')",(eid,d.isoformat()))
                else:
                    cur.execute("INSERT IGNORE INTO attendance (employee_id,date,status) VALUES (%s,%s,'leave')",(eid,d.isoformat()))

        cur.execute("SELECT id,salary FROM employees")
        for emp in cur.fetchall():
            eid,base = emp['id'],float(emp['salary'])
            for offset in range(1,4):
                d = (today.replace(day=1)-datetime.timedelta(days=offset*28))
                allow=round(base*.10,2); deduct=round(base*.04,2)
                cur.execute("""INSERT IGNORE INTO payroll
                    (employee_id,month,year,basic_salary,allowances,deductions,net_salary,status,processed_at,paid_at)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,'paid',NOW(),NOW())""",
                    (eid,d.month,d.year,base,allow,deduct,base+allow-deduct))

        for eid,lt,sd,ed,days,reason,status in [
            (1,'sick','2024-01-10','2024-01-11',2,'Fever','approved'),
            (2,'annual','2024-02-14','2024-02-16',3,'Family event','approved'),
            (3,'casual','2024-01-25','2024-01-25',1,'Personal work','rejected'),
            (5,'annual','2024-03-20','2024-03-22',3,'Vacation','pending'),
            (6,'sick','2024-02-05','2024-02-06',2,'Unwell','approved'),
        ]:
            cur.execute("INSERT IGNORE INTO leave_requests (employee_id,leave_type,start_date,end_date,days,reason,status) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        (eid,lt,sd,ed,days,reason,status))
    conn.commit()
    print("  ✅ Sample data seeded into MySQL")
