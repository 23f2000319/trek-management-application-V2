
"""Optional helper: app.py also provisions the one admin automatically."""
from app import app
from models.database import db
from models.user import User
with app.app_context():
    admin = User.query.filter_by(role="admin").first()
    print("Admin already exists." if admin else "Admin is created automatically when app.py starts.")
