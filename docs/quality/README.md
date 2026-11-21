# Reproduce the code-health reports

Use Python 3.12 and OODM CLI **2.0.1**. Keep all application modules in scope and
retain the existing coverage configuration. For PostgreSQL-specific cases configure
POSTGRES_* or DATABASE_URL for a disposable test database and LOMS_PG_BIN for the
native client tools. The professor workspace suite is excluded at the user's request.

```powershell
python -m coverage run -m pytest -q --ignore=tests/test_diagrams.py
python -m coverage xml -o coverage.xml
python scripts/generate_reference.py
python scripts/check_quality_traceability.py
oodm . --coverage-report coverage.xml --class-diagram docs/diagrams/classes.puml --sequence docs/diagrams/submit.puml --usecases docs/quality/usecases-name-only.txt --arch docs/quality/architecture.json --format html --out name-only-report.html
oodm . --coverage-report coverage.xml --class-diagram docs/diagrams/classes.puml --sequence docs/diagrams/submit.puml --usecases docs/quality/usecases-mapped.txt --arch docs/quality/architecture.json --format html --out mapped-report.html
```

Repeat the final two commands with `--format json` to retain exact metric values.
The architecture rules and all 44 use-case labels match the original baseline.
The explicit mapping input adds exact implemented symbols using the tool's supported
keyword syntax. Four labels remain unmapped: three framework-owned route operations
and the excluded professor workspace. Running tests is still essential: the tool
matches names and does not verify behavior or scenario ordering.

Report both composite scores. A higher mapped score partly reflects explicit
traceability; it must not be described as a code-only improvement from the original
name-only baseline. Formatting, module decomposition, storage interfaces and fixed
export geometry are actual code changes. JSON translation catalogs are data resources;
their code lookup and package-inclusion behavior remain part of the application.

To review a mapping change, edit use_cases.json, verify its named source and tests,
then run `python scripts/check_quality_traceability.py --write`. The checker preserves
all original labels and refuses nonexistent implementation/test declarations.

Latest verified checkpoint: 90/100 mapped; 85/100 name-only; 210 PostgreSQL tests
passed; 200 SQLite tests passed with 10 PostgreSQL-only skips; 94.9% line coverage.
Exact metric values are retained in RESULTS.json. Maintainability index is still
40.7, so the composite score does not mean every metric is excellent.
