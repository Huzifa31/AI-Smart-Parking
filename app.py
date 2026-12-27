from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
import sqlite3
import os

from ai.prediction import predict_occupancy, get_hourly_trends

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-for-your-own-project")
DB_PATH = os.path.join(os.path.dirname(__file__), "database.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS parking_spaces (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            space_number TEXT UNIQUE NOT NULL,
            zone TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Available'
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS occupancy_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recorded_at TEXT NOT NULL,
            total_occupied INTEGER NOT NULL,
            note TEXT
        )
    """)

    # Demo accounts are created only the first time the database is initialized.
    demo_users = [
        ("admin", "admin123", "admin"),
        ("attendant", "attendant123", "attendant"),
        ("driver", "driver123", "driver"),
    ]
    for username, password, role in demo_users:
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone() is None:
            cur.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (username, generate_password_hash(password), role)
            )

    cur.execute("SELECT COUNT(*) AS count FROM parking_spaces")
    if cur.fetchone()["count"] == 0:
        for zone, count in [("A", 10), ("B", 10), ("C", 10)]:
            for number in range(1, count + 1):
                cur.execute(
                    "INSERT INTO parking_spaces (space_number, zone, status) VALUES (?, ?, ?)",
                    (f"{zone}-{number:02d}", zone, "Available")
                )

    cur.execute("SELECT COUNT(*) AS count FROM occupancy_records")
    if cur.fetchone()["count"] == 0:
        cur.execute(
            "INSERT INTO occupancy_records (recorded_at, total_occupied, note) VALUES (?, ?, ?)",
            (datetime.now().isoformat(timespec="minutes"), 0, "Initial demo record")
        )

    conn.commit()
    conn.close()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if session.get("role") not in roles:
                flash("You do not have permission to open that page.", "error")
                return redirect(url_for("dashboard"))
            return view(*args, **kwargs)
        return wrapped
    return decorator


def current_counts():
    conn = get_db()
    rows = conn.execute("SELECT status, COUNT(*) AS count FROM parking_spaces GROUP BY status").fetchall()
    conn.close()
    counts = {"Available": 0, "Occupied": 0}
    for row in rows:
        counts[row["status"]] = row["count"]
    total = counts["Available"] + counts["Occupied"]
    return total, counts["Available"], counts["Occupied"]


def save_occupancy_record(note="Manual parking status update"):
    total, available, occupied = current_counts()
    conn = get_db()
    conn.execute(
        "INSERT INTO occupancy_records (recorded_at, total_occupied, note) VALUES (?, ?, ?)",
        (datetime.now().isoformat(timespec="minutes"), occupied, note)
    )
    conn.commit()
    conn.close()


@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("dashboard"))
        flash("Incorrect username or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    total, available, occupied = current_counts()
    percentage = round((occupied / total) * 100) if total else 0
    trends = get_hourly_trends()
    return render_template(
        "dashboard.html",
        total=total, available=available, occupied=occupied,
        percentage=percentage, trends=trends
    )


@app.route("/parking")
@login_required
def parking():
    zone_filter = request.args.get("zone", "All")
    conn = get_db()
    if zone_filter in ["A", "B", "C"]:
        spaces = conn.execute(
            "SELECT * FROM parking_spaces WHERE zone = ? ORDER BY space_number", (zone_filter,)
        ).fetchall()
    else:
        spaces = conn.execute("SELECT * FROM parking_spaces ORDER BY zone, space_number").fetchall()
    conn.close()
    return render_template("parking.html", spaces=spaces, selected_zone=zone_filter)


@app.route("/update-space/<int:space_id>", methods=["POST"])
@role_required("admin", "attendant")
def update_space(space_id):
    status = request.form.get("status")
    if status not in ["Available", "Occupied"]:
        flash("Invalid parking status.", "error")
        return redirect(url_for("parking"))
    conn = get_db()
    conn.execute("UPDATE parking_spaces SET status = ? WHERE id = ?", (status, space_id))
    conn.commit()
    conn.close()
    save_occupancy_record(f"Space updated to {status}")
    flash("Parking space updated successfully.", "success")
    return redirect(url_for("parking"))


@app.route("/prediction", methods=["GET", "POST"])
@login_required
def prediction():
    result = None
    selected_day = "Monday"
    selected_hour = 10
    if request.method == "POST":
        selected_day = request.form.get("day", "Monday")
        try:
            selected_hour = int(request.form.get("hour", 10))
            if selected_hour < 0 or selected_hour > 23:
                raise ValueError
            result = predict_occupancy(selected_day, selected_hour, capacity=30)
        except ValueError:
            flash("Please select a valid hour from 0 to 23.", "error")
    return render_template(
        "prediction.html", result=result,
        selected_day=selected_day, selected_hour=selected_hour
    )


@app.route("/admin")
@role_required("admin")
def admin():
    conn = get_db()
    users = conn.execute("SELECT id, username, role FROM users ORDER BY id").fetchall()
    records = conn.execute(
        "SELECT * FROM occupancy_records ORDER BY id DESC LIMIT 12"
    ).fetchall()
    conn.close()
    total, available, occupied = current_counts()
    return render_template(
        "admin.html", users=users, records=records,
        total=total, available=available, occupied=occupied
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
