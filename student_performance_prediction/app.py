import io, os, random, secrets
from functools import wraps
from flask import Flask, abort, flash, redirect, render_template, request, send_file, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from xml.sax.saxutils import escape
import joblib, ml
from types import SimpleNamespace
import models as db

app = Flask(__name__)
app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
                  SESSION_COOKIE_SAMESITE="Lax")

if not os.path.exists("models/metrics.pkl"):
    ml.train()
REG = joblib.load("models/performance_model.pkl")
CLF = joblib.load("models/risk_detection_model.pkl")
METRICS = joblib.load("models/metrics.pkl")

# name, label, type, min, max
FIELDS = [("student_id","Student ID",str,None,None), ("name","Full name",str,None,None),
    ("email","Email",str,None,None), ("phone","Phone",str,None,None), ("age","Age",int,15,80),
    ("gender","Gender (optional)",str,None,None), ("department","Department",str,None,None),
    ("course","Course",str,None,None), ("semester","Semester",int,1,8),
    ("academic_year","Academic year",str,None,None), ("attendance","Attendance %",float,0,100),
    ("previous_marks","Previous exam marks",float,0,100), ("assignment_marks","Assignment marks",float,0,100),
    ("internal_marks","Internal marks",float,0,100), ("study_hours","Daily study hours",float,0,16),
    ("completed_assignments","Assignments completed",int,0,200),
    ("total_assignments","Total assignments",int,1,200), ("participation_score","Participation score",float,0,100)]

def assess(sid, data):
    db.add_assessment(sid, ml.analyse(SimpleNamespace(**data), REG, CLF, METRICS))

def one(sid):
    found = db.students(sid)
    return found[0] if found else abort(404)

def seed():
    db.init()
    if not db.run("SELECT 1 FROM users")[0]:
        db.run("INSERT INTO users(username,password_hash) VALUES(?,?)", ("admin", generate_password_hash("admin123")))
    if not db.run("SELECT 1 FROM students")[0]:
        r = random.Random(7)
        for i, row in enumerate(ml.make_data(500, seed=7).to_dict("records"), 1):
            done = round(row.pop("completion") / 10); row.pop("final_marks"); row.pop("data_type")
            data = dict(student_id=f"DEMO{i:04}", name=f"Demo Student {i}", email=f"demo{i}@example.com",
                phone="0000000000", age=r.randint(18, 24), gender="",
                department=r.choice(["CSE","IT","ECE","ME","CE"]), course="B.Tech",
                semester=r.randint(1, 8), academic_year=r.choice(["2025-26","2026-27"]),
                completed_assignments=done, total_assignments=10, **row)
            assess(db.save(data), data)

def login_required(f):
    @wraps(f)
    def wrapper(*a, **k):
        return f(*a, **k) if session.get("user") else redirect(url_for("login"))
    return wrapper

@app.before_request
def csrf_check():
    if request.method == "POST" and not secrets.compare_digest(
            request.form.get("csrf", "").encode(), session.get("csrf", secrets.token_hex()).encode()):
        abort(400, "Session expired. Reload the page and try again.")

@app.context_processor
def csrf_token():
    session.setdefault("csrf", secrets.token_hex(16))
    return {"csrf": session["csrf"]}

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = db.run("SELECT * FROM users WHERE username=?", (request.form.get("username", ""),))[0]
        if u and check_password_hash(u[0]["password_hash"], request.form.get("password", "")):
            session.clear(); session["user"] = u[0]["username"]
            return redirect(url_for("dashboard"))
        flash("Wrong username or password.")
    return render_template("login.html")

@app.post("/logout")
def logout():
    session.clear(); return redirect(url_for("login"))

def filtered():
    a = request.args; q = a.get("q", "").lower()
    out = []
    for s in db.students():
        l = s.latest
        if q and q not in s.name.lower() and q not in s.student_id.lower(): continue
        if any(a.get(k) and str(getattr(s, k)) != a[k] for k in ("department","semester","academic_year")): continue
        if a.get("risk") and l.risk_category != a["risk"]: continue
        if a.get("performance") and l.performance_category != a["performance"]: continue
        out.append(s)
    return out

def options():
    st = db.students()
    col = lambda c: sorted({getattr(s, c) for s in st})
    return {"department": col("department"), "semester": col("semester"),
            "academic_year": col("academic_year"), "risk": ["High","Medium","Low"],
            "performance": ["Excellent","Good","Average","Needs Improvement"]}

@app.route("/")
@login_required
def dashboard():
    st = filtered()
    avg = lambda v: round(sum(v) / len(v), 1) if v else 0
    count = lambda attr, key: sum(getattr(s.latest, attr) == key for s in st)
    group = lambda attr: {str(k): avg([s.previous_marks for s in st if getattr(s, attr) == k])
                          for k in sorted({getattr(s, attr) for s in st})}
    o = options()
    charts = {"Performance distribution": {k: count("performance_category", k) for k in o["performance"]},
              "Risk distribution": {k: count("risk_category", k) for k in o["risk"]},
              "Average marks by department": group("department"),
              "Average marks by semester": group("semester"),
              "Previous vs predicted (average)": {"Previous": avg([s.previous_marks for s in st]),
                  "Predicted": avg([s.latest.predicted_marks for s in st])}}
    stats = {"Students": len(st), "Departments": len({s.department for s in st}),
             "Average marks": avg([s.previous_marks for s in st]),
             "Average attendance": avg([s.attendance for s in st]),
             "Average predicted": avg([s.latest.predicted_marks for s in st]),
             "High risk": count("risk_category", "High"),
             "Predictions made": sum(len(s.assessments) for s in st)}
    scatter = {f"{label} vs marks": [{"x": getattr(s, f), "y": s.previous_marks} for s in st]
               for f, label in (("attendance","Attendance"), ("study_hours","Study hours"))}
    top = sorted(st, key=lambda s: s.previous_marks, reverse=True)[:5]
    return render_template("dashboard.html", stats=stats, charts=charts, scatter=scatter,
                           top=top, options=o, metrics=METRICS)

@app.route("/students")
@login_required
def students():
    return render_template("students.html", students=filtered(), options=options())

@app.route("/students/new", methods=["GET", "POST"])
@app.route("/students/<int:sid>/edit", methods=["GET", "POST"])
@login_required
def student_form(sid=None):
    s = one(sid) if sid else None
    values = request.form if request.method == "POST" else (vars(s) if s else {})
    if request.method == "POST":
        data, errors = {}, []
        for name, label, kind, lo, hi in FIELDS:
            raw = request.form.get(name, "").strip()
            try:
                if not raw and name != "gender": raise ValueError
                data[name] = kind(raw)
                if lo is not None and not lo <= data[name] <= hi: raise ValueError
            except ValueError:
                errors.append(f"Enter a valid {label.lower()}" + (f" ({lo}–{hi})." if lo is not None else "."))
        if not errors:
            if data["completed_assignments"] > data["total_assignments"]:
                errors.append("Completed assignments cannot exceed the total.")
            other = db.run("SELECT id FROM students WHERE student_id=?", (data["student_id"],))[0]
            if other and other[0]["id"] != sid:
                errors.append("That student ID already exists.")
        if not errors:
            new_id = db.save(data, sid)
            assess(new_id, data)
            flash("Student saved and prediction updated.")
            return redirect(url_for("profile", sid=new_id))
        for e in errors: flash(e)
    return render_template("form.html", fields=FIELDS, values=values, editing=bool(sid))

@app.route("/students/<int:sid>")
@login_required
def profile(sid):
    return render_template("profile.html", s=one(sid), fields=FIELDS)

@app.post("/students/<int:sid>/delete")
@login_required
def delete(sid):
    one(sid); db.run("DELETE FROM students WHERE id=?", (sid,))
    flash("Student deleted."); return redirect(url_for("students"))

@app.route("/students/<int:sid>/report.pdf")
@login_required
def report(sid):
    s = one(sid); a = s.latest; buf = io.BytesIO(); st = getSampleStyleSheet()
    lines = [f"Student: {s.name} ({s.student_id})", f"Department: {s.department}, semester {s.semester}",
        f"Attendance: {s.attendance}%   Previous marks: {s.previous_marks}",
        f"Predicted marks: {a.predicted_marks} ({a.performance_category})",
        f"Risk: {a.risk_category} (estimated probability {a.risk_probability:.0%})",
        f"Main factors: {a.main_risk_factors}", f"Recommended actions: {a.recommended_actions}",
        "These are model estimates from synthetic training data, not guaranteed outcomes."]
    flow = [Paragraph("Student risk report", st["Title"])]
    for t in lines: flow += [Paragraph(escape(t), st["Normal"]), Spacer(1, 8)]
    SimpleDocTemplate(buf).build(flow); buf.seek(0)
    return send_file(buf, mimetype="application/pdf", as_attachment=True, download_name=f"report_{s.id}.pdf")

seed()

if __name__ == "__main__":
    app.run(debug=False)
