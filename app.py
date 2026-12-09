from flask import Flask, render_template, request, redirect, url_for, session, flash
from functools import wraps
from datetime import datetime
import json
import os

app = Flask(__name__)
app.secret_key = "change-this-demo-secret-key"

DATA_FILE = "bugs.json"
DEMO_USERNAME = "admin"
DEMO_PASSWORD = "admin123"

def load_bugs():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return []

def save_bugs(bugs):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(bugs, f, indent=4)

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

@app.route("/", methods=["GET"])
def home():
    if session.get("logged_in"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if username == DEMO_USERNAME and password == DEMO_PASSWORD:
            session["logged_in"] = True
            session["username"] = username
            return redirect(url_for("dashboard"))
        flash("Invalid username or password. Please try again.", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    bugs = load_bugs()
    total = len(bugs)
    open_count = sum(1 for b in bugs if b["status"] != "Resolved")
    resolved_count = sum(1 for b in bugs if b["status"] == "Resolved")
    severity_counts = {
        level: sum(1 for b in bugs if b["severity"] == level and b["status"] != "Resolved")
        for level in ["Critical", "High", "Medium", "Low"]
    }
    fix_days = []
    for bug in bugs:
        if bug.get("status") == "Resolved" and bug.get("resolved_at"):
            try:
                start = datetime.strptime(bug["created_at"], "%Y-%m-%d")
                end = datetime.strptime(bug["resolved_at"], "%Y-%m-%d")
                fix_days.append(max(0, (end - start).days))
            except ValueError:
                pass
    average_fix_time = round(sum(fix_days) / len(fix_days), 1) if fix_days else 0
    return render_template("dashboard.html", total=total, open_count=open_count,
                           resolved_count=resolved_count, severity_counts=severity_counts,
                           average_fix_time=average_fix_time, recent_bugs=bugs[-5:][::-1])

@app.route("/bugs")
@login_required
def bugs():
    all_bugs = load_bugs()
    owner = request.args.get("owner", "").strip().lower()
    severity = request.args.get("severity", "")
    status = request.args.get("status", "")
    filtered = [
        b for b in all_bugs
        if (not owner or owner in b["owner"].lower())
        and (not severity or b["severity"] == severity)
        and (not status or b["status"] == status)
    ]
    return render_template("bugs.html", bugs=filtered, owner=owner,
                           severity=severity, status=status)

@app.route("/bugs/add", methods=["GET", "POST"])
@login_required
def add_bug():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        owner = request.form.get("owner", "").strip()
        severity = request.form.get("severity", "Medium")
        if not title or not owner:
            flash("Please enter both bug title and owner.", "error")
            return render_template("add_bug.html")
        bugs = load_bugs()
        next_id = max([b["id"] for b in bugs], default=0) + 1
        bugs.append({
            "id": next_id,
            "title": title,
            "description": description,
            "owner": owner,
            "severity": severity,
            "status": "Open",
            "created_at": datetime.now().strftime("%Y-%m-%d"),
            "resolved_at": ""
        })
        save_bugs(bugs)
        flash("Bug added successfully!", "success")
        return redirect(url_for("bugs"))
    return render_template("add_bug.html")

@app.route("/bugs/<int:bug_id>/status", methods=["POST"])
@login_required
def update_status(bug_id):
    bugs = load_bugs()
    for bug in bugs:
        if bug["id"] == bug_id:
            new_status = request.form.get("status", "Open")
            if new_status in ["Open", "In Progress", "Resolved"]:
                bug["status"] = new_status
                bug["resolved_at"] = datetime.now().strftime("%Y-%m-%d") if new_status == "Resolved" else ""
            break
    save_bugs(bugs)
    flash("Bug status updated.", "success")
    return redirect(url_for("bugs"))

@app.route("/bugs/<int:bug_id>/delete", methods=["POST"])
@login_required
def delete_bug(bug_id):
    bugs = [b for b in load_bugs() if b["id"] != bug_id]
    save_bugs(bugs)
    flash("Bug deleted.", "success")
    return redirect(url_for("bugs"))

if __name__ == "__main__":
    app.run(debug=True)
