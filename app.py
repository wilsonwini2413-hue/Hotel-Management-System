
from flask import Flask, render_template, request, redirect, url_for, session, send_file
import sqlite3
from datetime import datetime
from reportlab.pdfgen import canvas

app = Flask(__name__)
app.secret_key = "hotel_secret"

def get_db():
    return sqlite3.connect("hotel.db")

def init_db():
    conn=get_db()
    c=conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS customers(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        mobile TEXT,
        address TEXT,
        checkin TEXT,
        checkout TEXT,
        days INTEGER,
        room_type TEXT,
        total_bill REAL
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS users(
        username TEXT PRIMARY KEY,
        password TEXT
    )""")
    c.execute("SELECT * FROM users WHERE username='admin'")
    if not c.fetchone():
        c.execute("INSERT INTO users VALUES('admin','1234')")
    conn.commit()
    conn.close()

def calc_days(ci,co):
    d1=datetime.strptime(ci,"%Y-%m-%d")
    d2=datetime.strptime(co,"%Y-%m-%d")
    return (d2-d1).days

@app.route("/",methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=request.form["username"]
        p=request.form["password"]
        conn=get_db()
        c=conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?",(u,p))
        r=c.fetchone()
        conn.close()
        if r:
            session["user"]=u
            return redirect("/dashboard")
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")
    return render_template("dashboard.html")

@app.route("/add_customer",methods=["GET","POST"])
def add_customer():
    if request.method=="POST":
        name=request.form["name"]
        mobile=request.form["mobile"]
        address=request.form["address"]
        checkin=request.form["checkin"]
        checkout=request.form["checkout"]
        days=calc_days(checkin,checkout)

        conn=get_db()
        c=conn.cursor()
        c.execute("INSERT INTO customers(name,mobile,address,checkin,checkout,days,room_type,total_bill) VALUES(?,?,?,?,?,?,?,?)",
        (name,mobile,address,checkin,checkout,days,"",0))
        conn.commit()
        conn.close()

        return redirect("/dashboard")

    return render_template("add_customer.html")

@app.route("/customers")
def customers():
    conn=get_db()
    c=conn.cursor()
    c.execute("SELECT * FROM customers")
    rows=c.fetchall()
    conn.close()
    return render_template("customers.html",rows=rows)

@app.route("/restaurant",methods=["GET","POST"])
def restaurant():
    menu={
    "Biriyani":180,"Fried Rice":150,"Chicken Gravy":200,"Chicken 65":220,
    "Chappathi":40,"Idly":30,"Dosa":50,"Poori":40,"Vada":25,"Tea":15,"Coffee":20,"Water Bottle":20
    }

    total=0
    if request.method=="POST":
        for item,price in menu.items():
            qty=int(request.form.get(item,0))
            total+=qty*price
        session["food_cost"]=total

    return render_template("restaurant.html",menu=menu,total=total)

@app.route("/total")
def total():
    conn=get_db()
    c=conn.cursor()
    c.execute("SELECT days FROM customers ORDER BY id DESC LIMIT 1")
    r=c.fetchone()
    days=r[0] if r else 0

    room_cost=2000*days
    food=session.get("food_cost",0)
    maintenance=days*500
    total=room_cost+food+maintenance

    session["total"]=total
    session["maintenance"]=maintenance
    return render_template("total.html",room=room_cost,food=food,maint=maintenance,total=total)

@app.route("/download")
def download():
    total=session.get("total",0)
    maint=session.get("maintenance",0)

    file="hotel_bill.pdf"
    c=canvas.Canvas(file)
    c.drawString(200,800,"HOTEL BILL")
    c.drawString(100,760,f"Total Bill: {total}")
    c.drawString(100,740,f"Maintenance: {maint}")
    c.save()
    return send_file(file,as_attachment=True)

if __name__=="__main__":
    init_db()
    app.run(debug=True)
