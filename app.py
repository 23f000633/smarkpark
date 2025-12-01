from flask import (
    Flask,
    render_template,
    redirect,
    request,
    session,
    url_for,
    
    
)
from backend.schema import db, User, Parking_lot, ParkingSpot, Reservation
from datetime import datetime
from sqlalchemy import func
from sqlalchemy.orm import joinedload
import sqlite3
app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///parkodb.sqlite3"
app.config["SECRET_KEY"] = (
    "fasdflk4qe4lkjadf9dfasdfasdfasdapeerflqfgsadgfasr3452345fdr5234p9awerj345934roqwtrwpoerq34"
)
db.init_app(app)
app.app_context().push()


# -----------------------------
# Helper functions
# -----------------------------
def get_current_user():
    username = session.get("username")
    if not username:
        return None
    return User.query.filter_by(username=username).first()


def login_required():
    user = get_current_user()
    if not user:
        return False, redirect(url_for("user_login"))
    return True, user


def admin_required():
    user = get_current_user()
    if not user:
        return False, redirect(url_for("user_login"))
    if user.role != 0:
        return False, "You're not an admin", 403
    return True, user


# -----------------------------
# Public / Auth routes
# -----------------------------
@app.route("/")
def homepage():
    """
    If user is logged in:
      - admin (role=0) -> admin dashboard
      - normal user (role=1) -> user dashboard
    else show landing page
    """
    try:
        user = get_current_user()
        if user:
            if user.role == 0:
                return redirect(url_for("admin_dashboard"))
            elif user.role == 1:
                return redirect(url_for("user_dashboard"))
    except Exception:
        pass
    return render_template("home-page.html")


@app.route("/login", methods=["GET", "POST"])
def user_login():
    if request.method == "POST":
        username = request.form.get("username")
        pwd = request.form.get("password")

        user = (
            db.session.query(User)
            .filter_by(username=username, password=pwd)
            .first()
        )

        if user and user.role == 0:
            session["username"] = username
            session["password"] = pwd
            return redirect(url_for("admin_dashboard"))
        elif user and user.role == 1:
            session["username"] = username
            session["password"] = pwd
            return redirect(url_for("user_dashboard"))
        else:
            return render_template(
                "login.html", msg="Invalid username and password.!"
            )

    return render_template("login.html", msg="")


@app.route("/register", methods=["GET", "POST"])
def user_signup():
    if request.method == "POST":
        username = request.form.get("username")
        user_email = request.form.get("email")
        pwd = request.form.get("pwd")

        user = User.query.filter_by(email=user_email).first()
        if not user:
            new_user = User(username=username, password=pwd, email=user_email)
            db.session.add(new_user)
            db.session.commit()
            return render_template("login.html", msg="")
        else:
            return render_template(
                "signup.html", msg="User already existed !"
            )

    return render_template("signup.html", msg="")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("homepage"))


# -----------------------------
# User routes
# -----------------------------

@app.route("/user_dashbaord", methods=["GET"])
def user_dashboard():
    # ✅ must be logged in
    ok, user_or_response = login_required()
    if not ok:
        return user_or_response  # redirect to login
    current_user = user_or_response


    if current_user.role == 0:
        return redirect(url_for("admin_dashboard"))
    
    # 1) Show all lots (for booking)
    lots = Parking_lot.query.all()

    # 2) Active reservations of this user (where spot is still occupied)
    active_reservations = (
        Reservation.query.join(ParkingSpot, Reservation.spot)
        .join(Parking_lot, ParkingSpot.lot)
        .filter(
            Reservation.user_id == current_user.user_id
        )
        .filter(ParkingSpot.is_occupied == True)
        .order_by(Reservation.Parking_date.desc())
        .all()
    )
  

    # 3) Recent history: last 10 reservations of this user (parked or released)
    recent_history = (
        Reservation.query.join(ParkingSpot, Reservation.spot)
        .join(Parking_lot, ParkingSpot.lot)
        .filter(Reservation.user_id == current_user.user_id)
        .filter(ParkingSpot.is_occupied == True)

        .order_by(Reservation.Parking_date.desc())
        .limit(10)
        .all()
    )


    return render_template(
        "user_dashboard.html",
        parking_lots=lots,
        # active_reservations=active_reservations,
        c_user=current_user,
        recent_history=recent_history,
    )

@app.route("/user_dashboard/profile", methods=["GET"])
def user_profile():
    # Must be logged in
    ok, user_or_response = login_required()
    if not ok:
        return user_or_response
    current_user = user_or_response

    # Total reservations by this user
    total_reservations = (
        Reservation.query
        .filter(Reservation.user_id == current_user.user_id)
        .count()
    )

    # Active reservations (spot still occupied)
    active_reservations = (
        Reservation.query
        .join(ParkingSpot, Reservation.spot_id == ParkingSpot.parking_spot_id)
        .filter(
            Reservation.user_id == current_user.user_id,
            ParkingSpot.is_occupied == True,
        )
        .count()
    )

    # Last 5 reservations with spot + lot info
    recent_reservations = (
        Reservation.query
        .options(
            joinedload(Reservation.spot)
            .joinedload(ParkingSpot.lot)
        )
        .filter(Reservation.user_id == current_user.user_id)
        .order_by(Reservation.Parking_date.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "user_profile.html",
        user=current_user,
        total_reservations=total_reservations,
        active_reservations=active_reservations,
        recent_reservations=recent_reservations,
    )

@app.route("/user_dashboard/summary", methods=["GET"])
def user_summary():
    # 1️⃣ Login check
    user = get_current_user()
    if not user:
        return redirect("/login")

    # 2️⃣ Calculate summary fields
    total_reservations = Reservation.query.filter_by(user_id=user.user_id).count()

    active_reservations = (
        Reservation.query
        .join(ParkingSpot, Reservation.spot_id == ParkingSpot.parking_spot_id)
        .filter(
            Reservation.user_id == user.user_id,
            ParkingSpot.is_occupied == True
        )
        .count()
    )

    # 3️⃣ Graph Data: Reservations per month for this user
    monthly_data = (
        db.session.query(
            func.strftime("%Y-%m", Reservation.Parking_date).label("month"),
            func.count(Reservation.reservation_id)
        )
        .filter(Reservation.user_id == user.user_id)
        .group_by("month")
        .order_by("month")
        .all()
    )

    months = [m[0] for m in monthly_data]
    counts = [m[1] for m in monthly_data]

    # 4️⃣ Graph: Occupied vs Free Spots (global or lot specific)
    total_spots = db.session.query(ParkingSpot).count()
    occupied_spots = db.session.query(ParkingSpot).filter_by(is_occupied=True).count()
    free_spots = total_spots - occupied_spots

    # 5️⃣ Pass all data to template
    return render_template(
        "user_summary.html",
        user=user,
        total_reservations=total_reservations,
        active_reservations=active_reservations,
        months=months,
        counts=counts,
        total_spots=total_spots,
        occupied_spots=occupied_spots,
        free_spots=free_spots
    )


@app.route("/user_dashboard/book-spot/<int:lot_id>", methods=["GET", "POST"])
def book_spots(lot_id):
    ok, user_or_response = login_required()
    if not ok:
        return user_or_response
    current_user = user_or_response

    lot = Parking_lot.query.get_or_404(lot_id)

    if request.method == "POST":
        phone = request.form.get("phone")
        vehicle_no = request.form.get("vehical_no")
        park_date_str = request.form.get("park_date")
        leaving_date_str = request.form.get("leaving_date")
      

        # Parse dates (adjust format according to your HTML input)
        # Example: if using <input type="datetime-local"> -> '%Y-%m-%dT%H:%M'
        try:
            #  for <input type="date"> (YYYY-MM-DD)
            park_date = datetime.strptime(park_date_str, "%Y-%m-%d")
            leaving_date = datetime.strptime(leaving_date_str, "%Y-%m-%d"
            )
        except ValueError:
            return render_template(
                "bookspot.html",
                parking_lot=lot,
                msg="Invalid date format. Please try again.",
            )

        if leaving_date <= park_date:
            return render_template(
                "bookspot.html",
                parking_lot=lot,
                msg="Leaving time must be after parking time.",
            )

        # Find one free spot in this lot
        free_spot = ParkingSpot.query.filter_by(
            lot_id=lot_id, is_occupied=False
        ).first()

        if not free_spot:
            return render_template(
                "bookspot.html",
                parking_lot=lot,
                msg="No available spots in this parking lot.",
            )

        # Calculate total cost (example: price per hour)
        delta = leaving_date - park_date
        hours = delta.total_seconds() / 3600
        if hours < 1:
            hours = 1  # minimum 1 hour
        total_cost = int(hours * lot.price)


        # Create reservation
        reservation = Reservation(
            phone_number=phone,
            user_id=current_user.user_id,
            spot_id=free_spot.parking_spot_id,
            vehicle_number=vehicle_no,  # schema uses Integer
            Parking_date=park_date,
            leaving_date=leaving_date,
            total_cost=total_cost,
        )

        db.session.add(reservation)

        # Mark spot as occupied
        free_spot.is_occupied = True
        db.session.commit()

        return redirect(url_for("user_dashboard"))
 
    return render_template("bookspot.html", parking_lot=lot, msg="")

@app.route("/user_dashboard/view_spot/<spot_id>", methods=["GET"])
def view_spot(spot_id):
    ok, user_or_response = login_required()
    if not ok:
        return user_or_response
    current_user = user_or_response

    parking_spot = ParkingSpot.query.get(spot_id)

    if not parking_spot:
        return "⚠ Spot not found!", 404

    return render_template("view-spot.html", user=current_user, spot=parking_spot)


    # 1) Login check
    ok, user_or_response = login_required()
    if not ok:
        return user_or_response
    user = user_or_response

    # 2) Reservation stats for this user
    total_reservations = Reservation.query.filter_by(user_id=user.user_id).count()

    active_reservations = (
        Reservation.query
        .join(ParkingSpot, Reservation.spot_id == ParkingSpot.parking_spot_id)
        .filter(
            Reservation.user_id == user.user_id,
            ParkingSpot.is_occupied == True
        )
        .count()
    )

    # 3) Recent 5 reservations with spot + lot details
    recent_reservations = (
        Reservation.query
        .options(
            joinedload(Reservation.spot).joinedload(ParkingSpot.lot)
        )
        .filter_by(user_id=user.user_id)
        .order_by(Reservation.Parking_date.desc())
        .limit(5)
        .all()
    )

    # 4) Package data for Jinja
    return render_template(
        "user_summary.html",
        user=user,
        total_reservations=total_reservations,
        active_reservations=active_reservations,
        recent_reservations=recent_reservations,
        today=datetime.utcnow().date()
    )



@app.route("/user_dashboard/release_spot/<spot_id>", methods=["POST", "GET"])
def release_parking_spot(spot_id):
    ok, user_or_response = login_required()
    if not ok:
        return user_or_response
    current_user = user_or_response

    spot = ParkingSpot.query.get(spot_id)

    if not spot:
        return "⚠ Spot not found!", 404

    if not spot:
        return ({"error": "Parking spot not found"}), 404
    
    if spot.is_occupied == "released":
        return ({"message": "Parking spot already released"}), 200
    
    spot.is_occupied = 0
    db.session.commit()

    return redirect(url_for('user_dashboard'))

@app.route("/user_dashboard/release_spot/<spot_id>", methods=[ "GET"])
def release_spot(spot_id):
    ok, user_or_response = login_required()
    if not ok:
        return user_or_response
    user = user_or_response

    # 1) Check if spot exists
    spot = ParkingSpot.query.get_or_404(spot_id)

    # 2) Find the active reservation for this spot that belongs to this user
    reservation = Reservation.query.filter_by(spot_id=spot_id, user_id=user.user_id).first()

    if not reservation:
        return "⚠ You have no reservation for this spot or not authorized!", 403

    # 3) Update reservation action and parking end time
    reservation.leaving_date = datetime.utcnow()

    # 4) Mark parking spot free
    spot.is_occupied = False

    # 5) Commit changes
    db.session.commit()

    return redirect(url_for("user_dashboard"))


# -----------------------------
# Admin routes
# -----------------------------
@app.route("/admin_dashboard")
def admin_dashboard():
    ok, user_or_response = admin_required()
    if not ok:
        # could be redirect or error tuple
        return user_or_response

    # All parking lots
    lots = Parking_lot.query.all()

    # Recent reservations: last 10
    recent_reservations = (
        Reservation.query.order_by(Reservation.Parking_date.desc())
        .limit(10)
        .all()
    )

    return render_template(
        "admin_dashboard.html",
        lots=lots,
        recent_reservations=recent_reservations,
    )

@app.route("/admin_dashboard/add_lot", methods=["GET", "POST"])
def add_lot():
    # 👉 you can wrap this in your admin_required() if you use that
    if request.method == "POST":
        lot_no = request.form.get("lot_no") # Only for creating spot_id 
        location = request.form.get("location")      # prime_location
        address = request.form.get("address")
        pincode = request.form.get("pincode")
        price = request.form.get("price")
        no_of_spots = request.form.get("no_of_spot")  # from form input

        # 1) Check if a lot with same pincode already exists
        existing = Parking_lot.query.filter_by(area_pincode=pincode).first()
        if existing:
            return render_template(
                "AddParkingLot.html",
                msg="Parking lot already exists for this pincode!"
            )

        # 2) Create the parking lot
        new_lot = Parking_lot(
            prime_location=location,
            address=address,
            area_pincode=int(pincode),
            price=int(price),
            no_of_spots=int(no_of_spots)
        )

        db.session.add(new_lot)
        # flush to get new_lot.parking_lot_id before commit
        db.session.flush()

        # 3) Auto-create parking spots for this lot
        # e.g. S1, S2, S3... or just blank spot_number if your schema allows
        for i in range(1, new_lot.no_of_spots + 1): 
            spot = ParkingSpot(
                lot_id=new_lot.parking_lot_id,
                parking_spot_id=f"{lot_no}-S{i}",       # or f"{location}-{i}" if you want
                is_occupied=False
            )
            db.session.add(spot)

        # 4) Finally commit everything 
        db.session.commit()

        return redirect(url_for("admin_dashboard"))

    # GET request
    return render_template("AddParkingLot.html", msg="")

@app.route("/admin_dashboard/delete_lot/<int:lot_id>")
def delete_parking_lot(lot_id):
    ok, user_or_response = admin_required()
    if not ok:
        return user_or_response

    lot = Parking_lot.query.get_or_404(lot_id)
    db.session.delete(lot)
    db.session.commit()
    return redirect(url_for("admin_dashboard"))


@app.route("/admin_dashboard/parking_lot_view/<int:lot_id>", methods=["GET"])
def parking_lot_view(lot_id):
    ok, user_or_response = admin_required()
    if not ok:
        return user_or_response
    current_admin = user_or_response

    # Load lot + its spots in one query
    lot = (
        Parking_lot.query
        .options(joinedload(Parking_lot.spots))
        .get_or_404(lot_id)
    )

    # lot.spots is a list of ParkingSpot objects
    return render_template(
        "parking_lot_view.html",
        user=current_admin,
        lot=lot,
        spots=lot.spots,
    )




@app.route("/admin_dashboard/edith_lot/<int:lot_id>", methods=["GET", "POST"])
def edit_parking_lot(lot_id):
    ok, user_or_response = admin_required()
    if not ok:
        return user_or_response

    lot = Parking_lot.query.get_or_404(lot_id)

    if request.method == "POST":
        location = request.form.get("location")
        address = request.form.get("address")
        pincode = request.form.get("pincode")
        price = request.form.get("price")
        no_of_spot = request.form.get("no_of_spot")

        lot.prime_location = location
        lot.address = address
        lot.area_pincode = int(pincode)
        lot.price = int(price)
        lot.no_of_spots = int(no_of_spot)

        db.session.commit()
        return redirect(url_for("admin_dashboard"))

    return render_template("edith_parking_lot.html", parking_lot=lot)


@app.route("/admin_dashboard/users", methods=["GET"])
def admin_user():
    ok, user_or_response = admin_required()
    if not ok:
        return user_or_response

      # Load users + their reservations + each reservation's spot + lot
    users = (
        User.query
        .options(
            joinedload(User.reservation)
            .joinedload(Reservation.spot)
            .joinedload(ParkingSpot.lot)
        )
        .all()
    )
    if not users:
        return "<h2 style='color:red'>User not found 404</h2>", 404
    return render_template("edith_user.html", users=users)


@app.route(
    "/admin_dashboard/reservations/<int:reservation_id>", methods=["GET"]
)
def view_reservation(reservation_id):
    ok, user_or_response = admin_required()
    if not ok:
        return user_or_response

    reservation = Reservation.query.get_or_404(reservation_id)
    return render_template("view_reservation.html", reservation=reservation)


@app.route(
    "/admin_dashboard/reservations/<int:reservation_id>/delete",
    methods=["POST", "GET"],
)
def delete_reservation(reservation_id):
    ok, user_or_response = admin_required()
    if not ok:
        return user_or_response

    reservation = Reservation.query.get_or_404(reservation_id)
    spot = reservation.spot
    if spot:
        spot.is_occupied = False
    db.session.delete(reservation)
    db.session.commit()
    return redirect(url_for("admin_dashboard"))


@app.route("/admin_dashboard/summary", methods=["GET"])
def admin_summary():
    ok, admin_or_response = admin_required()
    if not ok:
        return admin_or_response
    admin = admin_or_response

    # ---- 1. Monthly Reservation Trend (YYYY-MM) ----
    monthly_data = (
        db.session.query(
            func.strftime("%Y-%m", Reservation.Parking_date).label("month"),
            func.count(Reservation.reservation_id).label("total")
        )
        .group_by("month")
        .order_by("month")
        .all()
    )
    months = [m[0] for m in monthly_data]
    counts = [m[1] for m in monthly_data]

    # ---- 2. System Spot Status ----
    total_spots = db.session.query(func.count(ParkingSpot.parking_spot_id)).scalar()
    occupied_spots = db.session.query(func.count(ParkingSpot.parking_spot_id)).filter(ParkingSpot.is_occupied == True).scalar()
    free_spots = total_spots - occupied_spots

    # ---- 3. Reservation Count per Lot ----
    lot_reservation_data = (
        db.session.query(
            Parking_lot.prime_location,
            func.count(Reservation.reservation_id).label("total")
        )
        .join(ParkingSpot, Parking_lot.parking_lot_id == ParkingSpot.lot_id)
        .join(Reservation, Reservation.spot_id == ParkingSpot.parking_spot_id)
        .group_by(Parking_lot.prime_location)
        .order_by(func.count(Reservation.reservation_id).desc())
        .limit(5)
        .all()
    )
    lot_locations = [l[0] for l in lot_reservation_data]
    lot_counts = [l[1] for l in lot_reservation_data]

    # ---- 4. Available Spots Per Lot (Top 5 lots) ----
    lot_spot_data = (
        Parking_lot.query
        .options(joinedload(Parking_lot.spots))
        .limit(5)
        .all()
    )
    lot_names = []
    lot_total = []
    lot_free = []

    for lot in lot_spot_data:
        lot_names.append(lot.prime_location)
        lot_total.append(lot.no_of_spots)
        free = len([s for s in lot.spots if s.is_occupied == False])
        lot_free.append(free)
        lot_names.append(lot.prime_location)
        lot_total.append(lot.no_of_spots)
        lot_free.append(free)

    return render_template(
        "admin_summary.html",
        user=admin,
        months=months,
        counts=counts,
        total_spots=total_spots,
        occupied_spots=occupied_spots,
        free_spots=free_spots,
        lot_locations=lot_locations,
        lot_counts=lot_counts,
        lot_names=lot_names,
        lot_total=lot_total,
        lot_free=lot_free
    )



# -----------------------------
# Run the app
# -----------------------------
if __name__ == "__main__":
    app.run(debug=True)
