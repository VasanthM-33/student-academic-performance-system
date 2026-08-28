"""
Run this once (after creating the MySQL database and .env file) to create
all tables defined in app/models/. Safe to re-run - it won't drop existing data.

Usage:
    python init_db.py
"""

from app import create_app, db

app = create_app()

with app.app_context():
    db.create_all()
    print("All tables created successfully in the database.")
