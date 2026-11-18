# Verification record

96 tests passed on Python 3.12 and SQLite. Combined statement/branch coverage is 93%. See COVERAGE.txt for final measured coverage and PERFORMANCE.json for the 30-section/2,000-student timing results (see current measured query counts).

Django system checks and schema migration generation passed. Seven PlantUML sources have rendered PNG counterparts; class sources and API reference are generated from code.

The Arabic interface was inspected in the in-app Chromium browser. A representative two-page Word export was opened in Microsoft Word; both pages were inspected, including Latin grades, outcome table and DR6 sentence. Native Word inspection replaced the unavailable LibreOffice renderer. PDF Arabic shaping and embedded fonts were tested and representative pages visually inspected. Native Word font substitution may vary by workstation; the Amiri font and license are bundled.

Not certified: NFR3 real-instructor training; NFR5 monthly production availability; PostgreSQL concurrency and Docker execution; production network/browser response time. These remain deployment acceptance tasks, not passing test claims.

2026-11-02 update: live browser verified English/Arabic switching, authenticated navigation, subject section-row addition, and the expandable bilingual domain editor. The password change and all creation mutations were validated with isolated automated fixtures. The final hidden-field label cleanup passed all 12 amendment tests.
