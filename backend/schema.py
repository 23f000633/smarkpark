from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
db = SQLAlchemy()

class User(db.Model):
    user_id = db.Column(db.Integer, primary_key = True )
    username = db.Column(db.String, unique = True, nullable=False)
    email = db.Column(db.String, unique = True, nullable=False)
    password = db.Column(db.String, nullable=False)
    role = db.Column(db.Integer,default=1)
     # One user can have many reservations
    reservation = db.relationship('Reservation', back_populates='user', cascade='all,delete-orphan')

class ParkingSpot(db.Model):
    parking_spot_id = db.Column(db.String, primary_key = True)
    is_occupied = db.Column(db.Boolean, default=False ) 
    lot_id = db.Column(db.Integer, db.ForeignKey('parking_lot.parking_lot_id'), nullable=False)

    lot = db.relationship('Parking_lot', back_populates='spots')  # Relationship back to ParkingLot
    reservation = db.relationship('Reservation', back_populates='spot', cascade='all, delete-orphan', lazy=True) 

class Parking_lot(db.Model):
    parking_lot_id = db.Column(db.Integer, primary_key = True)
    prime_location = db.Column(db.String, nullable=False)
    area_pincode = db.Column(db.Integer,unique=True,nullable=False)
    address = db.Column(db.String, nullable=False)
    price = db.Column(db.Integer,nullable=False)
    no_of_spots = db.Column(db.Integer,nullable=False)
    # Relationship: One parking lot has many spots
    spots = db.relationship('ParkingSpot', back_populates='lot', cascade='all, delete-orphan')


class Reservation(db.Model):
    reservation_id = db.Column(db.Integer, primary_key = True)
    phone_number = db.Column(db.Integer,nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)
    spot_id = db.Column(db.Integer, db.ForeignKey('parking_spot.parking_spot_id'), nullable=False)
    vehicle_number = db.Column(db.String, nullable=False)
    Parking_date = db.Column(db.DateTime, default=datetime.utcnow)
    leaving_date = db.Column(db.DateTime, nullable=False)
    total_cost = db.Column(db.Integer, nullable=False)

    # user = db.relationship('User', back_populates='reserve', cascade='all, delete-orphan', lazy=True)
     # Relationships to both User and ParkingSpot
    user = db.relationship('User', back_populates='reservation')
    spot = db.relationship('ParkingSpot', back_populates='reservation')
    
