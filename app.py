from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "healtrack_secret_key"

# ---------------- DATABASE CONNECTION ----------------
def get_db_connection():
    conn = sqlite3.connect("healtrack.db")
    conn.row_factory = sqlite3.Row
    return conn

# ---------------- CREATE TABLES ----------------
def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # USERS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    # WATER INTAKE TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS water_intake (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount INTEGER,
            date TEXT,
            completed INTEGER DEFAULT 0,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    # APPOINTMENT TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS appointment (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        doctor_name TEXT,
        appointment_date TEXT,
        appointment_time TEXT,
        purpose TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
""")


    # MEDICATION TABLE (for later)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS medication (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            medicine_name TEXT,
            med_date TEXT,
            med_time TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    # HEALTH PROFILE TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS health_profile (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        age INTEGER,
        blood_group TEXT,
        allergies TEXT,
        condition TEXT,
        emergency_name TEXT,
        emergency_contact TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    # HEALTH NOTES TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS health_notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        note TEXT,
        date TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()

init_db()

# ---------------- HOME ----------------
@app.route("/")
def home():
    return redirect(url_for("login"))

# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        hashed_password = generate_password_hash(password)

        try:
            conn = get_db_connection()
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, hashed_password)
            )
            conn.commit()
            conn.close()
            return redirect(url_for("login"))
        except:
            return "User already exists!"

    return render_template("register.html")

# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            return redirect(url_for("dashboard"))
        else:
            return "Invalid email or password"

    return render_template("login.html")

# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("dashboard.html", name=session.get("name", "User"))

from datetime import date

@app.route("/water", methods=["GET", "POST"])
def water():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()

    if request.method == "POST":
        amount = request.form["amount"]
        today = date.today().isoformat()

        completed = request.form.get("completed")
        completed_value = 1 if completed else 0

        conn.execute(
            "INSERT INTO water_intake (user_id, amount, date, completed) VALUES (?, ?, ?, ?)",
            (session["user_id"], amount, today, completed_value)
        )
        conn.commit()

    water_data = conn.execute(
        "SELECT amount, date, completed FROM water_intake WHERE user_id = ? ORDER BY id DESC",
        (session["user_id"],)
    ).fetchall()

    conn.close()

    return render_template("water.html", water_data=water_data)

from datetime import datetime

@app.route("/medication", methods=["GET", "POST"])
def medication():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()

    if request.method == "POST":
        medicine_name = request.form["medicine"]
        med_date = request.form["date"]
        med_time = request.form["time"]

        conn.execute(
            "INSERT INTO medication (user_id, medicine_name, med_date, med_time) VALUES (?, ?, ?, ?)",
            (session["user_id"], medicine_name, med_date, med_time)
        )
        conn.commit()

    meds = conn.execute(
        "SELECT medicine_name, med_date, med_time FROM medication WHERE user_id = ?",
        (session["user_id"],)
    ).fetchall()

    conn.close()

    now = datetime.now()

    return render_template("medication.html", meds=meds, now=now)

@app.route("/appointment", methods=["GET", "POST"])
def appointment():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()

    if request.method == "POST":
        doctor = request.form["doctor"]
        date = request.form["date"]
        time = request.form["time"]
        purpose = request.form["purpose"]

        conn.execute("""
            INSERT INTO appointment 
            (user_id, doctor_name, appointment_date, appointment_time, purpose)
            VALUES (?, ?, ?, ?, ?)
        """, (session["user_id"], doctor, date, time, purpose))

        conn.commit()

    appointments = conn.execute("""
        SELECT doctor_name, appointment_date, appointment_time, purpose
        FROM appointment
        WHERE user_id = ?
        ORDER BY appointment_date
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template("appointment.html", appointments=appointments)

from datetime import datetime

@app.route("/reports")
def reports():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()

    # Total water
    total_water = conn.execute(
        "SELECT SUM(amount) FROM water_intake WHERE user_id = ?",
        (session["user_id"],)
    ).fetchone()[0] or 0

    # Medications
    meds = conn.execute(
        "SELECT med_date, med_time FROM medication WHERE user_id = ?",
        (session["user_id"],)
    ).fetchall()

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    missed_meds = 0

    for m in meds:
        if f"{m.med_date} {m.med_time}" < now:
            missed_meds += 1

    total_meds = len(meds)

    # Appointments
    total_appointments = conn.execute(
        "SELECT COUNT(*) FROM appointment WHERE user_id = ?",
        (session["user_id"],)
    ).fetchone()[0]

    # Health notes
    total_notes = conn.execute(
        "SELECT COUNT(*) FROM health_notes WHERE user_id = ?",
        (session["user_id"],)
    ).fetchone()[0]

    conn.close()

    return render_template(
        "reports.html",
        total_water=total_water,
        total_meds=total_meds,
        missed_meds=missed_meds,
        total_appointments=total_appointments,
        total_notes=total_notes
    )


@app.route("/profile", methods=["GET", "POST"])
def profile():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()

    if request.method == "POST":
        conn.execute("""
            INSERT OR REPLACE INTO health_profile
            (user_id, age, blood_group, allergies, condition, emergency_name, emergency_contact)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            request.form["age"],
            request.form["blood_group"],
            request.form["allergies"],
            request.form["condition"],
            request.form["emergency_name"],
            request.form["emergency_contact"]
        ))
        conn.commit()

    profile = conn.execute(
        "SELECT * FROM health_profile WHERE user_id = ?",
        (session["user_id"],)
    ).fetchone()

    conn.close()

    return render_template("profile.html", profile=profile)

from datetime import date

@app.route("/notes", methods=["GET", "POST"])
def notes():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()

    if request.method == "POST":
        note = request.form["note"]
        today = date.today().isoformat()

        conn.execute(
            "INSERT INTO health_notes (user_id, note, date) VALUES (?, ?, ?)",
            (session["user_id"], note, today)
        )
        conn.commit()

    notes_data = conn.execute(
        "SELECT note, date FROM health_notes WHERE user_id = ? ORDER BY date DESC",
        (session["user_id"],)
    ).fetchall()

    conn.close()

    return render_template("notes.html", notes_data=notes_data)

@app.route("/sos")
def sos():
    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("sos.html")

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ---------------- RUN APP ----------------
if __name__ == "__main__":
    app.run(debug=True)
