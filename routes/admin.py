from flask import Blueprint, render_template, request, redirect, url_for,session
from models.database import db
from models.user import User
from models.trek import Trek
from models.booking import Booking

admin = Blueprint("admin",__name__,url_prefix="/admin")

@admin.route("/search")
def search():

    search_type = request.args.get("type")
    keyword = request.args.get("keyword")
    results = []

    if search_type == "user":
        results = User.query.filter((User.name.contains(keyword))|(User.id == keyword)).all()

    elif search_type == "staff":
        results = User.query.filter(User.role == "staff").filter((User.name.contains(keyword))|(User.id == keyword)).all()

    elif search_type == "trek":
        results = Trek.query.filter((Trek.name.contains(keyword))|(Trek.id == keyword)).all()

    return render_template("admin/search_results.html",results=results,search_type=search_type)

@admin.route("/dashboard")
def dashboard():

    if session.get("role") != "admin":
        return redirect("/admin-login")
        
    total_users = User.query.count()
    total_treks = Trek.query.count()
    treks = Trek.query.all()
    pending_staff = User.query.filter_by(role="staff",status="pending").all()
    approved_staff = User.query.filter_by(role="staff",status="active").all()
    staff_members = User.query.filter_by(role="staff",status="active").all()

    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        total_treks=total_treks,
        treks=treks,
        pending_staff=pending_staff,
        approved_staff=approved_staff,
        staff_members=staff_members)

@admin.route("/add-trek", methods=["POST"])
def add_trek():

    name = request.form["name"]
    location = request.form["location"]
    difficulty = request.form["difficulty"]
    duration = request.form["duration"]
    slots = request.form["slots"]
    start_date = request.form["start_date"]
    end_date = request.form["end_date"]
    trek = Trek(
        name=name,
        location=location,
        difficulty=difficulty,
        duration=duration,
        available_slots=slots,
        start_date=start_date,
        end_date=end_date,
        status="Open")

    db.session.add(trek)
    db.session.commit()
    return redirect(url_for("admin.dashboard"))

@admin.route("/delete-trek/<int:id>")
def delete_trek(id):

    trek = Trek.query.get_or_404(id)
    trek.status = "Cancelled by Admin"
    bookings = Booking.query.filter_by(trek_id=id,status="Booked").all()

    for booking in bookings:
        booking.status = "Trek Cancelled by Admin"

    db.session.commit()
    return redirect(url_for("admin.dashboard"))

@admin.route("/edit-trek/<int:id>")
def edit_trek(id):

    trek = Trek.query.get_or_404(id)
    return render_template("admin/edit_trek.html",trek=trek)

@admin.route("/update-trek/<int:id>", methods=["POST"])
def update_trek(id):

    trek = Trek.query.get_or_404(id)
    trek.name = request.form["name"]
    trek.location = request.form["location"]
    trek.difficulty = request.form["difficulty"]
    trek.duration = request.form["duration"]
    trek.available_slots = request.form["slots"]

    db.session.commit()
    return redirect(url_for("admin.dashboard"))

@admin.route("/approve-staff/<int:id>")
def approve_staff(id):

    staff = User.query.get(id)
    if staff:
        staff.status = "active"
        db.session.commit()

    return redirect(url_for("admin.dashboard"))

@admin.route("/blacklist-staff/<int:id>")
def blacklist_staff(id):

    staff = User.query.get_or_404(id)
    staff.status = "blacklisted"

    db.session.commit()
    return redirect(url_for("admin.dashboard"))


@admin.route("/activate-staff/<int:id>")
def activate_staff(id):

    staff = User.query.get_or_404(id)
    staff.status = "active"
    
    db.session.commit()
    return redirect(url_for("admin.dashboard"))

@admin.route("/assign-staff/<int:trek_id>", methods=["POST"])
def assign_staff(trek_id):

    trek = Trek.query.get_or_404(trek_id)
    trek.staff_id = request.form["staff_id"]

    db.session.commit()
    return redirect(url_for("admin.dashboard"))

@admin.route("/trek-details/<int:id>")
def trek_details(id):

    trek = Trek.query.get_or_404(id)
    active_participants = Booking.query.filter_by(trek_id=id,status="Booked").all()
    cancelled_participants = Booking.query.filter_by(trek_id=id,status="Cancelled").all()

    return render_template(
        "admin/trek_details.html",
        trek=trek,
        active_participants=active_participants,
        cancelled_participants=cancelled_participants)
