
from flask import Blueprint, render_template, session, request, redirect, jsonify, current_app, send_from_directory, url_for
from sqlalchemy import or_
from models.database import db
from models.trek import Trek
from models.booking import Booking
from extensions import redis_client

user = Blueprint("user", __name__, url_prefix="/user")

def login_required():
    return session.get("role") == "user"

@user.route("/dashboard")
def dashboard():
    if not login_required(): return redirect("/login")
    search_trek = request.args.get("search_trek")
    difficulty = request.args.get("difficulty")
    location = request.args.get("location")
    duration = request.args.get("duration")
    query = Trek.query.filter(Trek.status == "Open")
    if search_trek: query = query.filter(or_(Trek.name.contains(search_trek), Trek.location.contains(search_trek)))
    if difficulty:
        query = query.filter(Trek.difficulty.in_(["Moderate", "Medium"])) if difficulty == "Moderate" else query.filter(Trek.difficulty == difficulty)
    if location: query = query.filter(Trek.location.contains(location))
    if duration:
        try: query = query.filter(Trek.duration <= int(duration))
        except ValueError: pass
    treks = query.order_by(Trek.start_date).all()
    bookings_query = Booking.query.filter_by(user_id=session["user_id"])
    search_booking = request.args.get("search_booking")
    if search_booking:
        bookings_query = bookings_query.join(Trek).filter(Trek.name.contains(search_booking))
    bookings = bookings_query.order_by(Booking.booking_date.desc()).all()
    return render_template("user/dashboard.html", treks=treks, bookings=bookings)

@user.route("/book/<int:id>")
def book(id):
    if not login_required(): return redirect("/login")
    trek = Trek.query.get_or_404(id)
    if trek.status != "Open" or trek.available_slots <= 0: return "This trek is not available for booking.", 400
    if Booking.query.filter_by(user_id=session["user_id"], trek_id=id).filter(Booking.status.in_(["Booked","Completed"])).first():
        return "You have already booked this trek."
    return render_template("user/book_trek.html", trek=trek)

@user.route("/confirm-booking/<int:id>", methods=["POST"])
def confirm_booking(id):
    if not login_required(): return redirect("/login")
    trek = Trek.query.get_or_404(id)
    existing = Booking.query.filter_by(user_id=session["user_id"], trek_id=id).filter(Booking.status.in_(["Booked","Completed"])).first()
    if existing: return "You have already booked this trek.", 400
    try: age = int(request.form["age"])
    except (ValueError, KeyError): return "Enter a valid age.", 400
    if age < 1 or age > 110: return "Enter a valid age.", 400
    # Atomic conditional update prevents two simultaneous requests taking the last slot.
    from sqlalchemy import update
    result = db.session.execute(update(Trek).where(
        Trek.id == id, Trek.status == "Open", Trek.available_slots > 0
    ).values(available_slots=Trek.available_slots - 1))
    if result.rowcount != 1:
        db.session.rollback()
        return "No slots available or booking is closed.", 400
    booking = Booking(user_id=session["user_id"], trek_id=id,
        participant_name=request.form["name"], participant_age=age,
        participant_gender=request.form.get("gender",""), participant_experience=request.form.get("experience",""),
        participant_contact=request.form.get("contact",""), participant_email=request.form.get("email",""), status="Booked")
    db.session.add(booking)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return "A booking for this trek already exists or the booking could not be completed.", 400
    cache = redis_client()
    if cache: cache.delete("treks:open")
    return redirect("/user/dashboard")

@user.route("/cancel-booking/<int:id>", methods=["POST"])
def cancel_booking(id):
    if not login_required():
        return redirect("/login")

    booking = Booking.query.filter_by(
        id=id,
        user_id=session["user_id"]
    ).first_or_404()

    trek = Trek.query.get(booking.trek_id)

    if booking.status == "Booked":
        booking.status = "Cancelled"
        trek.available_slots += 1
        db.session.commit()

        # Clear Redis cache after successful cancellation
        cache = redis_client()
        if cache:
            cache.delete("treks:open")

    return redirect("/user/dashboard")

@user.route("/api/treks")
def api_treks():
    cache = redis_client()
    cached = cache.get("treks:open") if cache else None
    if cached:
        return current_app.response_class(cached, mimetype="application/json")
    treks = Trek.query.filter_by(status="Open").order_by(Trek.start_date).all()
    payload = [{"id":t.id,"name":t.name,"location":t.location,"difficulty":t.difficulty,
                "duration":t.duration,"available_slots":t.available_slots,
                "start_date":t.start_date,"end_date":t.end_date,"status":t.status,"instructions":t.instructions or ""} for t in treks]
    response = jsonify(payload)
    if cache: cache.setex("treks:open", current_app.config["TREK_CACHE_SECONDS"], response.get_data(as_text=True))
    return response

@user.route("/export-history", methods=["POST"])
def export_history():
    if not login_required(): return jsonify({"error":"Please log in"}), 401
    try:
        from tasks import export_booking_history
        job = export_booking_history.delay(session["user_id"])
        return jsonify({"task_id":job.id, "message":"Your export has been queued."}), 202
    except Exception:
        current_app.logger.exception("Could not queue CSV export. Is Redis/Celery running?")
        return jsonify({"error":"Background worker is unavailable. Start Redis and the Celery worker, then try again."}), 503

@user.route("/export-status/<task_id>")
def export_status(task_id):
    if not login_required(): return jsonify({"error":"Please log in"}), 401
    from app import celery
    result = celery.AsyncResult(task_id)
    if result.state == "SUCCESS":
        data = result.result or {}
        if data.get("status") == "done":
            return jsonify({"state":"done", "download_url":url_for("user.download_export", filename=data["filename"])})
    if result.state == "FAILURE": return jsonify({"state":"failed"})
    return jsonify({"state":result.state.lower()})

@user.route("/exports/<path:filename>")
def download_export(filename):
    if not login_required(): return redirect("/login")
    # Export names include the requesting user's ID; prevent cross-user downloads.
    if not filename.startswith(f"booking_history_{session['user_id']}_"): return "Not found", 404
    return send_from_directory(current_app.config["EXPORT_FOLDER"], filename, as_attachment=True)


@user.route("/profile", methods=["POST"])
def update_profile():
    if not login_required(): return redirect("/login")
    from models.user import User
    account = User.query.get_or_404(session["user_id"])
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    if not name or not email: return "Name and email are required.", 400
    duplicate = User.query.filter(User.email == email, User.id != account.id).first()
    if duplicate: return "That email address is already in use.", 400
    account.name, account.email = name, email
    session["name"] = name
    session["email"] = email
    db.session.commit()
    return redirect("/user/dashboard")
