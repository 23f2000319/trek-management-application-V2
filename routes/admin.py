from flask import Blueprint, render_template, request, redirect, url_for,session
from models.database import db
from models.user import User
from models.trek import Trek
from models.booking import Booking
from werkzeug.security import generate_password_hash
from extensions import redis_client

def clear_trek_cache():
    cache = redis_client()
    if cache: cache.delete("treks:open")

admin = Blueprint("admin",__name__,url_prefix="/admin")

@admin.route("/search")
def search():
    if session.get("role") != "admin":
        return redirect("/admin-login")
    from sqlalchemy import or_
    search_type = request.args.get("type")
    keyword = (request.args.get("keyword") or "").strip()
    results = []
    if keyword and search_type == "user":
        condition = or_(User.name.contains(keyword), User.id == int(keyword)) if keyword.isdigit() else User.name.contains(keyword)
        results = User.query.filter(User.role == "user", condition).all()
    elif keyword and search_type == "staff":
        condition = or_(User.name.contains(keyword), User.id == int(keyword)) if keyword.isdigit() else User.name.contains(keyword)
        results = User.query.filter(User.role == "staff", condition).all()
    elif keyword and search_type == "trek":
        condition = or_(Trek.name.contains(keyword), Trek.id == int(keyword)) if keyword.isdigit() else Trek.name.contains(keyword)
        results = Trek.query.filter(condition).all()
    return render_template("admin/search_results.html", results=results, search_type=search_type)

@admin.route("/dashboard")
def dashboard():

    if session.get("role") != "admin":
        return redirect("/admin-login")
        
    total_users = User.query.filter_by(role="user").count()
    total_treks = Trek.query.count()
    total_staff = User.query.filter_by(role="staff").count()
    total_bookings = Booking.query.count()
    treks = Trek.query.all()
    pending_staff = User.query.filter_by(role="staff",status="pending").all()
    approved_staff = User.query.filter_by(role="staff",status="active").all()
    staff_members = User.query.filter_by(role="staff",status="active").all()

    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        total_treks=total_treks,
        total_staff=total_staff,
        total_bookings=total_bookings,
        treks=treks,
        pending_staff=pending_staff,
        approved_staff=approved_staff,
        staff_members=staff_members)

@admin.route("/add-trek", methods=["POST"])
def add_trek():

    if session.get("role") != "admin": return redirect("/admin-login")
    name = request.form["name"]
    location = request.form["location"]
    difficulty = request.form["difficulty"]
    duration = request.form["duration"]
    slots = request.form["slots"]
    start_date = request.form["start_date"]
    end_date = request.form["end_date"]
    instructions = request.form.get("instructions", "")
    trek = Trek(
        name=name,
        location=location,
        difficulty=difficulty,
        duration=duration,
        available_slots=slots,
        start_date=start_date,
        end_date=end_date,
        instructions=instructions,
        status="Pending")

    db.session.add(trek)
    db.session.commit()
    clear_trek_cache()
    return redirect(url_for("admin.dashboard"))

@admin.route("/delete-trek/<int:id>")
def delete_trek(id):

    if session.get("role") != "admin": return redirect("/admin-login")
    trek = Trek.query.get_or_404(id)
    trek.status = "Cancelled by Admin"
    bookings = Booking.query.filter_by(trek_id=id,status="Booked").all()

    for booking in bookings:
        booking.status = "Trek Cancelled by Admin"

    db.session.commit()
    clear_trek_cache()
    return redirect(url_for("admin.dashboard"))

@admin.route("/edit-trek/<int:id>")
def edit_trek(id):

    if session.get("role") != "admin": return redirect("/admin-login")
    trek = Trek.query.get_or_404(id)
    return render_template("admin/edit_trek.html",trek=trek)

@admin.route("/update-trek/<int:id>", methods=["POST"])
def update_trek(id):

    if session.get("role") != "admin": return redirect("/admin-login")
    trek = Trek.query.get_or_404(id)
    trek.name = request.form["name"]
    trek.location = request.form["location"]
    trek.difficulty = request.form["difficulty"]
    trek.duration = request.form["duration"]
    trek.available_slots = request.form["slots"]
    trek.instructions = request.form.get("instructions", trek.instructions or "")
    booked = Booking.query.filter_by(trek_id=id, status="Booked").count()
    if int(trek.available_slots) < booked:
        return "Slots cannot be lower than existing bookings.", 400

    db.session.commit()
    clear_trek_cache()
    return redirect(url_for("admin.dashboard"))

@admin.route("/approve-staff/<int:id>")
def approve_staff(id):

    if session.get("role") != "admin": return redirect("/admin-login")
    staff = User.query.get(id)
    if staff:
        staff.status = "active"
        db.session.commit()

    return redirect(url_for("admin.dashboard"))

@admin.route("/blacklist-staff/<int:id>")
def blacklist_staff(id):

    if session.get("role") != "admin": return redirect("/admin-login")
    staff = User.query.get_or_404(id)
    staff.status = "blacklisted"

    db.session.commit()
    return redirect(url_for("admin.dashboard"))


@admin.route("/activate-staff/<int:id>")
def activate_staff(id):

    if session.get("role") != "admin": return redirect("/admin-login")
    staff = User.query.get_or_404(id)
    staff.status = "active"
    
    db.session.commit()
    return redirect(url_for("admin.dashboard"))

@admin.route("/assign-staff/<int:trek_id>", methods=["POST"])
def assign_staff(trek_id):

    if session.get("role") != "admin": return redirect("/admin-login")
    trek = Trek.query.get_or_404(trek_id)
    staff_member = User.query.filter_by(id=request.form["staff_id"], role="staff", status="active").first()
    if not staff_member:
        return "Select an active staff member.", 400
    trek.staff_id = staff_member.id

    db.session.commit()
    clear_trek_cache()
    return redirect(url_for("admin.dashboard"))

@admin.route("/trek-details/<int:id>")
def trek_details(id):

    if session.get("role") != "admin": return redirect("/admin-login")
    trek = Trek.query.get_or_404(id)
    active_participants = Booking.query.filter_by(trek_id=id,status="Booked").all()
    cancelled_participants = Booking.query.filter_by(trek_id=id,status="Cancelled").all()
    completed_participants = Booking.query.filter_by(trek_id=id,status="Completed").all()

    return render_template(
        "admin/trek_details.html",
        trek=trek,
        active_participants=active_participants,
        cancelled_participants=cancelled_participants,
        completed_participants=completed_participants)


@admin.route("/add-staff", methods=["POST"])
def add_staff():
    if session.get("role") != "admin": return redirect("/admin-login")
    name, email = request.form["name"].strip(), request.form["email"].strip().lower()
    password = request.form["password"]
    if User.query.filter_by(email=email).first():
        return redirect(url_for("admin.dashboard"))
    if len(password) < 8:
        return redirect(url_for("admin.dashboard"))
    db.session.add(User(name=name, email=email, password=generate_password_hash(password),
                        role="staff", status="active"))
    db.session.commit()
    return redirect(url_for("admin.dashboard"))

@admin.route("/reports")
def reports():
    if session.get("role") != "admin": return redirect("/admin-login")
    from sqlalchemy import func
    total_bookings = Booking.query.count()
    completed = Trek.query.filter_by(status="Completed").count()
    popular = db.session.query(Trek.name, func.count(Booking.id)).join(
        Booking, Booking.trek_id == Trek.id).group_by(Trek.id).order_by(func.count(Booking.id).desc()).limit(5).all()
    return {"total_bookings": total_bookings, "completed_treks": completed,
            "popular_treks": [{"name": n, "bookings": c} for n,c in popular]}


@admin.route("/approve-trek/<int:id>", methods=["POST"])
def approve_trek(id):
    if session.get("role") != "admin": return redirect("/admin-login")
    trek = Trek.query.get_or_404(id)
    if trek.status == "Pending": trek.status = "Open"
    db.session.commit()
    clear_trek_cache()
    return redirect(url_for("admin.dashboard"))


@admin.route("/user-status/<int:id>/<action>", methods=["POST"])
def user_status(id, action):
    if session.get("role") != "admin": return redirect("/admin-login")
    account = User.query.filter_by(id=id, role="user").first_or_404()
    if action == "deactivate": account.status = "inactive"
    elif action == "activate": account.status = "active"
    else: return "Invalid action.", 400
    db.session.commit()
    return redirect(url_for("admin.dashboard"))
