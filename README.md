# Student Academic Performance & Attendance Management System

A complete local Flask application for a CSE mini project.

**Stack:** Python 3, Flask, SQLAlchemy, Bootstrap 5, PyMuPDF, openpyxl, python-docx.

Three roles: **Student**, **Faculty**, and **Class Coordinator (CC)**.

## Quick Windows setup

1. Open Command Prompt in this project folder.
2. Create and activate the virtual environment:

```bat
python -m venv venv
venv\Scripts\activate
```

3. Install dependencies:

```bat
python -m pip install -r requirements.txt
```

4. Configure `.env`.

- If `DB_PASSWORD` contains your real MySQL root password, the app uses MySQL.
- If `DB_PASSWORD` is empty, the app automatically uses a local SQLite database named `academic_system_demo.db`. This is useful for a quick demo and avoids the MySQL `using password: NO` error.

For MySQL, create the database first:

```sql
CREATE DATABASE academic_system;
```

5. Create tables and sample data:

```bat
python init_db.py
python seed.py
```

If using the empty-password SQLite demo mode, `seed.py` also creates the database automatically.

6. Start the application:

```bat
python run.py
```

Open `http://127.0.0.1:5000/`.

## Demo accounts

| Role | Email | Password |
|---|---|---|
| Class Coordinator (CC) | `meena.ramesh@college.edu` | `coordinator123` |
| Faculty 1 | `arun.kumar@college.edu` | `faculty123` |
| Faculty 2 | `divya.shree@college.edu` | `faculty123` |
| Student - Manickam M | `manickam.m@college.edu` | `student123` |
| Student - Vasanth M | `vasanth.m@college.edu` | `student123` |
| Student - Yuvanjiline S | `yuvanjiline.s@college.edu` | `student123` |
| Student - Nagajothi V | `nagajothi.v@college.edu` | `student123` |
| Student - Karthi K | `karthi.k@college.edu` | `student123` |

The login page also displays the demo accounts and has **Use account** buttons that fill the login form automatically.

## Important

`.env` is intentionally ignored by Git. Never commit your real database password.
