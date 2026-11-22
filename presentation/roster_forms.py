"""Subject staffing and roster forms for the requested course setup workflow."""

from django import forms
from hijridate import Gregorian, ummalqura
from .form_base import ArabicForm


class RosterForm(ArabicForm):
    """NFR10 strict uploaded roster file."""

    file = forms.FileField(
        label="قائمة الطلاب CSV أو XLS أو XLSX",
        widget=forms.FileInput(attrs={"accept": ".csv,.xls,.xlsx,.tsv,.txt"}),
    )


class SubjectForm(ArabicForm):
    """Offering identity and coordinator for the requested subject creation screen."""

    course_code = forms.CharField(label="اسم المادة / رمز المقرر", max_length=50)
    hijri_year = forms.TypedChoiceField(
        label="العام الهجري",
        coerce=int,
        choices=[
            ("", "اختر السنة"),
            *(
                (year, str(year))
                for year in range(
                    Gregorian(1970, 1, 1).to_hijri().year, ummalqura.HIJRI_RANGE[1][0] + 1
                )
            ),
        ],
    )
    semester = forms.TypedChoiceField(
        label="الفصل", coerce=int, choices=[("", "اختر الفصل"), (1, "1"), (2, "2"), (3, "3")]
    )
    coordinator = forms.ChoiceField(label="منسق المقرر")

    def __init__(self, *args: object, coordinators: list = (), **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        self.fields["coordinator"].choices = [(u["username"], u["username"]) for u in coordinators]


class SectionAssignmentForm(ArabicForm):
    """One explicit department-selected section assignment."""

    number = forms.CharField(label="رقم الشعبة", max_length=30)
    instructor = forms.ChoiceField(label="مدرس الشعبة")

    def __init__(self, *args: object, instructors: list = (), **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        self.fields["instructor"].choices = [(u["username"], u["username"]) for u in instructors]


SectionFormSet = forms.formset_factory(
    SectionAssignmentForm,
    extra=0,
    min_num=1,
    validate_min=True,
    can_delete=True,
    max_num=1000,
    validate_max=True,
)


class StudentForm(ArabicForm):
    """Manual roster entry preserves student IDs as text."""

    number = forms.CharField(label="الرقم الجامعي", max_length=40)
    name = forms.CharField(label="اسم الطالب", max_length=200)
    status = forms.ChoiceField(
        label="حالة الطالب",
        initial="active",
        choices=[
            ("active", "منتظم"),
            ("withdrawn", "منسحب"),
            ("denied", "محروم"),
            ("incomplete", "غير مكتمل"),
            ("continuing", "مستمر"),
        ],
    )


class StudentStatusForm(ArabicForm):
    """Change one enrollment status while retaining its marks."""

    status = forms.ChoiceField(
        label="حالة الطالب",
        choices=[
            ("active", "منتظم"),
            ("withdrawn", "منسحب"),
            ("denied", "محروم"),
            ("incomplete", "غير مكتمل"),
            ("continuing", "مستمر"),
        ],
    )
    revision = forms.CharField(widget=forms.HiddenInput)
