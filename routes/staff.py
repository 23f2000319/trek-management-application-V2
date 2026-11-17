from flask import Blueprint, render_template,session,redirect,request,url_for
from models.trek import Trek
from models.user import User
from models.booking import Booking
from models.database import db

staff = Blueprint("staff",__name__,url_prefix="/staff")

@staff.route("/dashboard")
def dashboard():
    if session.get("role") != "staff":
        return redirect("/login")

    staff_user = User.query.get(session.get("user_id"))

    if staff_user.status != "active":
        return "Waiting for Admin Approval"
    
    treks = Trek.query.filter_by(staff_id=session.get("user_id")).all()

    return render_template("staff/dashboard.html",treks=treks)

@staff.route("/trek-details/<int:id>")
def trek_details(id):

    trek = Trek.query.get_or_404(id)
    active_participants = Booking.query.filter_by(trek_id=id,status="Booked").all()
    cancelled_participants = Booking.query.filter_by(trek_id=id,status="Cancelled").all()

    return render_template("staff/trek_details.html",trek=trek,active_participants=active_participants,cancelled_participants=cancelled_participants)

@staff.route("/update-slots/<int:id>", methods=["GET", "POST"])
def update_slots(id):

    trek = Trek.query.get_or_404(id)

    if request.method == "POST":
        trek.available_slots = request.form["slots"]

        db.session.commit()
        return redirect(url_for("staff.dashboard"))
    
    return render_template("staff/update_slots.html",trek=trek)

@staff.route("/cancel-trek/<int:id>")
def cancel_trek(id):

    trek = Trek.query.get_or_404(id)
    trek.status = "Cancelled by Staff"
    bookings = Booking.query.filter_by(trek_id=id,status="Booked").all()

    for booking in bookings:
        booking.status = "Trek Cancelled by Staff"

    db.session.commit()
    return redirect(url_for("staff.dashboard"))