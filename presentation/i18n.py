"""Bilingual interface catalog; entered course content and Arabic exports stay unchanged."""

from pathlib import Path
import json

CATALOG = json.loads(
    (Path(__file__).with_name("catalogs") / "i18n.json").read_text(encoding="utf-8")
)

from django.utils.translation import get_language
from django.utils.functional import lazy


def ui_text(value: object) -> str:
    """Translate interface literals without translating stored user-entered content."""
    text = str(value)
    return CATALOG.get(text, text) if (get_language() or "ar").startswith("en") else text


label = lazy(ui_text, str)


def error_text(value: object) -> str:
    """Translate domain diagnostics in presentation, retaining the pure domain layer."""
    import re

    text = str(value)
    if not (get_language() or "ar").startswith("en"):
        return {en: ar for ar, en in CATALOG.items()}.get(text, text)
    translated = []
    for line in text.splitlines():
        if line in CATALOG:
            translated.append(CATALOG[line])
            continue
        line = re.sub(r"الشعبة (.*?):", r"Section \1:", line)
        line = re.sub(r"المخرج (.*?):", r"Outcome \1:", line)
        line = line.replace("؛ المخرج ", "; Outcome ")
        line = re.sub(r"درجات الطالب (.*?) غير مكتملة", r"Student \1: incomplete marks", line)
        line = re.sub(r"تقدير الطالب (.*?) مفقود", r"Student \1: missing grade", line)
        line = re.sub(r"السؤال (.*?) دون مخرج", r"Question \1 has no linked outcome", line)
        line = re.sub(r"السطر (.*?): ثلاثة حقول مطلوبة", r"Row \1: three fields are required", line)
        line = re.sub(
            r"السطر (.*?): طالب مكرر أو قيمة غير صالحة",
            r"Row \1: duplicate student or invalid value",
            line,
        )
        line = re.sub(
            r"رقم الطالب (.*?) مسجل باسم مختلف",
            r"Student \1 is registered with a different name",
            line,
        )
        line = re.sub(
            r"الطالب (.*?) مسجل في شعبة أخرى للمقرر",
            r"Student \1 is already enrolled in another section of this course",
            line,
        )
        # Exact diagnostic tails only: do not translate arbitrary names or report text.
        for ar in (
            "لا يوجد طالب مشمول",
            "لا يوجد سؤال مرتبط",
            "درجة قصوى غير صالحة",
            "درجات مفقودة",
            "لا توجد درجات محفوظة",
            "يجب إنشاء الاختبار النصفي والنهائي",
            "اختبار دون أسئلة",
            "لم تقدم بعد",
            "لا يوجد مستوى فعلي للمقرر",
            "تعليق القياس مفقود (أقل من المستهدف)",
        ):
            line = line.replace(ar, CATALOG[ar])
        translated.append(line)
    return "\n".join(translated)
