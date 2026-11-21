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

## Use case evidence and default discovery

The root usecases.txt is generated from the checked mapped input, so OODM's normal
use-case-file discovery uses the reviewed references. The original 44-label name-only
input remains available for comparison. This changes the default input, not the
matching algorithm, thresholds or implementation scope. Framework-owned routes stay
unmapped because their handlers are supplied by Django rather than declared here.

The source checker now verifies each framework route's name, handler and import
provider. Runtime tests separately resolve the URL and exercise actual HTTP behavior.
To verify that all referenced tests actually ran successfully:

```powershell
python -m pytest -q --ignore=tests/test_diagrams.py --junitxml=tests.xml
python scripts/use_case_evidence.py --junit tests.xml --output use-case-evidence
```

This produces a supplemental HTML/JSON matrix and fails for any non-excluded case
with failed, skipped or missing referenced results. All parameterized variants must
pass. The measure is passing referenced regressions, not proof that every branch or
browser interaction in each use case was exercised. The private professor workspace
remains visible as excluded and is not removed from the 44-label denominator.
