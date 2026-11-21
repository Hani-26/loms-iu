"""Populate the faculty report cover using its original labeled slots."""

from lxml import etree
from .word_xml import W, cells, set_text

COVER_SLOTS = {
    "title": (0, 0, 3),
    "code": (0, 1, 2),
    "department": (1, 0, 2),
    "program": (1, 1, 2),
    "year": (4, 0, 2),
    "semester": (4, 1, 2),
    "instructors": (5, 0, 2),
    "coordinator": (5, 1, 2),
    "sections": (6, 1, 1),
    "started": (7, 0, 3),
    "finished": (8, 0, 3),
    "date": (9, 0, 2),
}


def cover_values(data: dict) -> dict:
    """Use course data for known fields and leave unsupported fields blank."""
    snapshot = data["snapshot"]
    names = data["report_names"]
    date = snapshot.hijri_date
    if date:
        year, month, day = date.split("-")
        date = f"{int(day)}-{int(month)}-{year}ه"
    return {
        "title": snapshot.narratives.get("course_title", ""),
        "department": snapshot.narratives.get("academic_department", ""),
        "program": snapshot.narratives.get("academic_program", ""),
        "code": snapshot.course_code,
        "year": f"{snapshot.hijri_year}ه",
        "semester": {1: "الأول", 2: "الثاني", 3: "الثالث"}.get(
            snapshot.semester, str(snapshot.semester)
        ),
        # Preserve section order while displaying a multi-section instructor only once.
        "instructors": "، ".join(dict.fromkeys(names[g.instructor_id] for g in snapshot.groups)),
        "coordinator": names[snapshot.coordinator_id],
        "sections": len(snapshot.groups),
        "started": data["started"],
        "finished": data["finished"],
        "date": date,
    }


def populate_cover(table: etree._Element, data: dict) -> None:
    """Fill labeled cover slots, preserving the template's default delivery location."""
    rows = table.findall(W + "tr")
    for key, value in cover_values(data).items():
        row, column, index = COVER_SLOTS[key]
        set_text(cells(rows[row])[column], str(value), index)
    location = data["snapshot"].narratives.get("delivery_location", "")
    if location:
        set_text(cells(rows[6])[0], location, 2)
