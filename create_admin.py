from app import app
from models.database import db
from models.user import User

with app.app_context():

    existing_admin = User.query.filter_by(email="admin@trekmate.com").first()
    if not existing_admin:
        admin = User(
            name="Administrator",
            email="admin@trekmate.com",
            password="Admin123",
            role="admin",
            status="active")

        db.session.add(admin)
        db.session.commit()
        print("Admin created successfully!")
    else:
        print("Admin already exists.")