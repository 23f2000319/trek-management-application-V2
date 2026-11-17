from flask import Flask, render_template
from models.database import db
from routes.auth import auth
from routes.admin import admin
from routes.staff import staff
from routes.user import user

app = Flask(__name__)
app.config["SECRET_KEY"] = "trekking-secret-key"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///trekking.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

app.register_blueprint(auth)
app.register_blueprint(admin)
app.register_blueprint(staff)
app.register_blueprint(user)

@app.route("/")
def home():
    return render_template("home.html")

with app.app_context():
    db.create_all()

from models.user import User

@app.route('/users')
def users():
    all_users = User.query.all()
    output = ""
    for user in all_users:
        output += f"{user.id} - {user.name} - {user.email} - {user.role} - {user.status}<br>"

    return output

@app.route("/create_admin")
def create_admin():

    existing = User.query.filter_by(email="admin@gmail.com").first()
    if existing:
        return "Admin already exists"

    admin_user = User(
        name="Admin",
        email="admin@gmail.com",
        password="admin123",
        role="admin")

    db.session.add(admin_user)
    db.session.commit()

    return "Admin created successfully"

if __name__ == "__main__":
    app.run(debug=True)
