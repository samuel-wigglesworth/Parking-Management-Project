from __future__ import annotations

import os
import sqlite3
import uuid
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename


BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "parking_management.db"
UPLOAD_DIR = BASE_DIR / "static" / "uploads"

VEHICLE_TYPES = ["Car", "Bike", "Bus", "Truck", "Van", "Scooter", "Auto Rickshaw"]
GENDERS = ["Male", "Female", "Other"]
EXIT_GATES = ["Gate 1", "Gate 2", "Gate 3", "Gate 4"]
PARKING_PLACES = ["A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2", "VIP"]

app = Flask(__name__)
app.config["SECRET_KEY"] = "parking-management-secret-key"
app.config["UPLOAD_FOLDER"] = str(UPLOAD_DIR)


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exception: Exception | None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATABASE)
    cursor = db.cursor()
    cursor.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            gender TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            phone TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS vehicle_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            customer_id TEXT NOT NULL,
            entry_date TEXT NOT NULL,
            vehicle_type TEXT NOT NULL,
            vehicle_number TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS vehicle_exits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exit_gate TEXT NOT NULL,
            exit_date TEXT NOT NULL,
            vehicle_type TEXT NOT NULL,
            vehicle_number TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS bills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            mobile_number TEXT NOT NULL,
            bill_date TEXT NOT NULL,
            vehicle_number TEXT NOT NULL,
            vehicle_type TEXT NOT NULL,
            duration TEXT NOT NULL,
            amount TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age TEXT NOT NULL,
            gender TEXT NOT NULL,
            id_number TEXT UNIQUE NOT NULL,
            mobile_number TEXT NOT NULL,
            designation TEXT NOT NULL,
            address TEXT NOT NULL,
            photo_path TEXT
        );

        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone_number TEXT NOT NULL,
            vehicle_type TEXT NOT NULL,
            parking_place TEXT NOT NULL,
            address TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS maintenance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            details TEXT NOT NULL,
            cost TEXT NOT NULL
        );
        """
    )
    db.commit()
    db.close()


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(**kwargs)

    return wrapped_view


def fetch_all(query: str, params: tuple = ()) -> list[sqlite3.Row]:
    return get_db().execute(query, params).fetchall()


def execute_db(query: str, params: tuple) -> None:
    db = get_db()
    db.execute(query, params)
    db.commit()


def save_upload(file_storage) -> str | None:
    if not file_storage or not file_storage.filename:
        return None

    filename = secure_filename(file_storage.filename)
    unique_name = f"{uuid.uuid4().hex}_{filename}"
    target = UPLOAD_DIR / unique_name
    file_storage.save(target)
    return f"uploads/{unique_name}"


@app.context_processor
def inject_globals():
    return {
        "vehicle_types": VEHICLE_TYPES,
        "genders": GENDERS,
        "exit_gates": EXIT_GATES,
        "parking_places": PARKING_PLACES,
    }


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        user = get_db().execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("home"))

        flash("Invalid username or password.", "error")

    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"].strip()
        gender = request.form["gender"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]
        phone = request.form["phone"].strip()

        if password != confirm_password:
            flash("Passwords do not match.", "error")
        else:
            try:
                execute_db(
                    """
                    INSERT INTO users (username, gender, password_hash, phone)
                    VALUES (?, ?, ?, ?)
                    """,
                    (username, gender, generate_password_hash(password), phone),
                )
                flash("Account created successfully. Please sign in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("Username already exists.", "error")

    return render_template("signup.html")


@app.route("/home")
@login_required
def home():
    return render_template("home.html")


@app.route("/vehicle-entries", methods=["GET", "POST"])
@login_required
def vehicle_entries():
    if request.method == "POST":
        execute_db(
            """
            INSERT INTO vehicle_entries (
                customer_name, customer_id, entry_date, vehicle_type, vehicle_number
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                request.form["customer_name"].strip(),
                request.form["customer_id"].strip(),
                request.form["entry_date"],
                request.form["vehicle_type"],
                request.form["vehicle_number"].strip(),
            ),
        )
        flash("Vehicle entry saved.", "success")
        return redirect(url_for("vehicle_entries"))

    entries = fetch_all("SELECT * FROM vehicle_entries ORDER BY id DESC LIMIT 10")
    return render_template("vehicle_entries.html", entries=entries)


@app.route("/vehicle-exit", methods=["GET", "POST"])
@login_required
def vehicle_exit():
    if request.method == "POST":
        execute_db(
            """
            INSERT INTO vehicle_exits (exit_gate, exit_date, vehicle_type, vehicle_number)
            VALUES (?, ?, ?, ?)
            """,
            (
                request.form["exit_gate"],
                request.form["exit_date"],
                request.form["vehicle_type"],
                request.form["vehicle_number"].strip(),
            ),
        )
        flash("Vehicle exit saved.", "success")
        return redirect(url_for("vehicle_exit"))

    exits = fetch_all("SELECT * FROM vehicle_exits ORDER BY id DESC LIMIT 10")
    return render_template("vehicle_exit.html", exits=exits)


@app.route("/bills", methods=["GET", "POST"])
@login_required
def bills():
    db = get_db()

    if request.method == "POST":
        action = request.form.get("action", "save")
        if action == "delete":
            execute_db("DELETE FROM bills WHERE id = ?", (request.form["bill_id"],))
            flash("Bill deleted.", "success")
            return redirect(url_for("bills"))

        execute_db(
            """
            INSERT INTO bills (
                customer_name, mobile_number, bill_date, vehicle_number,
                vehicle_type, duration, amount
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request.form["customer_name"].strip(),
                request.form["mobile_number"].strip(),
                request.form["bill_date"],
                request.form["vehicle_number"],
                request.form["vehicle_type"],
                request.form["duration"].strip(),
                request.form["amount"].strip(),
            ),
        )
        flash("Bill saved.", "success")
        return redirect(url_for("bills"))

    search = request.args.get("search", "").strip()
    if search:
        bill_rows = db.execute(
            """
            SELECT * FROM bills
            WHERE customer_name LIKE ? OR vehicle_number LIKE ? OR mobile_number LIKE ?
            ORDER BY id DESC
            """,
            (f"%{search}%", f"%{search}%", f"%{search}%"),
        ).fetchall()
    else:
        bill_rows = db.execute("SELECT * FROM bills ORDER BY id DESC").fetchall()

    vehicle_numbers = [
        row["vehicle_number"]
        for row in db.execute(
            """
            SELECT DISTINCT vehicle_number FROM vehicle_entries
            UNION
            SELECT DISTINCT vehicle_number FROM vehicle_exits
            ORDER BY vehicle_number
            """
        ).fetchall()
    ]

    return render_template(
        "bills.html",
        bills=bill_rows,
        search=search,
        vehicle_numbers=vehicle_numbers,
    )


@app.route("/employees", methods=["GET", "POST"])
@login_required
def employees():
    db = get_db()

    if request.method == "POST":
        action = request.form.get("action", "save")
        photo_path = save_upload(request.files.get("photo"))

        if action == "update":
            existing = db.execute(
                "SELECT photo_path FROM employees WHERE id_number = ?",
                (request.form["id_number"].strip(),),
            ).fetchone()
            final_photo = photo_path or (existing["photo_path"] if existing else None)
            execute_db(
                """
                UPDATE employees
                SET name = ?, age = ?, gender = ?, mobile_number = ?, designation = ?,
                    address = ?, photo_path = ?
                WHERE id_number = ?
                """,
                (
                    request.form["name"].strip(),
                    request.form["age"].strip(),
                    request.form["gender"],
                    request.form["mobile_number"].strip(),
                    request.form["designation"].strip(),
                    request.form["address"].strip(),
                    final_photo,
                    request.form["id_number"].strip(),
                ),
            )
            flash("Employee updated.", "success")
            return redirect(url_for("employees"))

        try:
            execute_db(
                """
                INSERT INTO employees (
                    name, age, gender, id_number, mobile_number,
                    designation, address, photo_path
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    request.form["name"].strip(),
                    request.form["age"].strip(),
                    request.form["gender"],
                    request.form["id_number"].strip(),
                    request.form["mobile_number"].strip(),
                    request.form["designation"].strip(),
                    request.form["address"].strip(),
                    photo_path,
                ),
            )
            flash("Employee saved.", "success")
        except sqlite3.IntegrityError:
            flash("Employee ID already exists. Use update instead.", "error")
        return redirect(url_for("employees"))

    employee_rows = fetch_all("SELECT * FROM employees ORDER BY id DESC")
    return render_template("employees.html", employees=employee_rows)


@app.route("/booking", methods=["GET", "POST"])
@login_required
def booking():
    if request.method == "POST":
        execute_db(
            """
            INSERT INTO bookings (name, phone_number, vehicle_type, parking_place, address)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                request.form["name"].strip(),
                request.form["phone_number"].strip(),
                request.form["vehicle_type"],
                request.form["parking_place"],
                request.form["address"].strip(),
            ),
        )
        flash("Parking booking saved.", "success")
        return redirect(url_for("booking"))

    bookings = fetch_all("SELECT * FROM bookings ORDER BY id DESC LIMIT 10")
    return render_template("booking.html", bookings=bookings)


@app.route("/maintenance", methods=["GET", "POST"])
@login_required
def maintenance():
    if request.method == "POST":
        execute_db(
            "INSERT INTO maintenance (details, cost) VALUES (?, ?)",
            (
                request.form["details"].strip(),
                request.form["cost"].strip(),
            ),
        )
        flash("Maintenance record saved.", "success")
        return redirect(url_for("maintenance"))

    records = fetch_all("SELECT * FROM maintenance ORDER BY id DESC LIMIT 10")
    return render_template("maintenance.html", records=records)


@app.route("/fetching")
@login_required
def fetching():
    return render_template(
        "fetching.html",
        maintenance_rows=fetch_all("SELECT * FROM maintenance ORDER BY id DESC"),
        entry_rows=fetch_all("SELECT * FROM vehicle_entries ORDER BY id DESC"),
        exit_rows=fetch_all("SELECT * FROM vehicle_exits ORDER BY id DESC"),
        booking_rows=fetch_all("SELECT * FROM bookings ORDER BY id DESC"),
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


init_db()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, port=port)
