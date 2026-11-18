"""Small explicit bilingual catalog exposed to Django templates."""
from django import template
from presentation.i18n import ui_text, error_text

register = template.Library()
register.simple_tag(ui_text, name="ui")
register.filter("ui_text", ui_text)
register.filter("error_text", error_text)
