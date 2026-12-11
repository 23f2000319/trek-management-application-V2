import os
import threading
from flask import Blueprint, request, jsonify, send_file, current_app
from extensions import db, cache
from models.trek import Trek
from models.booking import Booking
from models.export_job import ExportJob
from routes.decorators import role_required

user_bp = Blueprint("user", __name__, url_prefix="/api/user")


@user_bp.get("/treks")
@role_required("user")
def browse_treks(current_user):
    q = (request.args.get("q") or "").strip()
    difficulty = (request.args.get("difficulty") or "").strip()
    location = (request.args.get("location") or "").strip()
    max_duration = (request.args.get("max_duration") or "").strip()

    cache_key = f"treks:open:{q}:{difficulty}:{location}:{max_duration}"
    cached = cache.get_json(cache_key)
    if cached is not None:
        return jsonify({"treks": cached, "cached": True}), 200

    query = Trek.query.filter(Trek.status.in_(["Open", "Approved"]))
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(Trek.name.ilike(like), Trek.location.ilike(like)))
    if difficulty:
        query = query.filter_by(difficulty=difficulty)
    if location:
        query = query.filter(Trek.location.ilike(f"%{location}%"))
    if max_duration:
        try:
            query = query.filter(Trek.duration_days <= int(max_duration))
        except ValueError:
            pass

    treks = [t.to_dict() for t in query.order_by(Trek.start_date.asc()).all()]
    cache.set_json(cache_key, treks)
    return jsonify({"treks": treks, "cached": False}), 200


@user_bp.post("/treks/<int:trek_id>/book")
@role_required("user")
def book_trek(current_user, trek_id):
    trek = db.session.get(Trek, trek_id)
    if not trek:
        return jsonify({"error": "Trek not found."}), 404
    if trek.status != "Open":
        return jsonify({"error": "Booking is only allowed for Open treks."}), 400

    existing = Booking.query.filter_by(
        user_id=current_user.id, trek_id=trek.id, status="Booked"
    ).first()
    if existing:
        return jsonify({"error": "You have already booked this trek."}), 409

    if trek.available_slots <= 0:
        return jsonify({"error": "No available slots remaining for this trek."}), 400

    booking = Booking(user_id=current_user.id, trek_id=trek.id, status="Booked")
    trek.available_slots -= 1
    db.session.add(booking)
    db.session.commit()
    cache.delete_pattern("treks:*")
    return jsonify({"message": "Trek booked successfully.", "booking": booking.to_dict()}), 201


@user_bp.post("/bookings/<int:booking_id>/cancel")
@role_required("user")
def cancel_booking(current_user, booking_id):
    booking = db.session.get(Booking, booking_id)
    if not booking or booking.user_id != current_user.id:
        return jsonify({"error": "Booking not found."}), 404
    if booking.status != "Booked":
        return jsonify({"error": "Only active bookings can be cancelled."}), 400

    booking.status = "Cancelled"
    if booking.trek and booking.trek.available_slots < booking.trek.total_slots:
        booking.trek.available_slots += 1
    db.session.commit()
    cache.delete_pattern("treks:*")
    return jsonify({"message": "Booking cancelled.", "booking": booking.to_dict()}), 200


@user_bp.get("/bookings")
@role_required("user")
def my_bookings(current_user):
    bookings = (
        Booking.query.filter_by(user_id=current_user.id)
        .order_by(Booking.booking_date.desc())
        .all()
    )
    return jsonify({"bookings": [b.to_dict() for b in bookings]}), 200


@user_bp.post("/exports/csv")
@role_required("user")
def trigger_csv_export(current_user):
    from tasks.jobs import export_user_history_csv, run_export_user_history_csv

    job = ExportJob(user_id=current_user.id, status="Pending")
    db.session.add(job)
    db.session.commit()

    if cache.client is not None:
        try:
            async_res = export_user_history_csv.delay(job.id)
            job.task_id = async_res.id
            db.session.commit()
            return jsonify({"message": "CSV export queued in Celery.", "job": job.to_dict()}), 202
        except Exception:
            pass

    app_obj = current_app._get_current_object()
    threading.Thread(
        target=run_export_user_history_csv, args=(job.id, app_obj), daemon=True
    ).start()
    return jsonify({"message": "CSV export started in background.", "job": job.to_dict()}), 202


@user_bp.get("/exports")
@role_required("user")
def list_exports(current_user):
    jobs = (
        ExportJob.query.filter_by(user_id=current_user.id)
        .order_by(ExportJob.created_at.desc())
        .limit(10)
        .all()
    )
    return jsonify({"exports": [j.to_dict() for j in jobs]}), 200


@user_bp.get("/exports/<int:job_id>/download")
@role_required("user")
def download_export(current_user, job_id):
    job = db.session.get(ExportJob, job_id)
    if not job or job.user_id != current_user.id:
        return jsonify({"error": "Export job not found."}), 404
    if job.status != "Completed" or not job.file_path or not os.path.exists(job.file_path):
        return jsonify({"error": "CSV file is not ready."}), 400
    return send_file(job.file_path, as_attachment=True, download_name=os.path.basename(job.file_path))
