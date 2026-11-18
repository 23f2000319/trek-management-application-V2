
from flask import Blueprint, render_template, session, redirect, request, url_for
from models.trek import Trek
from models.user import User
from models.booking import Booking
from models.database import db
from extensions import redis_client

staff = Blueprint("staff", __name__, url_prefix="/staff")

def assigned_trek(trek_id):
    return Trek.query.filter_by(id=trek_id, staff_id=session.get("user_id")).first_or_404()

@staff.route("/dashboard")
def dashboard():
    if session.get("role") != "staff": return redirect("/login")
    staff_user = User.query.get(session.get("user_id"))
    if not staff_user or staff_user.status.lower() != "active": return "Your staff account is inactive.", 403
    treks = Trek.query.filter_by(staff_id=staff_user.id).all()
    participant_counts = {trek.id: Booking.query.filter_by(trek_id=trek.id, status="Booked").count() for trek in treks}
    return render_template("staff/dashboard.html", treks=treks, participant_counts=participant_counts)

@staff.route("/trek-details/<int:id>")
def trek_details(id):
    if session.get("role") != "staff": return redirect("/login")
    trek = assigned_trek(id)
    active = Booking.query.filter_by(trek_id=id, status="Booked").all()
    cancelled = Booking.query.filter_by(trek_id=id, status="Cancelled").all()
    completed = Booking.query.filter_by(trek_id=id, status="Completed").all()
    return render_template("staff/trek_details.html", trek=trek, active_participants=active,
                           cancelled_participants=cancelled, completed_participants=completed)

@staff.route("/update-slots/<int:id>", methods=["GET", "POST"])
def update_slots(id):
    if session.get("role") != "staff": return redirect("/login")
    trek = assigned_trek(id)
    if request.method == "POST":
        try:
            slots = int(request.form["slots"])
            booked = Booking.query.filter_by(trek_id=id, status="Booked").count()
            if slots < booked or slots < 0: return "Slots cannot be lower than current bookings.", 400
            trek.available_slots = slots
            db.session.commit()
            cache = redis_client()
            if cache: cache.delete("treks:open")
            return redirect(url_for("staff.dashboard"))
        except ValueError:
            return "Enter a valid slot count.", 400
    return render_template("staff/update_slots.html", trek=trek)

@staff.route("/update-status/<int:id>", methods=["POST"])
def update_status(id):
    if session.get("role") != "staff": return redirect("/login")
    trek = assigned_trek(id)
    status = request.form.get("status")
    if status not in ("Open", "Closed", "Started", "Completed"): return "Invalid trek status.", 400
    trek.status = status
    if status == "Completed":
        Booking.query.filter_by(trek_id=id, status="Booked").update({"status":"Completed"})
    db.session.commit()
    cache = redis_client()
    if cache: cache.delete("treks:open")
    return redirect(url_for("staff.dashboard"))

@staff.route("/cancel-trek/<int:id>", methods=["POST"])
def cancel_trek(id):
    if session.get("role") != "staff": return redirect("/login")
    trek = assigned_trek(id)
    trek.status = "Closed"
    db.session.commit()
    cache = redis_client()
    if cache: cache.delete("treks:open")
    return redirect(url_for("staff.dashboard"))
