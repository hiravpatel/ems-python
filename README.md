# EMS — Employee Management System (MySQL / WAMP Edition)

## Quick Start

### 1. Create the database in phpMyAdmin
```sql
CREATE DATABASE ems_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. Install Python dependencies
```bash
pip install Flask PyMySQL reportlab PyJWT
```

### 3. Configure your WAMP credentials in app.py
```python
app.config['DB_HOST']     = 'localhost'
app.config['DB_PORT']     = 3306
app.config['DB_USER']     = 'root'
app.config['DB_PASSWORD'] = ''        # WAMP default is blank
app.config['DB_NAME']     = 'ems_db'
```

### 4. Run
```bash
cd ems
python app.py
```

Open http://localhost:5000

---

## Login Credentials
| Role     | Email                  | Password |
|----------|------------------------|----------|
| Admin    | admin@ems.com          | password |
| Employee | john.doe@example.com   | password |
| Employee | sarah.j@example.com    | password |
| Employee | m.chen@example.com     | password |

---

## Reset database
In phpMyAdmin run:
```sql
DROP DATABASE ems_db;
CREATE DATABASE ems_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
Then restart the app — it recreates and re-seeds everything.
