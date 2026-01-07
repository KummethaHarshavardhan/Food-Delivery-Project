from flask import Flask, render_template, request, redirect, url_for, flash, session
import mysql.connector
import pandas as pd
from datetime import datetime,date, timedelta
import os
import smtplib
import random

app = Flask(__name__)
app.secret_key = "harsha_secret_key"
app.permanent_session_lifetime = timedelta(days=31)

EMAIL_ADDRESS = "harshakummetha62@gmail.com"        
EMAIL_PASSWORD = "cddq hypr tnnv rrpq" 

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Harsha@6281",    
        database="harsha_pickles"
    )


@app.route('/')
def home():
    order_items = []
    if session.get('logged_in'):
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT product, kgs FROM orders WHERE email=%s", (session['user_email'],))
        orders = cur.fetchall()
        conn.close()
        order_items = [f"{o['product']} ({o['kgs']} kg)" for o in orders]
    return render_template('home.html', order_items=order_items)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/product')
def product():
    return render_template('product.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/veg_pickle')
def veg_pickle():
    return render_template('veg_pickle.html')

@app.route('/non_veg_pickle')
def non_veg_pickle():
    return render_template('non_veg_pickle.html')

@app.route('/masalas')
def masalas():
    return render_template('masalas.html')

@app.route('/sweets')
def sweets():
    return render_template('sweets.html')

@app.route('/snacks')
def snacks():
    return render_template('snacks.html')

@app.route('/login_email')
def login_email():
    if session.get('logged_in'):
        username = session.get('username')
        return f"👋 You are already logged in, {username} sir/madam."
    return render_template('login_email.html')

@app.route('/send_email_otp', methods=['POST'])
def send_email_otp():
    username = request.form['username']
    email = request.form['email']

    otp = str(random.randint(100000, 999999))
    session['user_email'] = email
    session['otp'] = otp
    session['username'] = username  

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as smtp:
            smtp.starttls()
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            subject = "Your OTP for Login"
            body = f"Hello {username}, your OTP is {otp}"
            msg = f"Subject: {subject}\n\n{body}"
            smtp.sendmail(EMAIL_ADDRESS, email, msg)
    except Exception as e:
        flash(f"❌ Email sending failed: {str(e)}", "danger")
        return redirect(url_for('login_email'))

    flash("✅ OTP sent to your email", "success")
    return render_template('verify_email.html', email=email, username=username)

@app.route('/verify_email_otp', methods=['POST'])
def verify_email_otp():
    user_otp = request.form['otp']
    if user_otp == session.get('otp'):
        session['logged_in'] = True
        session['user_email'] = session.get('user_email')
        session['username'] = session.get('username')

        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE email=%s", (session['user_email'],))
        user = cur.fetchone()
        if not user:
            cur.execute("INSERT INTO users (name, email) VALUES (%s, %s)", (session['username'], session['user_email']))
            conn.commit()
            cur.execute("SELECT * FROM users WHERE email=%s", (session['user_email'],))
            user = cur.fetchone()
        session['user_id'] = user['id']
        conn.close()

        flash("✅ Email OTP Verified. Login Successful!", "success")
        return redirect(url_for('home'))
    else:
        flash("❌ Invalid OTP. Try again.", "danger")
        return redirect(url_for('login_email'))
    
@app.route('/profile')
def profile():
    if not session.get('logged_in'):
        return redirect(url_for('login_email'))
    return render_template("profile.html")


@app.route('/logout')
def logout():
    session.clear()
    flash("✅ Logged out successfully!", "success")
    return redirect(url_for('login_email'))


@app.route('/order', methods=['GET', 'POST'])
def order():
    if request.method == 'POST':
        name = request.form['name']
        mobile = request.form['userNumber']
        pincode = request.form['pincode']
        email = session['user_email']
        product = request.form['product']
        price = request.form['price']
        kgs = request.form['kgs']
        address = request.form['address']
        img=request.form['img']


        order_date = datetime.now()
        delivery_date = order_date + timedelta(days=3)
        order_date_str = order_date.strftime("%Y-%m-%d %H:%M:%S")
        delivery_date_str = delivery_date.strftime("%Y-%m-%d")

      
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO orders (name, mobile, pincode, email, product, price, kgs, address,img, order_date, delivery_date)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (name, mobile, pincode, email, product, price, kgs, address,img, order_date_str, delivery_date_str))
            conn.commit()
            conn.close()
            flash("✅ Order Successful! .", "success")
        except Exception as e:
            flash(f"❌ MySQL Error: {str(e)}", "danger")
            return redirect(url_for('order'))

        excel_file = "orders.xlsx"  
        

        data = {
            "Name": [name],
            "Mobile": [mobile],
            "Pincode": [pincode],
            "Email": [email],
            "Product": [product],
            "Price": [price],
            "Quantity (kgs)": [kgs],
            "Address": [address],
            "Order Date": [order_date_str],
            "Delivery Date": [delivery_date_str]
        }
        df = pd.DataFrame(data)

        try:
            if os.path.exists(excel_file):
                existing_df = pd.read_excel(excel_file, engine='openpyxl')
                final_df = pd.concat([existing_df, df], ignore_index=True)
                final_df.to_excel(excel_file, index=False, engine='openpyxl')
            else:
                df.to_excel(excel_file, index=False, engine='openpyxl')
        
        except Exception as e:
            flash(f"❌ Excel Error: {str(e)}", "danger")
            return redirect(url_for('order'))
        flash("", "success")
        return redirect(url_for('home'))

    return render_template('order.html')

@app.route('/store_items') 
def store_items(): 
    if not session.get('logged_in'): 
        flash("❌ Please login to view orders.") 
        return redirect(url_for('login_email')) 
    conn = get_db_connection() 
    cur = conn.cursor(dictionary=True) 
    cur.execute("SELECT * FROM orders WHERE email=%s ORDER BY order_date DESC", (session['user_email'],)) 
    orders = cur.fetchall() 
    conn.close() 
    for order in orders: 
    
        if isinstance(order['delivery_date'], datetime):
            order['delivery_date_str'] = order['delivery_date'].strftime('%Y-%m-%d')
            delivery_dt = order['delivery_date'].date()
        elif isinstance(order['delivery_date'], date):
            order['delivery_date_str'] = order['delivery_date'].isoformat()
            delivery_dt = order['delivery_date']
        else:
            order['delivery_date_str'] = str(order['delivery_date'])
            delivery_dt = datetime.strptime(order['delivery_date'], '%Y-%m-%d').date()
    
        if isinstance(order['order_date'], datetime):
            order['order_date_str'] = order['order_date'].strftime('%Y-%m-%d')
        elif isinstance(order['order_date'], date):
            order['order_date_str'] = order['order_date'].isoformat()
        else:
            order['order_date_str'] = str(order['order_date'])
      
        if delivery_dt <= datetime.now().date():
            order['bgcolor'] = "rgb(81,84,81)"
        else:
            order['bgcolor'] = None
        
    return render_template('store_items.html', order_items=orders)
@app.route('/track')
def track():
    product = request.args.get('product')
    lat = request.args.get('lat')
    lng = request.args.get('lng')

    return render_template("track.html", product=product, lat=lat,lng=lng)

@app.route("/qrpay")
def qrpay():
    amount = request.args.get("amount")
    return render_template("qrpay.html", amount=amount)

@app.route("/payment_success")
def payment_success():
    return "<h2 style='text-align:center;color:green;'>Payment Successful! ✔</h2>"

if __name__ == '__main__':
    print(app.url_map) 
    app.run(debug=True, host="0.0.0.0" , port=5007)



