import os
from flask import Flask, render_template, send_from_directory
from config import Config, INSTANCE_DIR, EXPORT_DIR, REPORT_DIR
from extensions import db, jwt, cache
from models.user import User


def seed_single_admin():
    """Ensure exactly one Admin exists programmatically after DB creation."""
    existing_admin = User.query.filter_by(role="admin").first()
    if not existing_admin:
        admin = User(
            name="System Admin",
            email="admin@trekmate.local",
            role="admin",
            phone="9999999999",
            bio="Pre-existing Trekking Management Administrator",
            is_active=True,
            is_blacklisted=False,
        )
        admin.set_password("Admin@123")
        db.session.add(admin)
        db.session.commit()


def create_app(config_class=Config):
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    template_dir = os.path.join(root_dir, "frontend", "templates")
    frontend_src_dir = os.path.join(root_dir, "frontend", "src")

    app = Flask(__name__, template_folder=template_dir)
    app.config.from_object(config_class)

    os.makedirs(INSTANCE_DIR, exist_ok=True)
    os.makedirs(EXPORT_DIR, exist_ok=True)
    os.makedirs(REPORT_DIR, exist_ok=True)

    db.init_app(app)
    jwt.init_app(app)
    cache.init_app(app)

    from routes.auth import auth_bp
    app.register_blueprint(auth_bp)

    try:
        from routes.admin import admin_bp
        from routes.staff import staff_bp
        from routes.user import user_bp
        app.register_blueprint(admin_bp)
        app.register_blueprint(staff_bp)
        app.register_blueprint(user_bp)
    except ImportError:
        pass

    with app.app_context():
        db.create_all()
        seed_single_admin()

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/src/<path:filename>")
    def frontend_src(filename):
        return send_from_directory(frontend_src_dir, filename)

    @app.get("/api/health")
    def health():
        return {"status": "ok", "redis_connected": cache.client is not None}, 200

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="127.0.0.1", port=5000, debug=True)
