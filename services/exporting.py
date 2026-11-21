"""Authorized faculty report exports from one Word template."""

import os
import json
from hashlib import sha256
from dataclasses import asdict
from django.core.cache import caches
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from threading import Lock

from domain.objects import Role
from domain.rules import require_role
from .faculty_report import render_faculty_word
from .report_pdf import render_pdf_fallback
from .reports import ReportService


# One expensive renderer per process keeps the free instance's memory bounded.
_render_slot = Lock()


class ExportBusy(RuntimeError):
    """Another report is rendering and the caller should retry shortly."""

    def __init__(self) -> None:
        super().__init__("يجري تجهيز تقرير آخر. يرجى المحاولة مرة أخرى بعد قليل.")


class ReportConversionError(RuntimeError):
    """The faculty template could not be rendered to PDF."""


def render_faculty_pdf(word: bytes) -> bytes:
    """Convert the populated Word document using a private office profile."""
    with TemporaryDirectory(prefix="loms-report-") as directory:
        root = Path(directory)
        source = root / "course-report.docx"
        destination = source.with_suffix(".pdf")
        source.write_bytes(word)
        command = [
            os.getenv("LOMS_SOFFICE", "soffice"),
            f"-env:UserInstallation={(root / 'profile').as_uri()}",
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(root),
            str(source),
        ]
        try:
            subprocess.run(command, capture_output=True, check=True, timeout=45)
            pdf = destination.read_bytes()
        except (OSError, subprocess.SubprocessError) as exc:
            raise ReportConversionError(
                "تعذر إنشاء ملف PDF من قالب التقرير. يمكنك تنزيل نسخة Word."
            ) from exc
        if not pdf.startswith(b"%PDF-"):
            raise ReportConversionError(
                "تعذر إنشاء ملف PDF من قالب التقرير. يمكنك تنزيل نسخة Word."
            )
        return pdf


class ExportService(ReportService):
    """Enforce access before retrieving printable staff names or rendering."""

    def export(self, user_id: int, offering_id: int, format: str) -> bytes:
        """Export the completed faculty layout as editable Word or PDF."""
        data = self.report(user_id, offering_id)
        if format not in ("docx", "pdf", "xlsx"):
            raise ValueError("صيغة التصدير غير مدعومة")
        if format != "xlsx":
            require_role(
                data["actor"], Role.COORDINATOR, Role.HEAD, Role.REVIEWER, Role.ADMINISTRATOR
            )
        snapshot = data["snapshot"]
        staff = {snapshot.coordinator_id, *(group.instructor_id for group in snapshot.groups)}
        data["report_names"] = self.repository.identity.report_names(staff)
        # Content-derived revisions also invalidate after marks, links, targets,
        # narratives, student status, or printable staff names change.
        revision = json.dumps(
            {"snapshot": asdict(snapshot), "names": data["report_names"]},
            ensure_ascii=False,
            sort_keys=True,
            default=str,
        )
        key = "faculty-export-v2:" + format + ":" + sha256(revision.encode()).hexdigest()
        cache = caches["reports"]
        cached = cache.get(key)
        if cached is not None:
            return cached
        if not _render_slot.acquire(blocking=False):
            raise ExportBusy()
        try:
            # A previous rendering may have populated the cache since the first lookup.
            cached = cache.get(key)
            if cached is not None:
                return cached
            if format == "xlsx":
                from .faculty_template_export import render_template

                result = render_template(data)
            else:
                word_key = "faculty-export-v2:docx:" + sha256(revision.encode()).hexdigest()
                word = cache.get(word_key)
                if word is None:
                    word = render_faculty_word(data)
                    if len(word) <= 4 * 1024 * 1024:
                        cache.set(word_key, word, timeout=300)
                if format == "docx":
                    result = word
                else:
                    try:
                        result = render_faculty_pdf(word)
                    except ReportConversionError:
                        result = render_pdf_fallback(word)
            if len(result) <= 4 * 1024 * 1024:
                cache.set(key, result, timeout=300)
            return result
        finally:
            _render_slot.release()
