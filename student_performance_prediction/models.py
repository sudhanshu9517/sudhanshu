"""SQLite data layer (standard library sqlite3, parameterised queries)."""
import os, sqlite3
from contextlib import closing
from datetime import datetime
from types import SimpleNamespace

PATH = os.environ.get("DB_PATH", "students.db")
INTS = ["age", "semester", "completed_assignments", "total_assignments"]
REALS = ["attendance", "study_hours", "previous_marks", "assignment_marks", "internal_marks", "participation_score"]
TEXTS = ["student_id", "name", "email", "phone", "gender", "department", "course", "academic_year"]
COLS = TEXTS + INTS + REALS

def run(sql, args=()):
    with closing(sqlite3.connect(PATH)) as c, c:
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        cur = c.execute(sql, args)
        return cur.fetchall(), cur.lastrowid

def init():
    cols = ",".join([f"{n} TEXT" for n in TEXTS if n != "student_id"] + [f"{n} INTEGER" for n in INTS] + [f"{n} REAL" for n in REALS])
    run("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, password_hash TEXT, role TEXT DEFAULT 'admin')")
    run(f"CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY, student_id TEXT UNIQUE NOT NULL, {cols}, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    run("""CREATE TABLE IF NOT EXISTS assessments(id INTEGER PRIMARY KEY,
        student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE, predicted_marks REAL,
        performance_category TEXT, risk_probability REAL, risk_category TEXT, main_risk_factors TEXT,
        recommended_actions TEXT, model_name TEXT, date TEXT)""")

def students(sid=None):
    where, args = (" WHERE id=?", (sid,)) if sid else ("", ())
    out = {r["id"]: SimpleNamespace(**dict(r), assessments=[], latest=None)
           for r in run("SELECT * FROM students" + where + " ORDER BY student_id", args)[0]}
    where = " WHERE student_id=?" if sid else ""
    for r in run("SELECT * FROM assessments" + where + " ORDER BY id", args)[0]:
        a = SimpleNamespace(**dict(r)); a.date = datetime.fromisoformat(a.date)
        s = out[a.student_id]; s.assessments.append(a); s.latest = a
    return list(out.values())

def save(data, sid=None):
    values = [data[c] for c in COLS]
    if sid:
        run(f"UPDATE students SET {','.join(c + '=?' for c in COLS)} WHERE id=?", values + [sid])
        return sid
    return run(f"INSERT INTO students({','.join(COLS)}) VALUES({','.join('?' * len(COLS))})", values)[1]

def add_assessment(sid, a):
    a = dict(a, student_id=sid, date=datetime.now().isoformat())
    run(f"INSERT INTO assessments({','.join(a)}) VALUES({','.join('?' * len(a))})", list(a.values()))
