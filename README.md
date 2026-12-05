# HireTrack (Django)

Smallest working recruiter tracker: Django + SQLite, server-rendered templates, no JS framework, no LLM.

    pip install -r requirements.txt
    python manage.py migrate
    python manage.py seed_demo      # users recruiter / manager / viewer, password demo1234
    python manage.py runserver      # http://127.0.0.1:8000
    python manage.py test           # cleaning rules, grounded answers, approval + permission checks

| Part | Where |
|---|---|
| 01 CRUD + messy CSV | `views.py`, `cleaning.py`, try `sample_messy.csv` on the Import page (Recruiter) |
| 02 Grounded chatbot | `assistant.py` (`answer`): live DB rows or policy paragraphs only, cites sources, says "I don't know" |
| 03 Safe actions | `assistant.py` (`propose`/`apply`) + `permissions.py`: chat creates a pending `Proposal`; only Approve writes; permission re-checked on approval; all writes audited |

Roles: Recruiter (everything), Hiring manager (stage + notes), Viewer (read-only). Chat never deletes.
