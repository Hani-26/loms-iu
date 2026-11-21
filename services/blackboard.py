"""Column-mapped Blackboard exports using existing mark and grade commands."""

import csv
import json
from dataclasses import asdict
from decimal import Decimal
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZipFile
from openpyxl import load_workbook
from domain.calculation import GRADES
from domain.objects import MarkSpec, Role
from .marks_import import FILE_LIMIT, HEADERS, MarksImportService, inspect_marks


def read_export(filename: str, content: bytes) -> list[list[str]]:
    """Read CSV/TSV or the first XLSX worksheet while preserving textual IDs."""
    if not content or len(content) > FILE_LIMIT:
        raise ValueError("اختر ملفاً لا يتجاوز ٢ ميغابايت.")
    suffix = Path(filename).suffix.lower()
    try:
        if suffix in (".csv", ".tsv", ".txt"):
            encoding = "utf-16" if content.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
            text = content.decode(encoding)
            dialect = csv.Sniffer().sniff(text[:8192], delimiters=",\t;")
            raw = csv.reader(StringIO(text), dialect)
            rows = []
            for row in raw:
                if len(rows) >= 5001 or len(row) > 200:
                    raise ValueError("الملف يتجاوز ٥٠٠٠ طالب أو ٢٠٠ عمود.")
                rows.append(row)
        elif suffix == ".xlsx":
            with ZipFile(BytesIO(content)) as archive:
                if sum(item.file_size for item in archive.infolist()) > 20 * 1024 * 1024:
                    raise ValueError("ملف Excel كبير جداً.")
            workbook = load_workbook(BytesIO(content), read_only=True, data_only=False)
            try:
                rows = []
                for row in workbook.worksheets[0].iter_rows():
                    if len(rows) >= 5001 or len(row) > 200:
                        raise ValueError("الملف يتجاوز ٥٠٠٠ طالب أو ٢٠٠ عمود.")
                    if any(cell.data_type in {"f", "e"} for cell in row):
                        raise ValueError("احفظ القيم فقط وأزل الصيغ وأخطاء Excel قبل الاستيراد.")
                    rows.append([str(cell.value) if cell.value is not None else "" for cell in row])
            finally:
                workbook.close()
        else:
            raise ValueError("اختر CSV أو TSV أو XLSX.")
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("تعذر قراءة الملف. صدّره مجدداً من Blackboard.") from exc
    rows = [
        [str(value).strip() for value in row]
        for row in rows
        if any(str(value).strip() for value in row)
    ]
    if len(rows) < 2 or len(rows[0]) < 2:
        raise ValueError("يلزم صف عناوين وصف طالب واحد على الأقل.")
    width = len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("يجب أن يحتوي كل صف على عدد أعمدة العناوين نفسه.")
    return rows


def fingerprint(group) -> str:
    """Bind confirmation to the section marks, setup, roster and grades reviewed."""
    return sha256(json.dumps(asdict(group), sort_keys=True, default=str).encode()).hexdigest()


class BlackboardImportService(MarksImportService):
    """Preview question marks and explicit letter grades without estimating CLO marks."""

    def preview_columns(self, user_id, offering_id, section_id, rows, student_column, mapping):
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (_, snapshot):
            group = self.group(snapshot, section_id)
            targets = [value for value in mapping.values() if value]
            if not targets or len(set(targets)) != len(targets):
                raise ValueError("اختر أعمدة مختلفة لكل سؤال أو تقدير.")
            if (
                not 0 <= student_column < len(rows[0])
                or student_column in mapping
                and mapping[student_column]
            ):
                raise ValueError("اختر عمود رقم الطالب مستقلاً عن أعمدة الدرجات.")
            students = {student.number: student for student in group.learners}
            questions = {str(item.id) for item in group.items if not item.answer_key}
            if any(target != "grade" and target not in questions for target in targets):
                raise ValueError(
                    (
                        "اختر أسئلة الدرجة اليدوية في هذه الشعبة. أسئلة الاختيار المتعدد "
                        "تتطلب الإجابات من استيراد درجات الأسئلة."
                    )
                )
            mark_rows, grades, seen = [], [], set()
            for line, row in enumerate(rows[1:], 2):
                number = row[student_column]
                if number not in students or number in seen:
                    raise ValueError(f"الصف {line}: رقم الطالب {number} غير مسجل أو مكرر.")
                seen.add(number)
                student = students[number]
                for column, target in mapping.items():
                    if not target or not row[column]:
                        continue
                    value = row[column]
                    if target == "grade":
                        if value not in GRADES:
                            raise ValueError(f"الصف {line}: التقدير {value} غير صالح.")
                        if value != student.letter_grade or not student.grade_override:
                            grades.append(
                                {
                                    "enrollment": student.id,
                                    "student": number,
                                    "old": student.letter_grade,
                                    "value": value,
                                }
                            )
                    else:
                        mark_rows.append((number, target, value))
            marks = inspect_marks(group, [HEADERS, *mark_rows])
            return {"marks": marks, "grades": grades, "revision": fingerprint(group)}

    def confirm_columns(self, user_id, offering_id, section_id, preview):
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (
            actor,
            snapshot,
        ):
            group = self.group(snapshot, section_id)
            if fingerprint(group) != preview["revision"]:
                raise ValueError("تغيرت بيانات الشعبة بعد المعاينة. أعد المعاينة.")
            for change in preview["marks"]:
                self._save_mark(
                    actor,
                    offering_id,
                    MarkSpec(
                        change["enrollment"],
                        change["item"],
                        Decimal(change["value"]),
                        change["response"],
                    ),
                )
            if preview["marks"]:
                self.update_automatic_grades(actor, offering_id, section_id)
            if preview["grades"]:
                self.save_grades(
                    user_id,
                    offering_id,
                    section_id,
                    {row["enrollment"]: row["value"] for row in preview["grades"]},
                )
            if preview["marks"] or preview["grades"]:
                self.changed(offering_id, section_id)
