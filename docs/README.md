# LOMS 1.0

Django application implementing the supplied LOMS SRS v1.0. Arabic RTL interface, Decimal calculations, transactional workflow, audited edits, atomic CSV/XLSX imports and Arabic DOCX/PDF exports.

## Local setup (Python 3.12)

```powershell
python -m venv .venv
.venv/Scripts/Activate.ps1
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py collectstatic --noinput
$env:LOMS_SEED_PASSWORD = 'Choose-A-Strong-Demo-Password!'
python manage.py seed_loms --sections 30 --students 2000
python manage.py runserver
```

Open http://127.0.0.1:8000. Seed usernames: administrator, coordinator, instructor, department_head, quality_reviewer. All use the password explicitly supplied above. Seed requires a fresh database. For a smaller demo use `--sections 2 --students 6`. Linux: activate `.venv/bin/activate` and use `export LOMS_SEED_PASSWORD=...`.

## Production and Docker

Copy `.env.example` to `.env`, set unique secrets and run `docker compose up --build`. The migration service completes before Gunicorn starts. PostgreSQL data persists in a named volume. Run `docker compose exec -e LOMS_SEED_PASSWORD web python manage.py seed_loms` only in a fresh demonstration database. Production requires HTTPS termination, DEBUG=0, secure cookies and correct ALLOWED_HOSTS. Configure the reverse proxy before enabling SECURE_SSL_REDIRECT. Never use the Django development server for production.

Accounts are provisioned by the trusted server operator: set LOMS_USER_PASSWORD, then `python manage.py provision_loms --username NAME --role coordinator`. Supported roles are the five listed above. Create an offering using `--offering-json configuration.json` with keys course_code, hijri_year, semester, coordinator (username), hijri_date (YYYY-MM-DD), sections (object mapping section numbers to instructor usernames). No student accounts or public registration exist.

## Verification

```text
python -m coverage run -m pytest -q
python -m coverage report
python scripts/generate_reference.py
python scripts/render_diagrams.py --jar /path/to/plantuml.jar --java /path/to/java
```

Java 17+ is required for the supplied renderer workflow. PNGs are already included. See docs/REQUIREMENTS_TRACEABILITY.md for implementation evidence and acceptance limits, docs/USER_GUIDE.md for bilingual instructions, and docs/PERFORMANCE.json for measured server timings. PostgreSQL/Docker execution and long-term availability were not verified on the development machine. Word export structure is tested; a two-page Arabic report was visually inspected in Microsoft Word.

## Updating to 1.1

Run `python manage.py migrate` and `python manage.py collectstatic --noinput`, then restart the server. Migration 0003 preserves existing outcomes and adds extensible categories. The header now provides English/Arabic switching and password change. Administrators/coordinators can add subjects from the subject list; coordinators can add domains in the outcome editor.
