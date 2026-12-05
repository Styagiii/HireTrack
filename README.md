<div align="center">
 
# 🧭 HireTrack
 
**A small recruiter tracker that replaces messy hiring spreadsheets.**
Track jobs and candidates, clean a messy CSV on purpose, ask questions in plain English, and let an assistant propose changes that only happen after you approve.
 
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.x-092E20?logo=django&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-7%20passing-brightgreen)
 
[**Live demo**](https://shivangtyagi976.pythonanywhere.com) · [Run locally](#-run-it-locally) · [How it works](#-how-it-works) · [Deploy](#-deploy-to-pythonanywhere)
 
</div>
 
---
 
## ✨ What it does
 
| # | Feature | What you get |
|---|---|---|
| **01** | **Jobs and candidates (CRUD)** | Add, view, edit and delete candidates and jobs. Move candidates through **Applied → Screen → Interview → Offer → Hired / Rejected**. Search and filter by stage or role. |
| | **Messy CSV import** | Upload a deliberately messy file. Every fix is a visible rule, bad rows are blocked with a reason, and you review before anything is saved. |
| **02** | **Grounded assistant** | Ask *"Who can join soon?"* or *"What is the notice policy?"*. Answers come only from live database rows or an uploaded policy document, **with sources named**. It says **"I don't know"** when it doesn't. |
| **03** | **Safe actions** | The assistant can *propose* a stage move, notice period or note. Nothing changes until you press **Approve**, and only if your role allows it. Every change is logged. |
 
## 👥 Roles and demo logins
 
| Username | Password | Role | Allowed |
|---|---|---|---|
| `recruiter` | `demo1234` | Recruiter | Everything: add, edit, delete, import CSV, move stages, notice periods, notes, upload policy |
| `manager` | `demo1234` | Hiring manager | Move stages and add notes only |
| `viewer` | `demo1234` | Viewer | Read-only |
 
> These are demo credentials for a demo site. Change them before using real data.
 
## 🚀 Run it locally
 
Requires **Python 3.10+** and **Git**.
 
**1. Get the code**
```bash
git clone https://github.com/Styagiii/HireTrack.git
cd HireTrack
```
 
**2. (Recommended) create a virtual environment**
```bash
# Windows
python -m venv venv
venv\Scripts\activate
 
# Mac / Linux
python3 -m venv venv
source venv/bin/activate
```
 
**3. Install Django**
```bash
python -m pip install -r requirements.txt
```
> On a locked-down Windows laptop, `pip.exe` may be blocked by an Application Control policy. Running pip as `python -m pip` avoids that.
 
**4. Create the database and demo data**
```bash
python manage.py migrate
python manage.py seed_demo
```
 
**5. Start the server**
```bash
python manage.py runserver
```
Open **http://127.0.0.1:8000** and log in. The "development server" warning in the terminal is normal. It only means `runserver` is for local use.
 
**6. Run the tests**
```bash
python manage.py test
```
You should see `OK`.
 
## 🎬 Try it in 3 minutes
 
1. Log in as **`recruiter`**, open **Import & clean**, upload `sample_messy.csv` and click **Clean & preview**.
   Blocked rows (missing name, invalid email, duplicate email) are explained. Fixed values (names, phone numbers, stages, notice periods like *"2 months"* or *"serving - 15d"*) show next to the originals. Untick anything, then import.
2. Open **Assistant** and ask:
   - `Who can join soon?` → answer from live rows, with a source line, and a note that some notice periods are unknown.
   - `What is the policy on notice periods?` → quotes the matching policy paragraph and cites it.
   - `What is the CEO salary?` → **"I don't know"**, with no invented source.
3. Type `Move Neha Gupta to Screen`. A card shows *before → after*. Nothing changes until you press **Approve**.
4. Log in as **`manager`** and try `Set notice for Neha Gupta to 5` → refused. Log in as **`viewer`** and try any change → refused.
5. Check the **change log** at the bottom of the Assistant page.
 
## 🧩 How it works
 
```
HireTrack/
├── manage.py
├── requirements.txt
├── sample_messy.csv          # a deliberately messy file to import
├── config/                   # Django settings and root URLs
└── tracker/
    ├── models.py             # Job, Candidate, PolicyDoc, Proposal (pending changes), AuditLog
    ├── cleaning.py           # CSV cleaning rules
    ├── assistant.py          # answer(), propose(), apply()
    ├── permissions.py        # role → allowed actions table
    ├── views.py              # CRUD, import preview/confirm, assistant, approve/cancel
    ├── templates/            # plain HTML templates
    ├── tests.py              # cleaning, grounded answers, approval and permission checks
    └── management/commands/seed_demo.py
```
 
### Design decisions
 
- **Rules, not an LLM.** Every assistant answer comes from a database query or a policy paragraph, so every answer is traceable and nothing is invented. The trade-off is that it only understands a fixed set of question shapes. `answer()` is the single place to plug in a language model later.
- **Grounded or silent.** Candidate answers cite the live candidates table. Policy answers cite the paragraph number. Missing data, like an unknown notice period, is reported as unknown and never guessed.
- **Propose, then approve.** Chat creates a `Proposal` row. Only the **Approve** button calls `apply()`, which re-checks the user's permission at that moment, validates the value, writes the change and logs it. Chat can never delete anything.
- **Cleaning is explicit.** Each fix is a small rule in `cleaning.py`. Rows that can't be trusted are blocked with a reason instead of silently repaired, and the user reviews before saving.
- **Permissions in one place.** `permissions.py` is one table used by both the UI and the assistant, so chat can never do more than the user could do by clicking.
 
### What the CSV cleaner fixes
 
| Problem in the file | Result |
|---|---|
| `  riya  PATEL ` | `Riya Patel` |
| `098765-11111`, `91 90000 12345` | `+91 98765 11111`, `+91 90000 12345` |
| `12345` (not a phone number) | dropped, flagged |
| `immediate`, `asap`, `2 months`, `6 wks`, `serving - 15d` | `0`, `0`, `60`, `42`, `15` days |
| `SCREENING`, `Interviewing`, `New`, `hired??` | `Screen`, `Interview`, `Applied`, `Hired` |
| `ml engineer` / `ML Engineer` | one job: `ML Engineer` |
| Missing name, invalid email, duplicate email | **blocked**, with the reason shown |
 
## ☁️ Deploy to PythonAnywhere
 
Free and no card needed. It runs in the cloud, so local laptop restrictions don't matter.
 
**A. Add production settings** (already in `config/settings.py`, switched on only when the environment variable `HIRETRACK_PROD` is set):
```python
import os
if os.environ.get('HIRETRACK_PROD'):
    DEBUG = False
    SECRET_KEY = os.environ['SECRET_KEY']
    ALLOWED_HOSTS = [os.environ['HOST']]
    CSRF_TRUSTED_ORIGINS = ['https://' + os.environ['HOST']]
```
Push it to GitHub (`git add . && git commit -m "Production settings" && git push`).
 
**B. Create the account.** Sign up for a free *Beginner* account at pythonanywhere.com. Your site will be `YOURUSERNAME.pythonanywhere.com`.
 
**C. Install the project.** Open **Consoles → Bash** and run:
```bash
git clone https://github.com/Styagiii/HireTrack.git
cd HireTrack
mkvirtualenv --python=/usr/bin/python3.10 hiretrack-env
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
```
Folder names are case-sensitive: it's `HireTrack`, not `hiretrack`.
 
**D. Create the web app.** On the **Web** tab click **Add a new web app → Manual configuration**, choose the same Python version as in step C, then set:
 
| Field | Value |
|---|---|
| Source code | `/home/YOURUSERNAME/HireTrack` |
| Virtualenv | `/home/YOURUSERNAME/.virtualenvs/hiretrack-env` |
 
These must be folder paths starting with `/home/`, not web addresses.
 
**E. Edit the WSGI file.** Click the WSGI configuration file link, delete everything and paste:
```python
import os, sys
path = '/home/YOURUSERNAME/HireTrack'
if path not in sys.path:
    sys.path.insert(0, path)
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
os.environ['HIRETRACK_PROD'] = '1'
os.environ['SECRET_KEY'] = 'PASTE-A-LONG-RANDOM-STRING'
os.environ['HOST'] = 'YOURUSERNAME.pythonanywhere.com'
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```
Generate your own secret with `python -c "import secrets; print(secrets.token_urlsafe(50))"`. Never commit it to GitHub.
 
**F. Go live.** Click **Save**, go back to the **Web** tab and press the green **Reload** button. Open `https://YOURUSERNAME.pythonanywhere.com`.
 
**Updating later:**
```bash
cd ~/HireTrack && git pull
```
Then press **Reload** on the Web tab.
 
### Troubleshooting
 
| Problem | Fix |
|---|---|
| `pip.exe` blocked on Windows | Use `python -m pip install -r requirements.txt` |
| `git clone` asks for a username | The link is wrong or the repo is private. Copy the link from the green **Code** button |
| `cd: hiretrack: No such file` | Folder names are case-sensitive. Use `cd HireTrack` |
| Error page after Reload | Open the **Error log** link on the Web tab and read the last lines |
| `ModuleNotFoundError: django` | The Virtualenv path is wrong or empty |
| 403 when logging in, or `DisallowedHost` | `HOST` in the WSGI file doesn't exactly match your site address |
 
## ⚠️ Limitations
 
- The assistant is rule-based and keyword-matched. Unusual phrasing may get "I don't know".
- Policy search is keyword overlap over paragraphs, not semantic search.
- SQLite and the demo logins are for demos. For real use, add stronger passwords, a production database and backups.
- Phone cleaning assumes Indian numbers (10 digits, `+91`).
 
