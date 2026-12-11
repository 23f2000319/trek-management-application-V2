from datetime import datetime, timezone
from extensions import db


class Trek(db.Model):
    __tablename__ = "treks"

    VALID_DIFFICULTIES = ("Easy", "Moderate", "Hard")
    VALID_STATUSES = ("Pending", "Approved", "Open", "Started", "Closed", "Completed")

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False, index=True)
    location = db.Column(db.String(150), nullable=False, index=True)
    difficulty = db.Column(db.String(20), nullable=False, default="Moderate")
    duration_days = db.Column(db.Integer, nullable=False, default=1)
    total_slots = db.Column(db.Integer, nullable=False, default=10)
    available_slots = db.Column(db.Integer, nullable=False, default=10)
    assigned_staff_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="Open", index=True)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    instructions = db.Column(db.Text, default="Carry water, valid ID, and trekking shoes.")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    assigned_staff = db.relationship("User", back_populates="assigned_treks", lazy=True)
    bookings = db.relationship("Booking", back_populates="trek", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "location": self.location,
            "difficulty": self.difficulty,
            "duration_days": self.duration_days,
            "total_slots": self.total_slots,
            "available_slots": self.available_slots,
            "assigned_staff_id": self.assigned_staff_id,
            "assigned_staff_name": self.assigned_staff.name if self.assigned_staff else None,
            "status": self.status,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "instructions": self.instructions or "",
            "booked_count": sum(1 for b in self.bookings if b.status != "Cancelled"),
        }
