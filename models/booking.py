from models.database import db

class Booking(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer)
    trek_id = db.Column(db.Integer)

    participant_name = db.Column(db.String(100))
    participant_age = db.Column(db.Integer)
    participant_gender = db.Column(db.String(20))
    participant_experience = db.Column(db.Integer)
    participant_contact = db.Column(db.String(20))
    participant_email = db.Column(db.String(120))

    booking_date = db.Column(db.String(50))
    status = db.Column(db.String(20), default="Booked")

    trek = db.relationship("Trek",primaryjoin="Booking.trek_id == Trek.id",foreign_keys=[trek_id])