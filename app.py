from flask import Flask, render_template, request, redirect, session, url_for
import sqlite3
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("APP_SECRET_KEY")


PASSWORD = os.getenv("APP_PASSWORD")


# ---------- DATABASE SETUP ----------
def init_db():
    conn = sqlite3.connect("planner.db")
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            type TEXT,
            completed INTEGER DEFAULT 0
        )
    """)
    c.execute("""
    CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        midterm INTEGER,
        assignment INTEGER,
        finals INTEGER,
        completed INTEGER DEFAULT 0
    )
""")
    c.execute("""
    CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        midterm INTEGER,
        assignment INTEGER,
        finals INTEGER,
        completed INTEGER DEFAULT 0
    )
""")


    conn.commit()
    conn.close()


# ---------- LOGIN ----------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password") == PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("dashboard"))
        else:
            return render_template("login.html", error="Wrong password.")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


from datetime import datetime, date
import sqlite3

@app.route("/dashboard")
def dashboard():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    now = datetime.now()
    today = date.today()

    if now.hour < 12:
        greeting = "Good Morning, Brian"
    elif now.hour < 18:
        greeting = "Good Afternoon, Brian"
    else:
        greeting = "Good Evening, Brian"

    conn = sqlite3.connect("planner.db")
    c = conn.cursor()

    # --- Schedule list (your existing events table) ---
    c.execute("SELECT * FROM events ORDER BY date ASC")
    events = c.fetchall()

    # --- Upcoming Deadlines (CALENDAR ONLY) max 3 (or change to 2 if you want) ---
    c.execute("""
        SELECT title, date
        FROM events
        WHERE completed = 0
        ORDER BY date ASC
    """)
    event_rows = c.fetchall()

    calendar_upcoming = []
    for title, d in event_rows:
        try:
            event_date = datetime.strptime(d, "%Y-%m-%d").date()
        except:
            continue

        diff = (event_date - today).days
        if diff < 0:
            continue

        if diff == 0:
            due_text = "today"
        elif diff == 1:
            due_text = "tomorrow"
        else:
            due_text = f"in {diff} days"

        calendar_upcoming.append({"title": title, "due": due_text})

    calendar_upcoming = calendar_upcoming[:3]  # keep your old style

    # --- Upcoming Events (TIMETABLE ONLY) max 2 ---
    c.execute("SELECT title, day, start_time, end_time FROM timetable")
    rows = c.fetchall()

    # order timetable by “today first”, then next days
    days_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    today_name = now.strftime("%A")
    if today_name in days_order:
        start_idx = days_order.index(today_name)
        rotated = days_order[start_idx:] + days_order[:start_idx]
    else:
        rotated = days_order

    def day_key(day):
        return rotated.index(day) if day in rotated else 999

    timetable_upcoming = []
    for title, day, start, end in rows:
        timetable_upcoming.append({
            "title": title,
            "due": f"{day} • {start}:00 - {end}:00"
        })

    timetable_upcoming.sort(key=lambda x: (day_key(x["due"].split(" • ")[0]), x["due"]))
    timetable_upcoming = timetable_upcoming[:2]

    # --- Progress ---
    total = len(events)
    completed = len([e for e in events if e[5] == 1])
    progress = int((completed / total) * 100) if total > 0 else 0

    conn.close()

    return render_template(
        "dashboard.html",
        greeting=greeting,
        today=now.strftime("%A, %d %B %Y"),
        events=events,
        calendar_upcoming=calendar_upcoming,
        timetable_upcoming=timetable_upcoming,
        progress=progress,
        today_date=today.strftime("%Y-%m-%d")
    )


# CALENDAR -
import calendar
from datetime import datetime, date

@app.route("/calendar")
def calendar_view():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    year = request.args.get("year", datetime.now().year, type=int)
    month = request.args.get("month", datetime.now().month, type=int)

    cal = calendar.monthcalendar(year, month)
    today = date.today()

    conn = sqlite3.connect("planner.db")
    c = conn.cursor()
    c.execute("SELECT id, title, date FROM events")
    events_raw = c.fetchall()
    conn.close()

    events = {}
    for event in events_raw:
        event_date = datetime.strptime(event[2], "%Y-%m-%d")
        if event_date.year == year and event_date.month == month:
            day = event_date.day
            if day not in events:
                events[day] = []
            events[day].append(event)

    return render_template(
        "calendar.html",
        calendar=cal,
        month=month,
        year=year,
        events=events,
        month_name=calendar.month_name[month],
        today_day=today.day,
        today_month=today.month,
        today_year=today.year
    )
@app.route("/add_event", methods=["POST"])
def add_event():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    title = request.form.get("title")
    date_ = request.form.get("date")
    time_ = request.form.get("time")
    type_ = request.form.get("type")

    conn = sqlite3.connect("planner.db")
    c = conn.cursor()
    c.execute(
        "INSERT INTO events (title, date, time, type) VALUES (?, ?, ?, ?)",
        (title, date_, time_, type_)
    )
    conn.commit()
    conn.close()

    return ("", 204)
@app.route("/complete/<int:event_id>")
def complete_event(event_id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    conn = sqlite3.connect("planner.db")
    c = conn.cursor()
    c.execute("UPDATE events SET completed = 1 WHERE id = ?", (event_id,))
    conn.commit()
    conn.close()

    return redirect(url_for("dashboard"))

@app.route("/delete/<int:event_id>")
def delete_event(event_id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    conn = sqlite3.connect("planner.db")
    c = conn.cursor()
    c.execute("DELETE FROM events WHERE id = ?", (event_id,))
    conn.commit()
    conn.close()

    return redirect(url_for("dashboard"))





#timetable
@app.route("/timetable")
def timetable():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    conn = sqlite3.connect("planner.db")
    c = conn.cursor()

    # Ensure table exists (FIXED COMMA ERROR)
    c.execute("""
    CREATE TABLE IF NOT EXISTS timetable (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        day TEXT,
        start_time INTEGER,
        end_time INTEGER,
        color TEXT
    )
    """)

    c.execute("SELECT * FROM timetable")
    rows = c.fetchall()
    conn.close()

    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    hours = list(range(8, 19))

    # IMPORTANT: always define grid BEFORE returning
    grid = {day: {h: None for h in hours} for day in days}

    for r in rows:
        # safe unpack
        _id, title, day, start, end, color = r

        for h in hours:
            if start <= h < end:
                grid[day][h] = {
                    "title": title,
                    "color": color
                }

    return render_template(
        "timetable.html",
        grid=grid,
        days=days,
        hours=hours
    )
@app.route("/add_timetable", methods=["POST"])
def add_timetable():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    title = request.form.get("title")
    day = request.form.get("day")
    start = int(request.form.get("start"))
    end = int(request.form.get("end"))
    color = request.form.get("color")

    conn = sqlite3.connect("planner.db")
    c = conn.cursor()

    c.execute("""
        INSERT INTO timetable (title, day, start_time, end_time, color)
        VALUES (?, ?, ?, ?, ?)
    """, (title, day, start, end, color))

    conn.commit()
    conn.close()

    return redirect(url_for("timetable"))
@app.route("/delete_timetable")
def delete_timetable():
    title = request.args.get("title")
    day = request.args.get("day")

    conn = sqlite3.connect("planner.db")
    c = conn.cursor()

    c.execute("""
        DELETE FROM timetable
        WHERE title = ? AND day = ?
    """, (title, day))

    conn.commit()
    conn.close()

    return redirect(url_for("timetable"))




#  RESULTS 
@app.route("/results")
def results():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    conn = sqlite3.connect("planner.db")
    c = conn.cursor()
    c.execute("SELECT * FROM courses")
    courses = c.fetchall()
    conn.close()

    return render_template("results.html", courses=courses)
@app.route("/add_course", methods=["POST"])
def add_course():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    name = request.form.get("name")

    conn = sqlite3.connect("planner.db")
    c = conn.cursor()
    c.execute("INSERT INTO courses (name) VALUES (?)", (name,))
    conn.commit()
    conn.close()

    return redirect(url_for("results"))

@app.route("/save_scores/<int:course_id>", methods=["POST"])
def save_scores(course_id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    midterm = request.form.get("midterm")
    assignment = request.form.get("assignment")
    finals = request.form.get("finals")

    conn = sqlite3.connect("planner.db")
    c = conn.cursor()

    # Get current values first
    c.execute("SELECT midterm, assignment, finals FROM courses WHERE id = ?", (course_id,))
    current = c.fetchone()

    new_midterm = midterm if midterm != "" else current[0]
    new_assignment = assignment if assignment != "" else current[1]
    new_finals = finals if finals != "" else current[2]

    c.execute("""
        UPDATE courses
        SET midterm = ?, assignment = ?, finals = ?
        WHERE id = ?
    """, (new_midterm, new_assignment, new_finals, course_id))

    conn.commit()
    conn.close()

    return redirect(url_for("results"))

@app.route('/clear_scores/<int:course_id>')
def clear_scores(course_id):
    conn = sqlite3.connect("planner.db")
    cur = conn.cursor()

    cur.execute("""
        UPDATE courses
        SET midterm = NULL,
            assignment = NULL,
            finals = NULL
        WHERE id = ?
    """, (course_id,))

    conn.commit()
    conn.close()

    return redirect(url_for('results'))


@app.route("/toggle_course/<int:course_id>")
def toggle_course(course_id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    conn = sqlite3.connect("planner.db")
    c = conn.cursor()

    c.execute("SELECT completed FROM courses WHERE id = ?", (course_id,))
    current = c.fetchone()[0]

    new_status = 0 if current == 1 else 1

    c.execute("UPDATE courses SET completed = ? WHERE id = ?", (new_status, course_id))
    conn.commit()
    conn.close()

    return redirect(url_for("results"))

@app.route("/delete_course/<int:course_id>")
def delete_course(course_id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    conn = sqlite3.connect("planner.db")
    c = conn.cursor()

    c.execute("DELETE FROM courses WHERE id = ?", (course_id,))
    conn.commit()
    conn.close()

    return redirect(url_for("results"))


# ---------- NOTES ----------
@app.route("/notes")
def notes():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    return "<h1>Notes Page (coming soon)</h1>"



if __name__ == "__main__":
    init_db()  
    app.run(debug=True)
