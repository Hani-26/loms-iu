# Faculty workbook regression baseline

`faculty_package_hashes.json` was captured from the unmodified renderer at commit
99c45ce5b02263a812285fee364cdded6fc16e9d, using openpyxl 3.1.5 and the committed
faculty.xlsx template, before extracting its rendering blocks. Input cases are in
tests/test_faculty_package.py.

The hashes cover each uncompressed workbook ZIP member (including drawings, logos,
charts, formulas, styles, relationships and print settings), except docProps/core.xml,
which carries volatile document timestamps. ZIP container timestamps are also irrelevant.

Do not regenerate these baselines simply to make a refactor pass. An intentional export
change requires review of the changed workbook parts and the corresponding semantic tests.
These are equivalence checks against the faculty export already accepted, not independent
proof of formula correctness or Excel recalculation.

`translation_catalog_hashes.json` records final dictionary contents from commit
4ebe9e3 before moving translations to JSON. The 496 interface and 51 account pairs
include all ordered update blocks and override semantics. Hashing uses UTF-8 JSON
with sorted keys and ensure_ascii=False. Do not refresh these fingerprints merely
to make an unintended translation change pass.

`fallback_pdf_hashes.json` was captured from the unmodified fallback PDF table
renderer at b453f1a before changing its control flow. Cases use the course fixture
and a long Arabic narrative; ReportLab invariant mode removes volatile timestamps
and document IDs. Each baseline was rendered twice to confirm determinism. The
comparison covers complete PDF bytes using the pinned ReportLab version and committed
Amiri font. Do not refresh the hashes to conceal an unintended layout change.
