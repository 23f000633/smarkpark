from flask import Flask, render_template, redirect, request, session
from backend.schema import *
from datetime import datetime
from sqlalchemy import func  #   SQL functions in sqlalchemy


app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///parkodb.sqlite3"
app.config["SECRET_KEY"] = "fasdflk4qe4lkjadf9dfasdfasdfasdapeerflqfgsadgfasr3452345fdr5234p9awerj345934roqwtrwpoerq34"
db.init_app(app)
app.app_context().push()





@app.route('/')
def homepage():
    try: 
        user = User.query.filter_by(username=session['username']).first()
        if user.role == 0:
            return redirect('/admin_dashboard')
        elif user.role == 1: 
            return redirect('/user_dashbaord')
    except:
        return render_template('home-page.html')
    return  render_template('home-page.html')


@app.route('/login', methods = ['GET', 'POST'])
def user_login():    
    if request.method == "POST":
        username = request.form.get('username')
        pwd =  request.form.get("password")
        user = db.session.query(User).filter_by(username=username, password=pwd ).first() # get existing user 
        if user and user.role == 0:
            session['username'] = username
            session['password'] = pwd 
            return redirect('/admin_dashboard')
        elif user and user.role == 1:
            session['username'] = username
            session['password'] = pwd  
            return redirect('/user_dashbaord')
        else : 
            print("invalid username or passowrd")
            return render_template('login.html', msg ="Invalid username and password.!")
    
    return  render_template('login.html', msg ="")

@app.route('/register',methods = ['GET', 'POST'])
def user_signup():
    if request.method == "POST":
        username = request.form.get('username')
        user_email = request.form.get('email')
        pwd = request.form.get('pwd')
        user = User.query.filter_by(email=user_email).first() #Get existing user 
        if not user: 
            new_user = User(username=username, password=pwd, email=user_email)
            db.session.add(new_user)
            db.session.commit()
            return render_template('login.html', msg ="")
        else:
            return render_template('signup.html', msg ="User already existsed !")
    return render_template('signup.html', msg = "")
 
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


@app.route('/user_dashbaord', methods=['POST','GET'])
def user_dashboard():
    lot = Parking_lot.query.all()
    # username = session.get('username')
    # if request.method == 'POST':
    print(lot)
    return render_template('user_dashboard.html', parking_lots=lot)



@app.route('/user_dashboard/book-spot/<lot_id>', methods=['POST','GET'])
def book_spots(lot_id):
    lot = Parking_lot.query.get(lot_id)
    if request.method == 'POST':
        id = request.form.get('lot_id')
        phone = request.form.get('phone')
        vehical = request.form.get('vehical_no')
        leaving_date = request.form.get('leaving_date')
        park_date = request.form.get('park_date')
        price = request.form.get('price')
        total = (leaving_date - park_date )*price


        
    return render_template('bookspot.html', Parking_lot=lot)

@app.route('/user_dashboard/release')
def hello():
    return render_template('release-spot.html')

 
 
                                        # Admin routes 

@app.route("/admin_dashboard")
def admin_dashboard():
    username = session.get("username")
    if not username:
        return redirect("/login")
    
    user = User.query.filter_by(username=username).first()
    if user and user.role == 0:
        lot = Parking_lot.query.all() 
        
        return render_template('admin_dashboard.html',lots=lot)
    else:
        return "You're not an admin"
    
        # adding parking lot 
@app.route('/admin_dashboard/add_lot', methods=['POST','GET'])
def add_lot():
    if request.method == 'POST':
        location = request.form.get('location')
        price = request.form.get('price')
        pincode = request.form.get('pincode')
        address = request.form.get('address')
        no_of_spot = request.form.get('no_of_spot')
        lot = Parking_lot.query.filter_by(area_pincode=pincode).first()
        if not lot : 
            new_lot = Parking_lot(prime_location=location, price=price, area_pincode=pincode, address=address, no_of_spots=no_of_spot)
            db.session.add(new_lot)
            db.session.commit()
            return redirect('/admin_dashboard')
        else:
            return render_template('AddParkingLot.html', msg = "Parking lot is already exist!")
    return render_template('AddParkingLot.html', msg = "")


# delte parking lot     
@app.route('/admin_dashboard/delete_lot/<lot_id>')
def delete_parking_lot(lot_id):
    lot = Parking_lot.query.get(lot_id)
    db.session.delete(lot)
    db.session.commit()
    return redirect('/admin_dashboard')

# view the question parking lot 
@app.route("/admin_dashboard/view_lot/<lot_id>")
def view_parking_spot(lot_id):
    lot = Parking_lot.query.get(lot_id)
    if not lot :
         return '<h2 style="color:red">Parking lot  not found 404</h2>',404
    
    return render_template('parking_spot.html', lots=lot)



@app.route('/admin_dashboard/edith_lot/<lot_id>', methods=['POST', 'GET'])
def admin_spots(lot_id):
    lot = Parking_lot.query.get(lot_id) # fethcing parking lot  from db  
    if request.method == "POST":
        id = lot_id
        location = request.form.get("location")
        address = request.form.get("address")
        pincode = request.form.get("pincode")
        price = request.form.get("price")
        no_of_spot = request.form.get("no_of_spot")
        lot.parking_lot_id = id 
        lot.prime_location = location
        lot.address = address
        lot.area_pincode = pincode
        lot.price = price 
        lot.no_of_spots = no_of_spot
        db.session.commit()
        return redirect('/admin_dashboard')
    return render_template('edith_parking_lot.html', parking_lot=lot)



@app.route('/admin_dashboard/edith_user', methods=['POST','GET'])
def admin_user():
    users = User.query.all() 
    if not  users:
        return '<h2 style="color:red">User not found 404</h2>',404
    return render_template('edith_user.html', users=users)

# __________________________ methods ____________________________________
if __name__ == '__main__':
    app.run(debug=True)