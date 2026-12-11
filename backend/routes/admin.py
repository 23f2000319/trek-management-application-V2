from datetime import date
from flask import Blueprint, request, jsonify
from sqlalchemy import func
from extensions import db, cache
from models.user import User
from models.trek import Trek
from models.booking import Booking
from routes.decorators import role_required

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


def _parse_date(val):
    try:
        return date.fromisoformat(val)
    except Exception:
        return None


@admin_bp.get("/dashboard")
@role_required("admin")
def dashboard(current_user):
    total_treks = Trek.query.count()
    open_treks = Trek.query.filter_by(status="Open").count()
    completed_treks = Trek.query.filter_by(status="Completed").count()
    total_users = User.query.filter_by(role="user").count()
    total_staff = User.query.filter_by(role="staff").count()
    total_bookings = Booking.query.count()
    active_bookings = Booking.query.filter_by(status="Booked").count()

    return jsonify({
        "stats": {
            "total_treks": total_treks,
            "open_treks": open_treks,
            "completed_treks": completed_treks,
            "total_users": total_users,
            "total_staff": total_staff,
            "total_bookings": total_bookings,
            "active_bookings": active_bookings,
        }
    }), 200


@admin_bp.get("/treks")
@role_required("admin")
def list_treks(current_user):
    q = (request.args.get("q") or "").strip()
    status = (request.args.get("status") or "").strip()
    difficulty = (request.args.get("difficulty") or "").strip()

    query = Trek.query
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(Trek.name.ilike(like), Trek.location.ilike(like)))
    if status:
        query = query.filter_by(status=status)
    if difficulty:
        query = query.filter_by(difficulty=difficulty)

    treks = query.order_by(Trek.start_date.asc(), Trek.id.desc()).all()
    return jsonify({"treks": [t.to_dict() for t in treks]}), 200


@admin_bp.post("/treks")
@role_required("admin")
def create_trek(current_user):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    location = (data.get("location") or "").strip()
    difficulty = data.get("difficulty") or "Moderate"
    status = data.get("status") or "Open"
    duration_days = data.get("duration_days")
    total_slots = data.get("total_slots")
    start_date = _parse_date(data.get("start_date"))
    end_date = _parse_date(data.get("end_date"))
    assigned_staff_id = data.get("assigned_staff_id") or None
    instructions = (data.get("instructions") or "").strip()

    if not name or not location or not start_date or not end_date:
        return jsonify({"error": "Name, location, start_date, and end_date are required."}), 400
    if end_date < start_date:
        return jsonify({"error": "End date cannot be before start date."}), 400
    if difficulty not in Trek.VALID_DIFFICULTIES:
        return jsonify({"error": "Invalid difficulty."}), 400
    if status not in Trek.VALID_STATUSES:
        return jsonify({"error": "Invalid status."}), 400

    try:
        duration_days = int(duration_days)
        total_slots = int(total_slots)
    except (TypeError, ValueError):
        return jsonify({"error": "Duration and total slots must be integers."}), 400
    if duration_days < 1 or total_slots < 1:
        return jsonify({"error": "Duration and total slots must be at least 1."}), 400

    if assigned_staff_id:
        staff = db.session.get(User, int(assigned_staff_id))
        if not staff or staff.role != "staff" or not staff.is_active or staff.is_blacklisted:
            return jsonify({"error": "Assigned staff must be an active, non-blacklisted staff member."}), 400
        assigned_staff_id = staff.id

    trek = Trek(
        name=name,
        location=location,
        difficulty=difficulty,
        duration_days=duration_days,
        total_slots=total_slots,
        available_slots=total_slots,
        assigned_staff_id=assigned_staff_id,
        status=status,
        start_date=start_date,
        end_date=end_date,
        instructions=instructions or "Carry water, valid ID, and trekking shoes.",
    )
    db.session.add(trek)
    db.session.commit()
    cache.delete_pattern("treks:*")
    return jsonify({"message": "Trek created.", "trek": trek.to_dict()}), 201


@admin_bp.put("/treks/<int:trek_id>")
@role_required("admin")
def update_trek(current_user, trek_id):
    trek = db.session.get(Trek, trek_id)
    if not trek:
        return jsonify({"error": "Trek not found."}), 404

    data = request.get_json(silent=True) or {}
    if "name" in data and data["name"].strip():
        trek.name = data["name"].strip()
    if "location" in data and data["location"].strip():
        trek.location = data["location"].strip()
    if "difficulty" in data:
        if data["difficulty"] not in Trek.VALID_DIFFICULTIES:
            return jsonify({"error": "Invalid difficulty."}), 400
        trek.difficulty = data["difficulty"]
    if "status" in data:
        if data["status"] not in Trek.VALID_STATUSES:
            return jsonify({"error": "Invalid status."}), 400
        trek.status = data["status"]
    if "duration_days" in data:
        try:
            d = int(data["duration_days"])
            if d < 1:
                raise ValueError
            trek.duration_days = d
        except (TypeError, ValueError):
            return jsonify({"error": "Duration must be a positive integer."}), 400
    if "total_slots" in data:
        try:
            new_total = int(data["total_slots"])
            booked = Booking.query.filter_by(trek_id=trek.id, status="Booked").count()
            if new_total < booked:
                return jsonify({"error": f"Total slots cannot be less than active bookings ({booked})."}), 400
            trek.total_slots = new_total
            if "available_slots" not in data:
                trek.available_slots = new_total - booked
        except (TypeError, ValueError):
            return jsonify({"error": "Total slots must be an integer."}), 400
    if "available_slots" in data:
        try:
            avail = int(data["available_slots"])
            if avail < 0 or avail > trek.total_slots:
                return jsonify({"error": "Available slots must be between 0 and total slots."}), 400
            trek.available_slots = avail
        except (TypeError, ValueError):
            return jsonify({"error": "Available slots must be an integer."}), 400
    if "start_date" in data:
        sd = _parse_date(data["start_date"])
        if not sd:
            return jsonify({"error": "Invalid start_date."}), 400
        trek.start_date = sd
    if "end_date" in data:
        ed = _parse_date(data["end_date"])
        if not ed:
            return jsonify({"error": "Invalid end_date."}), 400
        trek.end_date = ed
    if trek.end_date < trek.start_date:
        return jsonify({"error": "End date cannot be before start date."}), 400
    if "instructions" in data:
        trek.instructions = (data["instructions"] or "").strip()
    if "assigned_staff_id" in data:
        sid = data["assigned_staff_id"]
        if sid:
            staff = db.session.get(User, int(sid))
            if not staff or staff.role != "staff":
                return jsonify({"error": "Invalid staff user."}), 400
            trek.assigned_staff_id = staff.id
        else:
            trek.assigned_staff_id = None

    if trek.status == "Completed":
        Booking.query.filter_by(trek_id=trek.id, status="Booked").update({"status": "Completed"})

    db.session.commit()
    cache.delete_pattern("treks:*")
    return jsonify({"message": "Trek updated.", "trek": trek.to_dict()}), 200


@admin_bp.delete("/treks/<int:trek_id>")
@role_required("admin")
def delete_trek(current_user, trek_id):
    trek = db.session.get(Trek, trek_id)
    if not trek:
        return jsonify({"error": "Trek not found."}), 404
    if Booking.query.filter_by(trek_id=trek.id).count() > 0:
        return jsonify({"error": "Cannot delete a trek with existing booking history. Close it instead."}), 400

    db.session.delete(trek)
    db.session.commit()
    cache.delete_pattern("treks:*")
    return jsonify({"message": "Trek deleted."}), 200


@admin_bp.post("/treks/<int:trek_id>/assign")
@role_required("admin")
def assign_staff(current_user, trek_id):
    trek = db.session.get(Trek, trek_id)
    if not trek:
        return jsonify({"error": "Trek not found."}), 404
    data = request.get_json(silent=True) or {}
    staff_id = data.get("staff_id")
    if not staff_id:
        trek.assigned_staff_id = None
    else:
        staff = db.session.get(User, int(staff_id))
        if not staff or staff.role != "staff" or not staff.is_active or staff.is_blacklisted:
            return jsonify({"error": "Valid active staff member required."}), 400
        trek.assigned_staff_id = staff.id

    db.session.commit()
    cache.delete_pattern("treks:*")
    return jsonify({"message": "Staff assignment updated.", "trek": trek.to_dict()}), 200


@admin_bp.get("/users")
@role_required("admin")
def list_users(current_user):
    q = (request.args.get("q") or "").strip()
    role = (request.args.get("role") or "").strip()

    query = User.query.filter(User.role != "admin")
    if role in ("staff", "user"):
        query = query.filter_by(role=role)
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(User.name.ilike(like), User.email.ilike(like)))

    users = query.order_by(User.id.desc()).all()
    return jsonify({"users": [u.to_dict() for u in users]}), 200


@admin_bp.post("/staff")
@role_required("admin")
def create_staff(current_user):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    phone = (data.get("phone") or "").strip()

    if not name or not email or len(password) < 6:
        return jsonify({"error": "Name, email, and password (min 6 chars) are required."}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email is already registered."}), 409

    staff = User(name=name, email=email, role="staff", phone=phone)
    staff.set_password(password)
    db.session.add(staff)
    db.session.commit()
    return jsonify({"message": "Staff account created.", "user": staff.to_dict()}), 201


@admin_bp.patch("/users/<int:user_id>/status")
@role_required("admin")
def update_user_status(current_user, user_id):
    user = db.session.get(User, user_id)
    if not user or user.role == "admin":
        return jsonify({"error": "Target user not found."}), 404

    data = request.get_json(silent=True) or {}
    if "is_active" in data:
        user.is_active = bool(data["is_active"])
    if "is_blacklisted" in data:
        user.is_blacklisted = bool(data["is_blacklisted"])
        if user.is_blacklisted:
            user.is_active = False

    db.session.commit()
    return jsonify({"message": "User status updated.", "user": user.to_dict()}), 200


@admin_bp.get("/bookings")
@role_required("admin")
def list_all_bookings(current_user):
    status = (request.args.get("status") or "").strip()
    query = Booking.query
    if status:
        query = query.filter_by(status=status)
    bookings = query.order_by(Booking.booking_date.desc()).all()
    return jsonify({"bookings": [b.to_dict() for b in bookings]}), 200


@admin_bp.get("/reports/summary")
@role_required("admin")
def reports_summary(current_user):
    popular = (
        db.session.query(
            Trek.id,
            Trek.name,
            Trek.location,
            Trek.status,
            func.count(Booking.id).label("booking_count"),
        )
        .outerjoin(Booking, db.and_(Booking.trek_id == Trek.id, Booking.status != "Cancelled"))
        .group_by(Trek.id)
        .order_by(func.count(Booking.id).desc())
        .limit(10)
        .all()
    )
    return jsonify({
        "popular_treks": [
            {
                "id": row.id,
                "name": row.name,
                "location": row.location,
                "status": row.status,
                "booking_count": row.booking_count,
            }
            for row in popular
        ]
    }), 200


@admin_bp.post("/jobs/daily-reminders")
@role_required("admin")
def trigger_daily_reminders(current_user):
    from tasks.jobs import send_daily_trek_reminders

    try:
        task = send_daily_trek_reminders.delay()
        return jsonify({
            "message": "Daily reminders queued successfully.",
            "task_id": task.id
        }), 202
    except Exception as exc:
        return jsonify({
            "error": f"Could not queue daily reminders: {str(exc)}"
        }), 503


@admin_bp.post("/jobs/monthly-report")
@role_required("admin")
def trigger_monthly_report(current_user):
    from tasks.jobs import generate_monthly_activity_report

    try:
        task = generate_monthly_activity_report.delay()
        return jsonify({
            "message": "Monthly report queued successfully. It will be emailed to the Admin.",
            "task_id": task.id
        }), 202
    except Exception as exc:
        return jsonify({
            "error": f"Could not queue monthly report: {str(exc)}"
        }), 503
