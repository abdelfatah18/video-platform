# Personal Video Platform — Backend

PowerShell (Windows), from `backend/`:

```powershell
python -m venv ..\backend.venv
..\backend.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env        # then edit it (DJANGO_SECRET_KEY, DJANGO_DEBUG=True for local)
Copy-Item db.sqlite3 db.sqlite3.bak   # back up your existing data first
python manage.py migrate
python manage.py createsuperuser   # this account is the creator (staff)
python manage.py test -v 2
python manage.py runserver
```

Docs: `docs/PROJECT_STATE.md`, `docs/TECH_DEBT.md`, `docs/API.md`.
Sync YouTube videos from the command line: `python manage.py sync_social_accounts`.
