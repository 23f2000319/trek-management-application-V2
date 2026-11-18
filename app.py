
import os
from flask import Flask, render_template, jsonify
from models.database import db
from routes.auth import auth
from routes.admin import admin
from routes.staff import staff
from routes.user import user
from extensions import make_celery

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY", "change-this-secret-before-deployment"),
    SQLALCHEMY_DATABASE_URI="sqlite:///trekking.db",
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    broker_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    result_backend=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    EXPORT_FOLDER=os.path.join(app.instance_path, "exports"),
    TREK_CACHE_SECONDS=300
)
os.makedirs(app.config["EXPORT_FOLDER"], exist_ok=True)
db.init_app(app)
celery = make_celery(app)
app.register_blueprint(auth)
app.register_blueprint(admin)
app.register_blueprint(staff)
app.register_blueprint(user)

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/health")
def health():
    from extensions import redis_client
    client = redis_client()
    return jsonify({"application":"ok", "redis":"connected" if client else "unavailable"})

with app.app_context():
    db.create_all()
    # Lightweight schema upgrade for databases created by Version 1.
    from sqlalchemy import text, inspect
    columns = {column["name"] for column in inspect(db.engine).get_columns("trek")}
    if "instructions" not in columns:
        db.session.execute(text("ALTER TABLE trek ADD COLUMN instructions TEXT DEFAULT ''"))
        db.session.commit()
    try:
        db.session.execute(text("""CREATE UNIQUE INDEX IF NOT EXISTS uq_active_user_trek
            ON booking(user_id, trek_id) WHERE status IN ('Booked', 'Completed')"""))
        db.session.commit()
    except Exception:
        db.session.rollback()  # Retain access to legacy data if it already contains duplicates.
    # A single administrator is provisioned automatically. Existing credentials are retained.
    from models.user import User
    from werkzeug.security import generate_password_hash
    if not User.query.filter_by(role="admin").first():
        db.session.add(User(name="Administrator", email="admin@trekmate.com",
                            password=generate_password_hash(os.getenv("ADMIN_PASSWORD", "Admin123")),
                            role="admin", status="active"))
        db.session.commit()

import tasks  # Register background tasks with Celery

if __name__ == "__main__":
    app.run(debug=True)
