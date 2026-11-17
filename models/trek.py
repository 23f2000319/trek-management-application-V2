from models.database import db

class Trek(db.Model):

    id = db.Column(db.Integer,primary_key=True)
    name = db.Column(db.String(100))
    location = db.Column(db.String(100))
    difficulty = db.Column(db.String(20))
    duration = db.Column(db.Integer)
    available_slots = db.Column(db.Integer)
    start_date = db.Column(db.String(20))
    end_date = db.Column(db.String(20))
    status = db.Column(db.String(20),default="Open")
    staff_id = db.Column(db.Integer)
