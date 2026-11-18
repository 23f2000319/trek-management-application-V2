
from flask import Blueprint, render_template, request, redirect, url_for, session
from models.database import db
from models.user import User
from werkzeug.security import generate_password_hash, check_password_hash
import re

auth = Blueprint("auth", __name__)

def password_matches(stored, supplied):
    try:
        return check_password_hash(stored, supplied)
    except (ValueError, TypeError):
        return stored == supplied  # compatibility with accounts created by Version 1

@auth.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(email=request.form["email"].strip().lower()).first()
        if user and password_matches(user.password, request.form["password"]):
            if user.status.lower() in ("blacklisted", "inactive", "deactivated"):
                return render_template("login.html", error="This account is inactive. Please contact the administrator.")
            # Upgrade legacy plaintext credentials after a successful login.
            if user.password == request.form["password"]:
                user.password = generate_password_hash(request.form["password"])
                db.session.commit()
            session.clear()
            session.update(user_id=user.id, role=user.role, name=user.name, email=user.email)
            if user.role == "admin":
                return redirect("/admin/dashboard")
            if user.role == "staff":
                if user.status.lower() == "pending":
                    return render_template("staff/waiting.html")
                return redirect(url_for("staff.dashboard"))
            return redirect("/user/dashboard")
        return render_template("login.html", error="Invalid email or password.")
    return render_template("login.html")

@auth.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        if request.form.get("role", "user") != "user":
            return render_template("register.html", error="Only trekkers can self-register. Staff accounts are created by Admin.")
        if not re.match(r"^(?=.*[A-Z])(?=.*\d).{8,}$", password):
            return render_template("register.html", error="Password must contain at least 8 characters, one uppercase letter and one number.")
        if User.query.filter_by(email=email).first():
            return render_template("register.html", error="User already exists with this email.")
        db.session.add(User(name=name, email=email, password=generate_password_hash(password), role="user", status="active"))
        db.session.commit()
        return redirect(url_for("auth.login"))
    return render_template("register.html")

@auth.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@auth.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        admin = User.query.filter_by(email=request.form["email"].strip().lower(), role="admin").first()
        if admin and password_matches(admin.password, request.form["password"]):
            if admin.password == request.form["password"]:
                admin.password = generate_password_hash(request.form["password"])
                db.session.commit()
            session.clear()
            session.update(user_id=admin.id, role="admin", name=admin.name, email=admin.email)
            return redirect("/admin/dashboard")
        return render_template("admin_login.html", error="Invalid Admin Credentials")
    return render_template("admin_login.html")
