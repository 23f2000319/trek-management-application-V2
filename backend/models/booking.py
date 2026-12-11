from datetime import datetime, timezone
from extensions import db


class Booking(db.Model):
    __tablename__ = "bookings"

    VALID_STATUSES = ("Booked", "Cancelled", "Completed")

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    trek_id = db.Column(db.Integer, db.ForeignKey("treks.id"), nullable=False, index=True)
    booking_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Booked", index=True)

    user = db.relationship("User", back_populates="bookings", lazy=True)
    trek = db.relationship("Trek", back_populates="bookings", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "user_name": self.user.name if self.user else None,
            "user_email": self.user.email if self.user else None,
            "trek_id": self.trek_id,
            "trek_name": self.trek.name if self.trek else None,
            "location": self.trek.location if self.trek else None,
            "difficulty": self.trek.difficulty if self.trek else None,
            "duration_days": self.trek.duration_days if self.trek else None,
            "start_date": self.trek.start_date.isoformat() if self.trek and self.trek.start_date else None,
            "end_date": self.trek.end_date.isoformat() if self.trek and self.trek.end_date else None,
            "trek_status": self.trek.status if self.trek else None,
            "booking_date": self.booking_date.isoformat() if self.booking_date else None,
            "status": self.status,
        }
