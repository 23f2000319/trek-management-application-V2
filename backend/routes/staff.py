from flask import Blueprint, request, jsonify
from extensions import db, cache
from models.trek import Trek
from models.booking import Booking
from routes.decorators import role_required

staff_bp = Blueprint("staff", __name__, url_prefix="/api/staff")


@staff_bp.get("/treks")
@role_required("staff")
def assigned_treks(current_user):
    treks = (
        Trek.query.filter_by(assigned_staff_id=current_user.id)
        .order_by(Trek.start_date.asc())
        .all()
    )
    return jsonify({"treks": [t.to_dict() for t in treks]}), 200


@staff_bp.put("/treks/<int:trek_id>")
@role_required("staff")
def update_assigned_trek(current_user, trek_id):
    trek = db.session.get(Trek, trek_id)
    if not trek:
        return jsonify({"error": "Trek not found."}), 404
    if trek.assigned_staff_id != current_user.id:
        return jsonify({"error": "Only the assigned staff member can manage this trek."}), 403

    data = request.get_json(silent=True) or {}
    if "available_slots" in data:
        try:
            avail = int(data["available_slots"])
            if avail < 0 or avail > trek.total_slots:
                return jsonify({"error": f"Available slots must be between 0 and {trek.total_slots}."}), 400
            trek.available_slots = avail
        except (TypeError, ValueError):
            return jsonify({"error": "Available slots must be an integer."}), 400

    if "status" in data:
        new_status = data["status"]
        if new_status not in ("Open", "Started", "Closed", "Completed"):
            return jsonify({"error": "Staff can only set status to Open, Started, Closed, or Completed."}), 400
        trek.status = new_status
        if new_status == "Completed":
            Booking.query.filter_by(trek_id=trek.id, status="Booked").update({"status": "Completed"})

    if "instructions" in data:
        trek.instructions = (data["instructions"] or "").strip()

    db.session.commit()
    cache.delete_pattern("treks:*")
    return jsonify({"message": "Trek updated.", "trek": trek.to_dict()}), 200


@staff_bp.get("/treks/<int:trek_id>/participants")
@role_required("staff")
def trek_participants(current_user, trek_id):
    trek = db.session.get(Trek, trek_id)
    if not trek:
        return jsonify({"error": "Trek not found."}), 404
    if trek.assigned_staff_id != current_user.id:
        return jsonify({"error": "Only the assigned staff member can view participants."}), 403

    bookings = (
        Booking.query.filter_by(trek_id=trek.id)
        .order_by(Booking.booking_date.desc())
        .all()
    )
    return jsonify({
        "trek": trek.to_dict(),
        "participants": [b.to_dict() for b in bookings],
    }), 200
