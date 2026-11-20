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
