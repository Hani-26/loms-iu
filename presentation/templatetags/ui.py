"""Small explicit bilingual catalog exposed to Django templates."""
from django import template
from presentation.i18n import ui_text, error_text

register = template.Library()
register.simple_tag(ui_text, name="ui")
register.filter("ui_text", ui_text)
register.filter("error_text", error_text)


@register.filter
def account_role(value):
    """Display a staff role in the current language."""
    from presentation.account_i18n import account_text
    return account_text(value.replace("_", " ").title())

@register.filter
def audit_label(value):
    """Translate stored audit field names without rewriting audit records."""
    labels = {"enrollment": "الطالب", "question": "السؤال", "section": "الشعبة", "outcome": "المخرج",
              "offering": "المقرر", "report": "التقرير", "value": "الدرجة", "letter_grade": "التقدير",
              "grade_override": "تعديل التقدير يدوياً", "target": "المستهدف", "links": "ربط الأسئلة",
              "coordinator_id": "منسق المقرر", "instructor_id": "مدرس الشعبة", "state": "الحالة", "status": "حالة الطالب"}
    return ui_text(labels[value]) if value in labels else value
