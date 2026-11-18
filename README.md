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

Accounts are provisioned by the trusted server operator: set LOMS_USER_PASSWORD, then `python manage.py provision_loms --username NAME --role coordinator`. Supported roles are the five listed above. Create an offering using `--offering-json configuration.json` with keys course_code, hijri_year, semester, coordinator (username), optional hijri_date (YYYY-MM-DD for historical data), sections (object mapping section numbers to instructor usernames). No student accounts or public registration exist.

For a staff member who teaches and coordinates, run `python manage.py provision_loms --username NAME --full-name "Full Name" --role instructor --role coordinator` with the same password setup. Assign the account to the course as coordinator and to each section it teaches. One login shows both workspaces. Course permissions apply only to offerings assigned for coordination, and teaching permissions apply only to sections assigned for instruction.

## Verification

```text
python -m coverage run -m pytest -q
python -m coverage report
python scripts/generate_reference.py
python scripts/render_diagrams.py --jar /path/to/plantuml.jar --java /path/to/java
```

Java 17+ is required for the supplied renderer workflow. PNGs are already included. See docs/REQUIREMENTS_TRACEABILITY.md for implementation evidence and acceptance limits, docs/USER_GUIDE.md for bilingual instructions, and docs/PERFORMANCE.json for measured server timings. PostgreSQL/Docker execution and long-term availability were not verified on the development machine. Word export structure is tested; a two-page Arabic report was visually inspected in Microsoft Word.

## Faculty report exports

Word export fills the completed faculty report template. The report editor supplies the cover fields, uncovered-topic details, and development-plan details. The sample course's data and spreadsheet screenshot were removed from the reusable template. Word refreshes the table of contents when fields are updated. Pagination depends on the amount of course content and the fonts installed on the machine.

PDF export converts the same Word document with LibreOffice Writer. Docker installs the converter. For a native installation, install LibreOffice Writer and add soffice to PATH or set LOMS_SOFFICE to its executable path. Install licensed copies of the template fonts on the rendering machine for the closest match. If the converter is unavailable, LOMS generates a PDF with the faculty report using the original page artwork and an embedded Arabic font. The fallback uses its own pagination and table layout.

Use **Export Excel with charts** on the course page for editable column charts and the supporting marks and outcome mapping. Instructors receive only their assigned sections.

## Importing question marks

Assigned instructors can open **Import question marks** from the section's marks panel. Download the Excel template and fill the last column with a manual mark or a multiple-choice response. Use the Questions sheet to look up question IDs and maximum marks. Excel and UTF-8 CSV uploads use the same three column headers. Leave cells blank to skip them. Preview the changes, then confirm to save the batch. A preview expires after 30 minutes. If a mark or question changes before confirmation, upload the file again. Split batches above 5,000 changes.

## Department pilot

- Instructors can use Enter and Shift+Enter to move through the marks grid. Shift+Up and Shift+Down keep the same question while moving between students.
- Coordinators and administrators can reuse the latest accessible approved setup from an empty draft of the same course. Matching section numbers determine which assessments and question mappings are copied.
- Department heads can open the review queue from Subjects. Submitted reports appear first. The queue uses the current report states and has no due dates.
- Coordinators can record one improvement action per below-target outcome. The follow-up page shows the prior approved action and result when an accessible earlier offering exists.
- Department heads, quality reviewers and administrators can open the program outcome map. It groups approved course outcomes by their recorded program codes. An authoritative program catalogue and department scoping are needed before interpreting missing coverage across the university.

For a demo, use a sample draft as an instructor to review the checklist and enter marks. Have the coordinator explain a result and submit the completed course. Then sign in as the department head, open the review queue, approve the report and export it. An uncoached faculty trial and university sign-in and data integration require the university's participation.

Automatic grades use the unrounded percentage of total earned marks over total available marks. Active students need marks for every configured question. Cutoffs are A+ 95, A 90, B+ 85, B 80, C+ 75, C 70, D+ 65, D 60, and F below 60. Existing grades are preserved as overrides. Instructors can select Automatic in Final grades to resume recalculation.

Use **Preview report** on a course to see its PDF before downloading. Coordinators and administrators can move draft offerings to **Course trash**, individually or by semester. Restore recovers the offering with its sections and data. **Undo last trash action** reverses that account's most recent trash or restore operation. Submitted and approved offerings remain protected.

Use **Delete permanently** in Course trash and confirm to remove a trashed draft and its course data. Permanent deletion cannot be undone. The system retains audit history with the original course ID and records who deleted the draft.
