"""Loads data/collected_data.json into SQLite. Run: python import_data.py
Warning: it clears the imported tables first, so run it once on a fresh database."""
import json
from database import init_db, get_connection, BASE_DIR
import os

def import_all():
    init_db()
    with open(os.path.join(BASE_DIR, "data", "collected_data.json"), encoding="utf-8") as f:
        data = json.load(f)
    day = data["collected_on"]
    conn = get_connection()
    for table in ["courses", "faculty", "departments", "college_information", "facilities", "admissions"]:
        conn.execute(f"DELETE FROM {table}")          # table names are fixed above, not user input
    d = data["departments"]
    for name in d["names"]:
        conn.execute("INSERT INTO departments (department_name, source_url, updated_at) VALUES (?,?,?)",
                     (name, d["source_url"], day))     # hod_name stays empty: not verified
    def dept_id(name):
        row = conn.execute("SELECT department_id FROM departments WHERE department_name = ?", (name,)).fetchone()
        return row[0] if row else None
    for h in data.get("hods", []):
        conn.execute("UPDATE departments SET hod_name = ?, source_url = ?, updated_at = ? WHERE department_name = ?",
                     (h["name"], h["source_url"], day, h["dept"]))
    for f in data.get("faculty", []):
        conn.execute("""INSERT INTO faculty (faculty_name, department_id, designation, qualifications,
                        official_email, profile_url, source_url, updated_at) VALUES (?,?,?,?,?,?,?,?)""",
                     (f["name"], dept_id(f["dept"]), f.get("designation"), f.get("qualifications"),
                      f.get("email"), f.get("profile_url"), f["source_url"], day))
    for c in data["courses"]:
        conn.execute("INSERT INTO courses (course_name, course_level, source_url, updated_at) VALUES (?,?,?,?)",
                     (c["course_name"] + " (" + c["note"] + ")", c["course_level"], data["courses_source_url"], day))
    for i in data["college_information"]:
        conn.execute("INSERT INTO college_information (category,title,description,source_url,updated_at) VALUES (?,?,?,?,?)",
                     (i["category"], i["title"], i["description"], i["source_url"], day))
    for fa in data["facilities"]:
        conn.execute("INSERT INTO facilities (facility_name,description,source_url,updated_at) VALUES (?,?,?,?)",
                     (fa["facility_name"], fa["description"], fa["source_url"], day))
    for a in data["admissions"]:
        conn.execute("INSERT INTO admissions (programme_name,application_process,source_url,updated_at) VALUES (?,?,?,?)",
                     (a["programme_name"], a["application_process"], a["source_url"], day))
    conn.commit()
    conn.close()
    print("Imported data collected on", day)

if __name__ == "__main__":
    import_all()
