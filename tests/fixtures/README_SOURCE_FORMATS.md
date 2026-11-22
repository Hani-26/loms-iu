# Source-format regression fixtures

`university_roster_anonymized.xls` preserves the supplied BIFF workbook structure,
metadata/header positions and enrollment-status distribution. All student IDs,
names, email values and telephone values in its roster were replaced with
synthetic, equal-length strings. It is never a roster for production import.
The original source file was left untouched.

Blackboard fixtures are generated in tests with synthetic identities, the actual
Arabic header layout, UTF-16 BOM and tab separators. Tests cover leading zeroes,
blank non-student records, missing/unknown IDs, source maxima, atomic confirmation
and status preservation. Actual-file acceptance results contain counts only and
were produced against a disposable pytest database.

`pre_refactor_translations.json` stores the original message pairs. The previous
hash fixture still verifies this snapshot. New UI messages are permitted, while
changing or deleting any baseline pair fails the regression check.
