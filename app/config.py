"""
Central configuration for the Flask app.
All values are read from environment variables (see .env.example).
Nothing here should contain real secrets - real values live only in your local .env file.
"""

import os
from urllib.parse import quote_plus
from dotenv import load_dotenv

# Load variables from a .env file (if present) into the environment
basedir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
load_dotenv(os.path.join(basedir, ".env"))


class Config:
    # Flask
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

    # Database configuration. MySQL is used when DB_PASSWORD is supplied.
    # For a zero-setup local demo, an empty DB_PASSWORD automatically uses
    # SQLite in the project folder instead of attempting a passwordless MySQL login.
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = os.environ.get("DB_PORT", "3306")
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    DB_NAME = os.environ.get("DB_NAME", "academic_system")

    if DB_PASSWORD.strip():
        SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{quote_plus(DB_USER)}:{quote_plus(DB_PASSWORD)}"
            f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        )
    else:
        SQLITE_PATH = os.path.join(basedir, "academic_system_demo.db")
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{SQLITE_PATH}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Attendance
    LOW_ATTENDANCE_THRESHOLD = float(os.environ.get("LOW_ATTENDANCE_THRESHOLD", 75))
