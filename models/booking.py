
from models.database import db
from datetime import datetime

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey("trek.id"), nullable=False)
    participant_name = db.Column(db.String(100))
    participant_age = db.Column(db.Integer)
    participant_gender = db.Column(db.String(20))
    participant_experience = db.Column(db.String(100))
    participant_contact = db.Column(db.String(20))
    participant_email = db.Column(db.String(120))
    booking_date = db.Column(db.String(50), default=lambda: datetime.now().isoformat(timespec="seconds"))
    status = db.Column(db.String(30), default="Booked")
    trek = db.relationship("Trek", foreign_keys=[trek_id])
