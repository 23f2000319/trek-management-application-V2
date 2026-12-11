import csv
import json
import os
import smtplib
import urllib.request
from datetime import date, datetime, timedelta, timezone
from email.message import EmailMessage
from sqlalchemy import func
import sys
from config import Config, EXPORT_DIR, REPORT_DIR
from extensions import db
from models.user import User
from models.trek import Trek
from models.booking import Booking
from models.export_job import ExportJob
from tasks.celery_app import celery_app


def _get_flask_app():

    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)

    from app import create_app
    return create_app()


def _send_notification(to_email, subject, html_body, text_body):
    """Send via SMTP if configured; otherwise log/save locally for demo."""
    if Config.MAIL_HOST:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = Config.MAIL_FROM
        msg["To"] = to_email
        msg.set_content(text_body)
        msg.add_alternative(html_body, subtype="html")

        with smtplib.SMTP(Config.MAIL_HOST, Config.MAIL_PORT, timeout=10) as server:
            if Config.MAIL_USE_TLS:
                server.starttls()

            if Config.MAIL_USER:
                server.login(Config.MAIL_USER, Config.MAIL_PASSWORD)

            server.send_message(msg)

        return "smtp"

    if Config.GCHAT_WEBHOOK_URL:
        try:
            req = urllib.request.Request(
                Config.GCHAT_WEBHOOK_URL,
                data=json.dumps({"text": f"*{subject}*\n{text_body}"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(req, timeout=5)
        except Exception:
            pass

    return "local_log"


@celery_app.task(name="tasks.jobs.send_daily_trek_reminders")
def send_daily_trek_reminders():
    app = _get_flask_app()
    with app.app_context():
        today = date.today()
        upcoming_limit = today + timedelta(days=3)

        bookings = (
            Booking.query.join(Trek)
            .filter(
                Booking.status == "Booked",
                Trek.status == "Open",
                Trek.start_date >= today,
                Trek.start_date <= upcoming_limit,
            )
            .all()
        )

        reminders = []
        for b in bookings:
            text = (
                f"Hi {b.user.name}, reminder for your upcoming trek '{b.trek.name}' "
                f"at {b.trek.location} starting on {b.trek.start_date.isoformat()}. "
                f"Instructions: {b.trek.instructions}"
            )
            html = f"<p>{text}</p>"
            channel = _send_notification(b.user.email, f"Upcoming Trek Reminder: {b.trek.name}", html, text)
            reminders.append({"user": b.user.email, "trek": b.trek.name, "start_date": b.trek.start_date.isoformat(), "channel": channel})

        return {"sent_count": len(reminders), "reminders": reminders}


@celery_app.task(name="tasks.jobs.generate_monthly_activity_report")
def generate_monthly_activity_report():
    app = _get_flask_app()
    with app.app_context():
        os.makedirs(REPORT_DIR, exist_ok=True)
        now = datetime.now(timezone.utc)
        month_start = date(now.year, now.month, 1)

        treks_conducted = Trek.query.filter(Trek.start_date >= month_start).count()
        total_treks = Trek.query.count()
        participants_count = (
            db.session.query(func.count(func.distinct(Booking.user_id)))
            .filter(Booking.status != "Cancelled")
            .scalar()
            or 0
        )
        popular = (
            db.session.query(Trek.name, Trek.location, func.count(Booking.id).label("cnt"))
            .outerjoin(Booking, db.and_(Booking.trek_id == Trek.id, Booking.status != "Cancelled"))
            .group_by(Trek.id)
            .order_by(func.count(Booking.id).desc())
            .limit(5)
            .all()
        )

        rows_html = "".join(
            f"<tr><td>{r.name}</td><td>{r.location}</td><td>{r.cnt}</td></tr>" for r in popular
        )
        html_report = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>TrekMate Monthly Activity Report</title></head>
<body style="font-family: Arial, sans-serif; margin: 24px;">
  <h2>TrekMate Monthly Activity Report ({now.strftime('%B %Y')})</h2>
  <ul>
    <li><strong>Total Treks in System:</strong> {total_treks}</li>
    <li><strong>Treks This Month:</strong> {treks_conducted}</li>
    <li><strong>Total Participating Users:</strong> {participants_count}</li>
  </ul>
  <h3>Popular Treks</h3>
  <table border="1" cellpadding="6" cellspacing="0">
    <thead><tr><th>Trek Name</th><th>Location</th><th>Bookings</th></tr></thead>
    <tbody>{rows_html}</tbody>
  </table>
</body>
</html>"""

        report_filename = f"monthly_report_{now.strftime('%Y_%m')}.html"
        report_path = os.path.join(REPORT_DIR, report_filename)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(html_report)

        admin = User.query.filter_by(role="admin").first()
        admin_email = admin.email if admin else "admin@trekmate.local"
        _send_notification(
            admin_email,
            f"TrekMate Monthly Activity Report - {now.strftime('%B %Y')}",
            html_report,
            f"Monthly report generated: {total_treks} total treks, {participants_count} participants.",
        )
        return {"report_path": report_path, "html": html_report}


def run_export_user_history_csv(export_job_id, app=None):
    app = app or _get_flask_app()
    with app.app_context():
        job = db.session.get(ExportJob, export_job_id)
        if not job:
            return {"error": "ExportJob not found"}

        try:
            job.status = "Processing"
            db.session.commit()

            os.makedirs(EXPORT_DIR, exist_ok=True)
            filename = f"trekking_history_user_{job.user_id}_job_{job.id}.csv"
            file_path = os.path.join(EXPORT_DIR, filename)

            bookings = (
                Booking.query.filter_by(user_id=job.user_id)
                .order_by(Booking.booking_date.desc())
                .all()
            )

            with open(file_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "User ID",
                    "Trek Name",
                    "Location",
                    "Booking Status",
                    "Start Date",
                    "End Date",
                    "Booking Date",
                ])
                for b in bookings:
                    writer.writerow([
                        b.user_id,
                        b.trek.name if b.trek else "",
                        b.trek.location if b.trek else "",
                        b.status,
                        b.trek.start_date.isoformat() if b.trek and b.trek.start_date else "",
                        b.trek.end_date.isoformat() if b.trek and b.trek.end_date else "",
                        b.booking_date.isoformat() if b.booking_date else "",
                    ])

            job.file_path = file_path
            job.status = "Completed"
            job.completed_at = datetime.now(timezone.utc)
            db.session.commit()

            if job.user:
                _send_notification(
                    job.user.email,
                    "TrekMate CSV Export Ready",
                    f"<p>Your trekking history CSV export (Job #{job.id}) is ready to download.</p>",
                    f"Your trekking history CSV export (Job #{job.id}) is ready to download.",
                )
            return {"job_id": job.id, "file_path": file_path, "status": "Completed"}
        except Exception as exc:
            job.status = "Failed"
            job.error_message = str(exc)[:280]
            db.session.commit()
            return {"job_id": job.id, "status": "Failed", "error": str(exc)}


@celery_app.task(name="tasks.jobs.export_user_history_csv")
def export_user_history_csv(export_job_id):
    return run_export_user_history_csv(export_job_id)
