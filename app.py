import hashlib
import os
import sqlite3

from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash

DB = os.path.join(os.path.dirname(__file__), "vehicle_info.db")
SECRET_KEY = "change_this_to_a_random_secret"

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/search")
def search():
    q = request.args.get("q", "").strip().upper()
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM vehicles WHERE plate LIKE ? LIMIT 20", (f"%{q}%",))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)

# Admin routes
@app.route("/admin/login", methods=["GET","POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password","")
        conn = get_db(); cur = conn.cursor()
        cur.execute("SELECT * FROM admin WHERE username = ?", (username,))
        row = cur.fetchone()
        conn.close()
        if row:
            hash_try = hashlib.sha256(password.encode("utf-8")).hexdigest()
            if hash_try == row["password_hash"]:
                session["admin_logged_in"] = True
                flash("Logged in","success")
                return redirect(url_for("admin_dashboard"))
        flash("Invalid credentials","danger")
    return render_template("admin_login.html")

@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_logged_in", None)
    flash("Logged out","info")
    return redirect(url_for("admin_login"))

@app.route("/admin/dashboard")
@login_required
def admin_dashboard():
    conn = get_db(); cur = conn.cursor()
    cur.execute("SELECT * FROM vehicles ORDER BY id DESC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return render_template("admin_dashboard.html", vehicles=rows)

@app.route("/admin/add", methods=["POST"])
@login_required
def admin_add():
    plate = request.form.get("plate","").strip().upper()
    state = request.form.get("state","").strip().upper()
    owner_name = request.form.get("owner_name","").strip()
    owner_phone = request.form.get("owner_phone","").strip()
    owner_state = request.form.get("owner_state","").strip()
    car_make = request.form.get("car_make","").strip()
    notes = request.form.get("notes","").strip()
    conn = get_db(); cur = conn.cursor()
    try:
        cur.execute("""INSERT INTO vehicles (plate, state_code, owner_name, owner_phone, owner_state, car_make, notes, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))""", (plate, state, owner_name, owner_phone, owner_state, car_make, notes))
        conn.commit()
        flash("Added","success")
    except Exception as e:
        flash("Error adding: "+str(e),"danger")
    finally:
        conn.close()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/edit/<int:vid>", methods=["POST"])
@login_required
def admin_edit(vid):
    plate = request.form.get("plate","").strip().upper()
    state = request.form.get("state","").strip().upper()
    owner_name = request.form.get("owner_name","").strip()
    owner_phone = request.form.get("owner_phone","").strip()
    owner_state = request.form.get("owner_state","").strip()
    car_make = request.form.get("car_make","").strip()
    notes = request.form.get("notes","").strip()
    conn = get_db(); cur = conn.cursor()
    try:
        cur.execute("""UPDATE vehicles SET plate=?, state_code=?, owner_name=?, owner_phone=?, owner_state=?, car_make=?, notes=? WHERE id=?""",
                    (plate, state, owner_name, owner_phone, owner_state, car_make, notes, vid))
        conn.commit(); flash("Updated","success")
    except Exception as e:
        flash("Error updating: "+str(e),"danger")
    finally:
        conn.close()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/delete/<int:vid>", methods=["POST"])
@login_required
def admin_delete(vid):
    conn = get_db(); cur = conn.cursor()
    try:
        cur.execute("DELETE FROM vehicles WHERE id=?", (vid,))
        conn.commit(); flash("Deleted","success")
    except Exception as e:
        flash("Error deleting: "+str(e),"danger")
    finally:
        conn.close()
    return redirect(url_for("admin_dashboard"))

if __name__ == "__main__":
    app.run(debug=True)