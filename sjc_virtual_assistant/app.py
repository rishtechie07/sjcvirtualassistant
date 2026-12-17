"""Flask routes: public pages, /chat, and the admin dashboard."""
import os, secrets
from datetime import date
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, abort, flash
from werkzeug.security import check_password_hash
from database import init_db, query, execute
from chatbot import process_question

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-before-deploying")
init_db()

# Tables the admin may manage: url name -> (table, primary key, editable columns)
TABLES = {
    "departments": ("departments", "department_id", ["department_name", "department_description", "hod_name", "contact_email", "source_url"]),
    "faculty": ("faculty", "faculty_id", ["faculty_name", "department_id", "designation", "qualifications", "specialization", "official_email", "profile_url", "source_url"]),
    "courses": ("courses", "course_id", ["department_id", "course_name", "course_level", "duration", "eligibility", "source_url"]),
    "information": ("college_information", "info_id", ["category", "title", "description", "source_url"]),
    "admissions": ("admissions", "admission_id", ["programme_name", "eligibility", "application_process", "fee_details", "source_url"]),
    "facilities": ("facilities", "facility_id", ["facility_name", "description", "contact_information", "source_url"]),
    "faqs": ("faqs", "faq_id", ["question", "answer", "category", "keywords", "source_url"]),
}

def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapper

@app.before_request
def check_csrf():
    """Every admin POST must carry the token stored in the session."""
    if request.method == "POST" and request.path.startswith("/admin"):
        if request.form.get("csrf_token") != session.get("csrf_token"):
            abort(400)

@app.context_processor
def inject_csrf():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)
    return {"csrf_token": session["csrf_token"]}

# ---------- public pages ----------
@app.route("/")
def home(): return render_template("index.html")

@app.route("/about")
def about(): return render_template("about.html")

@app.route("/contact")
def contact(): return render_template("contact.html")

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = data.get("message", "")
    if not isinstance(message, str) or not message.strip():
        return jsonify({"response": "Please type or say a question."}), 400
    message = message.strip()[:300]
    try:
        reply = process_question(message)
    except Exception:
        reply = "Something went wrong while searching. Please try again."
    execute("INSERT INTO chat_history (user_question, assistant_response) VALUES (?, ?)", (message, reply))
    return jsonify({"response": reply})

# ---------- admin ----------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        rows = query("SELECT * FROM admins WHERE username = ?", (request.form.get("username", ""),))
        if rows and check_password_hash(rows[0]["password_hash"], request.form.get("password", "")):
            session["admin"] = rows[0]["username"]
            return redirect(url_for("admin_dashboard"))
        flash("Wrong username or password.")
    return render_template("admin_login.html")

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))

@app.route("/admin/dashboard")
@login_required
def admin_dashboard():
    counts = {name: query("SELECT COUNT(*) AS n FROM " + t[0])[0]["n"] for name, t in TABLES.items()}
    return render_template("admin_dashboard.html", page="home", counts=counts, tables=TABLES)

@app.route("/admin/history")
@login_required
def admin_history():
    rows = query("SELECT * FROM chat_history ORDER BY chat_id DESC LIMIT 200")
    return render_template("admin_dashboard.html", page="history", rows=rows, tables=TABLES)

@app.route("/admin/<name>", methods=["GET", "POST"])
@login_required
def admin_table(name):
    if name not in TABLES: abort(404)
    table, pk, cols = TABLES[name]               # identifiers come from the fixed dict above
    if request.method == "POST":
        values = [request.form.get(c, "").strip() or None for c in cols]
        if values[0] is None and cols[0] not in ("department_id",):
            flash("The first field is required."); return redirect(url_for("admin_table", name=name))
        record_id = request.form.get("record_id")
        stamp = [] if table == "faqs" else [date.today().isoformat()]
        extra_col = "" if table == "faqs" else ", updated_at"
        try:
            if record_id:
                sets = ", ".join(c + " = ?" for c in cols) + (", updated_at = ?" if stamp else "")
                execute("UPDATE %s SET %s WHERE %s = ?" % (table, sets, pk), values + stamp + [record_id])
            else:
                marks = ", ".join("?" * (len(cols) + len(stamp)))
                execute("INSERT INTO %s (%s%s) VALUES (%s)" % (table, ", ".join(cols), extra_col, marks), values + stamp)
            flash("Saved.")
        except Exception as e:
            flash("Could not save: " + str(e))
        return redirect(url_for("admin_table", name=name))
    edit_row = None
    if request.args.get("edit", "").isdigit():
        found = query("SELECT * FROM %s WHERE %s = ?" % (table, pk), (request.args["edit"],))
        edit_row = found[0] if found else None
    rows = query("SELECT * FROM " + table)
    return render_template("admin_dashboard.html", page="table", name=name, cols=cols, pk=pk,
                           rows=rows, edit_row=edit_row, tables=TABLES)

@app.route("/admin/<name>/delete/<int:record_id>", methods=["POST"])
@login_required
def admin_delete(name, record_id):
    if name not in TABLES: abort(404)
    table, pk, _ = TABLES[name]
    execute("DELETE FROM %s WHERE %s = ?" % (table, pk), (record_id,))
    flash("Deleted.")
    return redirect(url_for("admin_table", name=name))

if __name__ == "__main__":
    app.run(debug=True)
