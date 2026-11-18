
import csv
import os
from datetime import date, datetime, timedelta
from flask import current_app
from app import celery
from celery.schedules import crontab
from models.database import db
from models.user import User
from models.trek import Trek
from models.booking import Booking

def _send_email(to, subject, html):
    # SMTP is optional for local demos; without configuration the message is logged.
    host = os.getenv("MAIL_SERVER")
    if not host:
        current_app.logger.info("Email preview to %s | %s | %s", to, subject, html)
        return False
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText
    msg = MIMEMultipart("alternative")
    msg["Subject"], msg["From"], msg["To"] = subject, os.getenv("MAIL_DEFAULT_SENDER", "trekmate@localhost"), to
    msg.attach(MIMEText(html, "html"))
    with smtplib.SMTP(host, int(os.getenv("MAIL_PORT", "587"))) as server:
        server.starttls()
        server.login(os.getenv("MAIL_USERNAME"), os.getenv("MAIL_PASSWORD"))
        server.sendmail(msg["From"], [to], msg.as_string())
    return True

@celery.task
def export_booking_history(user_id):
    user = User.query.get(user_id)
    if not user:
        return {"status":"error", "message":"User not found"}
    rows = Booking.query.filter_by(user_id=user_id).order_by(Booking.booking_date.desc()).all()
    filename = f"booking_history_{user_id}_{datetime.now():%Y%m%d%H%M%S}.csv"
    path = os.path.join(current_app.config["EXPORT_FOLDER"], filename)
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(["User ID", "Trek Name", "Location", "Booking Status", "Booking Date", "Start Date", "End Date"])
        for booking in rows:
            trek = Trek.query.get(booking.trek_id)
            if trek:
                writer.writerow([user_id, trek.name, trek.location, booking.status,
                                 booking.booking_date, trek.start_date, trek.end_date])
    _send_email(user.email, "Your TrekMate booking history is ready",
                f"<p>Your CSV export has been generated successfully: <strong>{filename}</strong>.</p><p>Log in to TrekMate to download it from your dashboard.</p>")
    return {"status":"done", "filename":filename}

@celery.task
def send_daily_reminders():
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    upcoming = Trek.query.filter(Trek.start_date == tomorrow, Trek.status.in_(["Open","Closed"])).all()
    sent = 0
    for trek in upcoming:
        for booking in Booking.query.filter_by(trek_id=trek.id, status="Booked").all():
            u = User.query.get(booking.user_id)
            if u:
                _send_email(u.email, f"Reminder: {trek.name}",
                    f"<h2>Your trek is coming up</h2><p>{trek.name} at {trek.location} starts on {trek.start_date}.</p><p>Instructions: {trek.instructions or 'Please arrive on time and follow your trek staff guidance.'}</p>")
                sent += 1
    return {"reminders":sent}

@celery.task
def send_monthly_activity_report():
    from sqlalchemy import func
    first_day = date.today().replace(day=1)
    last_month_end = first_day - timedelta(days=1)
    month_start = last_month_end.replace(day=1).isoformat()
    month_end = last_month_end.isoformat()
    conducted = Trek.query.filter(Trek.status=="Completed", Trek.end_date>=month_start, Trek.end_date<=month_end).all()
    participants = db.session.query(Booking.user_id).join(Trek, Booking.trek_id==Trek.id).filter(
        Booking.status=="Completed", Trek.end_date>=month_start, Trek.end_date<=month_end).distinct().count()
    popular = db.session.query(Trek.name, func.count(Booking.id).label("total")).join(
        Booking, Booking.trek_id==Trek.id).filter(Trek.end_date>=month_start, Trek.end_date<=month_end
        ).group_by(Trek.id).order_by(func.count(Booking.id).desc()).limit(5).all()
    admin_user = User.query.filter_by(role="admin").first()
    if admin_user:
        items = "".join(f"<li>{name}: {count} bookings</li>" for name,count in popular) or "<li>No bookings</li>"
        html = f"<h2>Monthly TrekMate Activity Report</h2><p>Period: {month_start} to {month_end}</p><p>Treks conducted: {len(conducted)}</p><p>Users participated: {participants}</p><h3>Popular treks</h3><ol>{items}</ol>"

        report_email = os.getenv("REPORT_EMAIL", admin_user.email)

        _send_email(report_email, "Monthly TrekMate Activity Report", html)
    return {"treks_conducted":len(conducted), "participants":participants}

# Celery Beat schedule: reminders daily at 08:00 and report on day one at 08:15.
celery.conf.timezone = "Asia/Kolkata"
celery.conf.enable_utc = True
celery.conf.beat_schedule = {
    "daily-trek-reminders": {"task":"tasks.send_daily_reminders", "schedule": crontab(hour=8, minute=0)},
    "monthly-trek-report": {"task":"tasks.send_monthly_activity_report", "schedule": crontab(day_of_month=1, hour=8, minute=15)}
}
