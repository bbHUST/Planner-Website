import sqlite3

conn = sqlite3.connect("planner.db")
c = conn.cursor()

c.execute('''
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    time TEXT,
    title TEXT NOT NULL,
    type TEXT NOT NULL,
    completed INTEGER DEFAULT 0,
    notes TEXT
)
''')
c.execute("""
CREATE TABLE IF NOT EXISTS timetable (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    day TEXT,
    start_time INTEGER,
    end_time INTEGER
    color TEXT     
)
""")

conn.commit()
conn.close()

print("Database initialized.")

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


