from flask import Blueprint, render_template, session, request, redirect
from models.database import db
from models.trek import Trek
from models.booking import Booking

user = Blueprint("user",__name__,url_prefix="/user")

@user.route("/dashboard")
def dashboard():

    search_trek = request.args.get("search_trek")
    difficulty = request.args.get("difficulty")
    trek_query = Trek.query.filter(Trek.status == "Open")

    if search_trek:
        trek_query = trek_query.filter((Trek.name.contains(search_trek))|(Trek.location.contains(search_trek)))

    if difficulty:
        trek_query = trek_query.filter(Trek.difficulty == difficulty)

    treks = trek_query.all()
    search_booking = request.args.get("search_booking")
    bookings_query = Booking.query.filter_by(user_id=session.get("user_id"))

    if search_booking:
        bookings = []
        for booking in bookings_query.all():
            trek = Trek.query.get(booking.trek_id)
            if search_booking.lower() in trek.name.lower():
                bookings.append(booking)
    else:
        bookings = bookings_query.all()

    return render_template("user/dashboard.html",treks=treks,bookings=bookings)

@user.route("/book/<int:id>")
def book(id):

    existing_booking = Booking.query.filter_by(user_id=session.get("user_id"),trek_id=id,status="Booked").first()

    if existing_booking:
        return "You have already booked this trek."

    trek = Trek.query.get_or_404(id)

    return render_template("user/book_trek.html",trek=trek)

@user.route("/confirm-booking/<int:id>", methods=["POST"])
def confirm_booking(id):

    trek = Trek.query.get_or_404(id)
    if trek.available_slots <= 0:
        return "No slots available."

    booking = Booking(
        user_id=session.get("user_id"),
        trek_id=id,
        participant_name=request.form["name"],
        participant_age=request.form["age"],
        participant_gender=request.form["gender"],
        participant_experience=request.form["experience"],
        participant_contact=request.form["contact"],
        participant_email=request.form["email"],
        status="Booked")

    db.session.add(booking)
    trek.available_slots -= 1
    db.session.commit()
    return redirect("/user/dashboard")

@user.route("/cancel-booking/<int:id>")
def cancel_booking(id):

    booking = Booking.query.get_or_404(id)
    trek = Trek.query.get(booking.trek_id)

    if booking.status == "Booked":
        booking.status = "Cancelled"
        trek.available_slots += 1
        db.session.commit()
    return redirect("/user/dashboard")
