# SJC Virtual Assistant (rule-based, voice-enabled)

Flask + SQLite + vanilla JS. No AI models or paid APIs.

## Run locally
```
pip install -r requirements.txt
python import_data.py      # creates database/sjc_virtual_assistant.db and loads data/collected_data.json
python app.py              # open http://127.0.0.1:5000
```
Admin login: http://127.0.0.1:5000/admin/login  -  user `admin`, password `ChangeMe@123`.
Change it before deploying (see "Change the admin password" below). Use Chrome or Edge for voice.

## How the chatbot works (chatbot.py)
1. `clean_text()` lowercases, strips punctuation and swaps synonyms ("heads" -> "head", "programme" -> "course").
2. `find_department()` spots department names and abbreviations ("CS" = Computer Science).
3. `identify_intent()` checks keyword rules in a fixed order; the first match wins.
4. A search function (`search_department`, `search_faculty`, `search_course`, `search_admission`, `search_facility`, `get_college_information`) runs a parameterized SQL query.
5. If nothing is found, the exact fallback message is returned. `process_question()` ties these steps together.

## How data is stored
`data/collected_data.json` holds facts copied from official SJC pages with source URL and collected date.
`import_data.py` inserts them into SQLite. Every answer ends with its source URL. Add or fix records in the admin dashboard.

## Voice (static/js/voice.js)
`startListening`, `stopListening`, `processVoiceInput`, `speakResponse`, `stopSpeaking`, `enableVoiceMode`, `disableVoiceMode`.
Voice mode listens, sends the text to /chat, speaks the answer, then listens again. The microphone is released when voice mode stops.

## Change the admin password
```
python -c "from werkzeug.security import generate_password_hash as g; print(g('YourNewPassword'))"
```
Then run: `sqlite3 database/sjc_virtual_assistant.db "UPDATE admins SET password_hash='PASTE_HASH' WHERE username='admin'"`

## Deploy (example: PythonAnywhere or Render)
1. Upload the folder, install requirements, run `python import_data.py` once.
2. Set the environment variable `SECRET_KEY` to a long random string.
3. Use `gunicorn app:app` (Render) or the WSGI file (PythonAnywhere). Serve over HTTPS: browsers only allow the microphone on HTTPS or localhost.

## Known limitations
- Data is limited to what could be verified (see below); HODs, faculty, eligibility, fees and department-wise courses are empty until you add them in the admin dashboard.
- Principal: the 2025-26 prospectus says Rev. Dr. S. Mariadoss SJ; Wikipedia lists a different name. Verify with the college.
- The contact phone/email come from a 2019-20 report and need checking.
- The official logo could not be downloaded here: save it as static/images/sjc_logo.png. Colours are the suggested palette, not verified from the site.
- `scraper.py` is not included; data was collected manually from official pages and PDFs.
- Tamil selector changes the speech language only; answers are English, and Tamil speech works only if the device has a Tamil voice.
- No login rate limiting. Voice and mobile layout were not tested in real browsers here.
