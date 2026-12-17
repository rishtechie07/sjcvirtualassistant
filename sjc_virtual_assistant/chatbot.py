"""Rule-based assistant: clean text -> find intent -> query SQLite. No AI model is used."""
import re
from database import query

FALLBACK = ("I couldn't find verified information about this in the SJC database. "
            "Please contact the college or visit the official website.")

# Step 1: synonyms so different wordings become the same keyword
SYNONYMS = {
    "heads": "head", "headed": "head", "professors": "faculty", "professor": "faculty",
    "teachers": "faculty", "teacher": "faculty", "staff": "faculty", "lecturers": "faculty",
    "programmes": "course", "programme": "course", "programs": "course", "program": "course",
    "courses": "course", "degrees": "course", "degree": "course",
    "departments": "department", "dept": "department", "depts": "department",
    "facilities": "facility", "labs": "lab", "laboratories": "lab", "hostels": "hostel",
    "phone": "contact", "email": "contact", "address": "contact", "contacts": "contact",
    "admissions": "admission", "eligible": "eligibility", "hii": "hi", "hey": "hello",
    "recruiters": "placement", "placements": "placement", "jobs": "placement",
}
# Abbreviations / names for departments (longest match wins)
DEPT_ALIASES = {
    "cs": "Computer Science", "comp sci": "Computer Science", "computer science": "Computer Science",
    "it department": "Information Technology", "information technology": "Information Technology",
    "ds": "Data Science", "data science": "Data Science",
    "cca": "Commerce Computer Application", "commerce computer application": "Commerce Computer Application",
    "commerce honours": "Commerce Honours", "commerce": "Commerce",
    "bba": "Business Administration", "business administration": "Business Administration",
    "hrm": "Human Resource Management", "human resource management": "Human Resource Management",
    "maths": "Mathematics", "mathematics": "Mathematics", "stats": "Statistics", "statistics": "Statistics",
    "english": "English", "tamil": "Tamil", "french": "French", "hindi": "Hindi", "sanskrit": "Sanskrit",
    "history": "History", "economics": "Economics", "physics": "Physics", "chemistry": "Chemistry",
    "electronics": "Electronics", "botany": "Botany", "biochemistry": "Biochemistry",
    "biotechnology": "Biotechnology",
}
STOP = set("what is are the of in at about tell me who which do you have available there a an to for and "
           "how can i give show list all sjc college st josephs joseph s any does department course "
           "facility information details detail please find search see look need want dr prof".split())

def clean_text(text):
    """Lowercase, remove punctuation, apply synonyms. Returns (clean_string, word_list)."""
    text = re.sub(r"[^a-z0-9 ]", " ", text.lower().replace("'", ""))
    words = [SYNONYMS.get(w, w) for w in text.split()]
    return " ".join(words), words

def find_department(clean):
    """Return the departments row mentioned in the question, or None."""
    for alias in sorted(DEPT_ALIASES, key=len, reverse=True):
        if re.search(r"\b" + re.escape(alias) + r"\b", clean):
            rows = query("SELECT * FROM departments WHERE department_name = ?", (DEPT_ALIASES[alias],))
            return rows[0] if rows else None
    return None

def identify_intent(clean, words):
    """Rules are checked in order; the first one that matches wins."""
    w = set(words)
    if w & {"hello", "hi"} and len(words) <= 4: return "greeting"
    if "principal" in w: return "get_principal_details"
    if "hod" in w or ("head" in w and ("department" in w or find_department(clean))): return "get_department_hod"
    if "eligibility" in w: return "get_eligibility"
    if w & {"admission", "apply", "application", "enroll", "join"}: return "get_admission_details"
    if "placement" in w: return "get_placement_information"
    if "contact" in w or "location" in w: return "get_contact_details"
    if w & {"facility", "library", "hostel", "lab", "museum", "herbarium", "campus"}: return "get_facilities"
    if "faculty" in w: return "search_faculty"
    if "course" in w: return "search_courses"
    if "department" in w: return "get_department_list"
    if w & {"vision", "mission"}: return "get_vision"
    if w & {"naac", "nirf", "ranking", "rank", "accreditation", "accredited"}: return "get_accreditation"
    if w & {"history", "founded", "established", "about", "estd"}: return "get_college_history"
    return "unknown"

def with_source(text, url):
    return text + ("\n\nSource: " + url if url else "")

def get_college_information(category):
    rows = query("SELECT * FROM college_information WHERE category = ?", (category,))
    if not rows: return None
    return with_source("\n".join(r["description"] for r in rows), rows[0]["source_url"])

def search_department(clean, want_hod=False):
    dept = find_department(clean)
    if want_hod:
        if dept is None:
            return "Which department do you mean? For example: Who is the HOD of Computer Science?"
        if not dept["hod_name"]: return None
        return with_source("The HOD of %s is %s." % (dept["department_name"], dept["hod_name"]), dept["source_url"])
    rows = query("SELECT department_name, source_url FROM departments ORDER BY department_name")
    if not rows: return None
    return with_source("SJC departments:\n" + "\n".join("• " + r["department_name"] for r in rows), rows[0]["source_url"])

def search_faculty(clean, words):
    dept = find_department(clean)
    if dept:
        rows = query("SELECT * FROM faculty WHERE department_id = ?", (dept["department_id"],))
    else:
        names = [w for w in words if w not in STOP and w != "faculty" and len(w) > 2]
        if not names:
            return "Which department's faculty would you like to see? For example: Faculty in Computer Science."
        rows = []
        for n in names:
            rows += query("SELECT * FROM faculty WHERE faculty_name LIKE ?", ("%" + n + "%",))
    rows = list({r["faculty_id"]: r for r in rows}.values())     # remove duplicates
    if not rows: return None
    lines = ["• %s - %s" % (r["faculty_name"], r["designation"] or "designation not listed")
             + (" (" + r["official_email"] + ")" if r["official_email"] else "") for r in rows]
    return with_source("Faculty found:\n" + "\n".join(lines), rows[0]["source_url"])

def search_course(clean):
    dept = find_department(clean)
    if dept:
        rows = query("SELECT * FROM courses WHERE department_id = ?", (dept["department_id"],))
    else:
        rows = query("SELECT * FROM courses")
    if not rows: return None
    lines = ["• %s [%s]" % (r["course_name"], r["course_level"] or "level not listed") for r in rows]
    return with_source("Courses in the database:\n" + "\n".join(lines), rows[0]["source_url"])

def search_admission(eligibility_only=False):
    rows = query("SELECT * FROM admissions")
    if eligibility_only:
        rows = [r for r in rows if r["eligibility"]]
        if not rows:
            return ("I couldn't find verified eligibility details in the SJC database. "
                    "The official prospectus is on the admission portal: https://admission.sjctni.edu/")
        return with_source("\n".join("%s: %s" % (r["programme_name"], r["eligibility"]) for r in rows), rows[0]["source_url"])
    if not rows: return None
    return with_source("\n".join("%s: %s" % (r["programme_name"], r["application_process"] or "details not listed") for r in rows), rows[0]["source_url"])

def search_facility(words):
    specific = [w for w in words if w not in STOP and w not in {"facility", "campus"}]
    if specific:
        rows = []
        for w in specific:
            rows += query("SELECT * FROM facilities WHERE facility_name LIKE ? OR description LIKE ?",
                          ("%" + w + "%", "%" + w + "%"))
    else:
        rows = query("SELECT * FROM facilities")
    if not rows: return None
    seen, lines = set(), []
    for r in rows:
        if r["facility_id"] not in seen:
            seen.add(r["facility_id"]); lines.append("• %s: %s" % (r["facility_name"], r["description"]))
    return with_source("\n".join(lines), rows[0]["source_url"])

def search_faq(words):
    """Last chance: look for a saved FAQ whose keywords appear in the question."""
    for r in query("SELECT * FROM faqs"):
        keys = [k.strip().lower() for k in (r["keywords"] or "").split(",") if k.strip()]
        if keys and any(k in words for k in keys):
            return with_source(r["answer"], r["source_url"])
    return None

def process_question(text):
    clean, words = clean_text(text)
    intent = identify_intent(clean, words)
    if intent == "greeting":
        return "Hello! Welcome to St. Joseph's College. How can I help you?"
    answer = {
        "get_college_history": lambda: get_college_information("history"),
        "get_principal_details": lambda: get_college_information("principal"),
        "get_vision": lambda: get_college_information("vision"),
        "get_accreditation": lambda: get_college_information("accreditation"),
        "get_placement_information": lambda: get_college_information("placement"),
        "get_contact_details": lambda: get_college_information("contact"),
        "get_department_list": lambda: search_department(clean),
        "get_department_hod": lambda: search_department(clean, want_hod=True),
        "search_faculty": lambda: search_faculty(clean, words),
        "search_courses": lambda: search_course(clean),
        "get_admission_details": lambda: search_admission(),
        "get_eligibility": lambda: search_admission(eligibility_only=True),
        "get_facilities": lambda: search_facility(words),
    }.get(intent, lambda: None)()
    return answer or search_faq(words) or FALLBACK
