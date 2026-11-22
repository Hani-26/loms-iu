"""Recognize the supplied university and Blackboard roster headers explicitly."""

STATUS_LABELS = {
    "منتظم": "active",
    "منسحب": "withdrawn",
    "محروم": "denied",
    "غير مكتمل": "incomplete",
    "مستمر": "continuing",
}
ID_HEADERS = ("معرف الطالب", "Student ID")
FIRST_HEADERS = ("الاسم الأول", "First Name")
LAST_HEADERS = ("اسم العائلة", "Last Name")


def header_column(headers: list[str], choices: tuple[str, ...]) -> int:
    """Find one unambiguous column without guessing from names or row positions."""
    matches = [i for i, value in enumerate(headers) if value in choices]
    if len(matches) != 1:
        raise ValueError("تعذر تحديد أعمدة أرقام الطلاب وأسمائهم. راجع عناوين الملف.")
    return matches[0]


def university_roster(
    rows: list[list[str]], current_statuses: dict[str, str] | None = None
) -> list[list[str]]:
    """Locate the university's roster below its course metadata and map status labels."""
    if tuple(rows[0]) == ("number", "name", "status"):
        return rows[1:]
    for index, headers in enumerate(rows[:30]):
        if {"رقم الطالب", "اسم الطالب", "الحالة"}.issubset(headers):
            columns = university_columns(headers)
            return [university_student(row, columns) for row in rows[index + 1 :]]
    return blackboard_roster(rows, current_statuses)


def university_columns(headers: list[str]) -> tuple[int, int, int]:
    """Resolve the three university fields, ignoring contact columns entirely."""
    return tuple(header_column(headers, (name,)) for name in ("رقم الطالب", "اسم الطالب", "الحالة"))


def university_student(row: list[str], columns: tuple[int, int, int]) -> list[str]:
    """Map an explicitly supplied status while retaining unknown values for validation."""
    number, name, status = (row[column] for column in columns)
    return [number, name, STATUS_LABELS.get(status, status)]


def blackboard_roster(
    rows: list[list[str]], current_statuses: dict[str, str] | None = None
) -> list[list[str]]:
    """Combine first/last names, retaining textual IDs and defaulting new students to active."""
    headers = rows[0]
    number = header_column(headers, ID_HEADERS)
    first = header_column(headers, FIRST_HEADERS)
    last = header_column(headers, LAST_HEADERS)
    statuses = current_statuses or {}
    return [
        [
            row[number],
            " ".join((row[first] + " " + row[last]).split()),
            statuses.get(row[number], "active"),
        ]
        for row in rows[1:]
        if row[number] or has_grade_cells(headers, row)
    ]


def has_grade_cells(headers: list[str], row: list[str]) -> bool:
    """A missing ID is ignorable only for an identifiable export row without any scores."""
    return any(
        value and ("|" in title or "Total Points" in title or "إجمالي النقاط" in title)
        for title, value in zip(headers, row)
    )


def is_blackboard(headers: list[str]) -> bool:
    """Recognize the Blackboard identity columns, in either supported UI language."""
    return all(
        set(headers).intersection(choices) for choices in (ID_HEADERS, FIRST_HEADERS, LAST_HEADERS)
    )
