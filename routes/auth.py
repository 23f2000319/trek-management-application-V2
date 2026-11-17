from flask import Blueprint, render_template, request, redirect, url_for,session
from models.database import db
from models.user import User
import re

auth = Blueprint('auth', __name__)

@auth.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email,password=password).first()

        if user:
            session["user_id"] = user.id
            session["role"] = user.role
            session["name"] = user.name

            if user.role == "admin":
                return redirect("/admin/dashboard")

            elif user.role == "staff":
                if user.status == "pending":
                    return render_template("staff/waiting.html")

                elif user.status == "blacklisted":
                    return render_template("staff/blacklisted.html")

                else:
                    return redirect(url_for("staff.dashboard"))
            else:
                return redirect("/user/dashboard")
        else:
            return render_template("login.html",error="Invalid email or password.")

    return render_template("login.html")

@auth.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']
        
        if not re.match(r'^(?=.*[A-Z])(?=.*\d).{8,}$',password):
            return render_template("register.html",error="""
            Password must contain:
            - Minimum 8 characters
            - One uppercase letter
            - One number
            """)
        
        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            return render_template("register.html",error="User already exists with this email.")

        new_user = User(
            name=name,
            email=email,
            password=password,
            role=role,
            status="pending" if role == "staff" else "active")

        db.session.add(new_user)
        db.session.commit()

        return redirect(url_for('auth.login'))

    return render_template("register.html")

@auth.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))

@auth.route("/admin-login",methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        admin = User.query.filter_by(
            email=email,
            password=password,
            role="admin").first()
        if admin:
            session["user_id"] = admin.id
            session["role"] = admin.role
            session["name"] = admin.name

            return redirect("/admin/dashboard")
        return render_template("admin_login.html",error="Invalid Admin Credentials")
    return render_template("admin_login.html")
