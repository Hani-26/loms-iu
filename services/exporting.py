"""Authorized faculty report exports from one Word template."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from domain.objects import Role
from domain.rules import require_role
from .faculty_report import render_faculty_word
from .report_pdf import render_pdf_fallback
from .reports import ReportService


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
            os.getenv("LOMS_SOFFICE", "soffice"), f"-env:UserInstallation={(root / 'profile').as_uri()}",
            "--headless", "--convert-to", "pdf", "--outdir", str(root), str(source),
        ]
        try:
            subprocess.run(command, capture_output=True, check=True, timeout=45)
            pdf = destination.read_bytes()
        except (OSError, subprocess.SubprocessError) as exc:
            raise ReportConversionError("تعذر إنشاء ملف PDF من قالب التقرير. يمكنك تنزيل نسخة Word.") from exc
        if not pdf.startswith(b"%PDF-"):
            raise ReportConversionError("تعذر إنشاء ملف PDF من قالب التقرير. يمكنك تنزيل نسخة Word.")
        return pdf


class ExportService(ReportService):
    """Enforce access before retrieving printable staff names or rendering."""

    def export(self, user_id: int, offering_id: int, format: str) -> bytes:
        """Export the completed faculty layout as editable Word or PDF."""
        data = self.report(user_id, offering_id)
        if format not in ("docx", "pdf", "xlsx"):
            raise ValueError("صيغة التصدير غير مدعومة")
        if format == "xlsx":
            from .faculty_template_export import render_template
            snapshot = data["snapshot"]
            data["report_names"] = self.repository.report_names({g.instructor_id for g in snapshot.groups})
            return render_template(data)
        require_role(data["actor"], Role.COORDINATOR, Role.HEAD, Role.REVIEWER, Role.ADMINISTRATOR)
        snapshot = data["snapshot"]
        staff = {snapshot.coordinator_id, *(group.instructor_id for group in snapshot.groups)}
        data["report_names"] = self.repository.report_names(staff)
        word = render_faculty_word(data)
        if format == "docx":
            return word
        try:
            return render_faculty_pdf(word)
        except ReportConversionError:
            return render_pdf_fallback(word)
