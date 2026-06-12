from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "change_this_secret"

BANGALORE_CITY = "Bangalore"
BANGALORE_AREAS = [
    "Whitefield", "Koramangala", "Indiranagar", "Jayanagar",
    "MG Road", "Bannerghatta", "Hebbal", "Yelahanka",
    "Marathahalli", "Electronic City"
]

def get_db_connection():
    conn = sqlite3.connect("buildconnect.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    if not os.path.exists("buildconnect.db"):
        open("buildconnect.db", "a").close()

    conn = get_db_connection()
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS contractors(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company TEXT,
        city TEXT,
        area TEXT,
        specialization TEXT,
        rating INTEGER,
        verified INTEGER,
        description TEXT
    )""")

    conn.commit()

    c.execute("PRAGMA table_info(contractors)")
    columns = [row[1] for row in c.fetchall()]
    if "area" not in columns:
        c.execute("ALTER TABLE contractors ADD COLUMN area TEXT DEFAULT ''")
    if "specialization" not in columns:
        c.execute("ALTER TABLE contractors ADD COLUMN specialization TEXT DEFAULT ''")
    if "rating" not in columns:
        c.execute("ALTER TABLE contractors ADD COLUMN rating INTEGER DEFAULT 0")
    if "verified" not in columns:
        c.execute("ALTER TABLE contractors ADD COLUMN verified INTEGER DEFAULT 0")
    if "description" not in columns:
        c.execute("ALTER TABLE contractors ADD COLUMN description TEXT DEFAULT ''")

    conn.commit()
    c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_contractors_unique ON contractors(company, city, area, specialization)")

    seed_data = [
        ("Apex Builders", BANGALORE_CITY, "Koramangala", "Home Renovation", 5, 1, "Trusted for premium residential remodels."),
        ("UrbanFix Interiors", BANGALORE_CITY, "Indiranagar", "Interior Design", 5, 1, "Modern interiors for homes and stores."),
        ("SafeHands Electrical", BANGALORE_CITY, "Whitefield", "Electrical", 4, 1, "Fast service for homes and offices."),
        ("FlowPro Plumbing", BANGALORE_CITY, "Jayanagar", "Plumbing", 5, 1, "Reliable plumbing solutions across Bangalore."),
        ("GreenBuild Contractors", BANGALORE_CITY, "Hebbal", "Commercial Fit-Out", 4, 1, "Expert teams for commercial projects."),
    ]

    for contractor in seed_data:
        c.execute("""INSERT OR IGNORE INTO contractors(company, city, area, specialization, rating, verified, description)
                     VALUES(?,?,?,?,?,?,?)""", contractor)

    conn.commit()
    conn.close()

def get_featured_contractors(limit=4):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM contractors WHERE city=? ORDER BY rating DESC LIMIT ?", (BANGALORE_CITY, limit))
    data = c.fetchall()
    conn.close()
    return data

@app.route("/")
def home():
    return render_template(
        "home.html",
        areas=BANGALORE_AREAS,
        top_contractors=get_featured_contractors(),
        selected_city=BANGALORE_CITY
    )

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        role = request.form.get("role", "customer")

        if not username or not password:
            flash("Please enter both username and password.")
            return render_template("register.html")

        conn = get_db_connection()
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users(username,password,role) VALUES(?,?,?)",
                      (username, password, role))
            conn.commit()
            flash("Registered successfully. Please log in.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Username already exists.")
        finally:
            conn.close()

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()

        if user:
            session["user"] = user[1]
            session["role"] = user[3]
            return redirect(url_for("dashboard"))

        flash("Invalid credentials.")

    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if not session.get("user"):
        return redirect(url_for("login"))

    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM contractors WHERE city=?", (BANGALORE_CITY,))
    contractor_count = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM users")
    user_count = c.fetchone()[0]
    conn.close()

    return render_template(
        "dashboard.html",
        user=session["user"],
        role=session["role"],
        contractor_count=contractor_count,
        user_count=user_count,
        areas=BANGALORE_AREAS[:6]
    )

@app.route("/contractors", methods=["GET", "POST"])
def contractors():
    selected_area = request.values.get("area", "")
    selected_specialization = request.values.get("specialization", "").strip()
    message = None

    conn = get_db_connection()
    c = conn.cursor()

    if request.method == "POST":
        company = request.form.get("company", "").strip()
        area = request.form.get("area", "").strip()
        specialization = request.form.get("specialization", "").strip()
        city = request.form.get("city", BANGALORE_CITY).strip() or BANGALORE_CITY

        if city.lower() != BANGALORE_CITY.lower():
            message = "Only Bangalore contractors are accepted."
        elif not company or not area or not specialization:
            message = "Company, area, and specialization are required."
        elif area not in BANGALORE_AREAS:
            message = "Please choose a valid Bangalore area."
        else:
            c.execute("""INSERT OR IGNORE INTO contractors(company, city, area, specialization, rating, verified, description)
                         VALUES(?,?,?,?,?,?,?)""",
                      (company, city, area, specialization, 4, 1, "Verified Bangalore partner."))
            conn.commit()
            flash("Contractor added successfully.")

    query = "SELECT * FROM contractors WHERE city=?"
    params = [BANGALORE_CITY]
    if selected_area:
        query += " AND area=?"
        params.append(selected_area)
    if selected_specialization:
        query += " AND specialization LIKE ?"
        params.append(f"%{selected_specialization}%")
    query += " ORDER BY rating DESC"
    c.execute(query, params)
    contractors = c.fetchall()
    conn.close()

    return render_template(
        "contractors.html",
        contractors=contractors,
        areas=BANGALORE_AREAS,
        selected_area=selected_area,
        selected_specialization=selected_specialization,
        selected_city=BANGALORE_CITY,
        message=message
    )

@app.route("/contractor/<int:contractor_id>")
def contractor_detail(contractor_id):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM contractors WHERE id=?", (contractor_id,))
    contractor = c.fetchone()
    conn.close()

    if not contractor:
        flash("Contractor not found.")
        return redirect(url_for("contractors"))

    return render_template("contractor_detail.html", contractor=contractor)

@app.route("/admin")
def admin():
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM contractors WHERE city=?", (BANGALORE_CITY,))
    contractor_count = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM users")
    user_count = c.fetchone()[0]
    conn.close()

    return render_template("admin.html", contractor_count=contractor_count, user_count=user_count)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
