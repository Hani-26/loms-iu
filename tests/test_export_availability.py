"""Report rendering cannot monopolize normal requests or pile up expensive jobs."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event
import runpy

import pytest
from django.core.cache import caches
from django.db import connections

from services import exporting


def test_production_server_reserves_request_threads():
    configuration = runpy.run_path("config/gunicorn.py")
    assert configuration["workers"] == 1
    assert configuration["worker_class"] == "gthread"
    assert configuration["threads"] >= 4
    assert "--config config/gunicorn.py" in open("Dockerfile", encoding="utf-8").read()


@pytest.mark.django_db(transaction=True)
def test_active_export_allows_pages_and_cached_downloads_but_bounds_rendering(
    course, client, monkeypatch
):
    caches["reports"].clear()
    actor = course["users"]["coordinator"].pk
    offering = course["offering"].pk
    service = exporting.ExportService()
    word = service.export(actor, offering, "docx")
    started, release = Event(), Event()

    def slow_pdf(content):
        assert content == word
        started.set()
        assert release.wait(10), "PDF test was not released"
        return b"%PDF-concurrency-test"

    def render():
        try:
            return exporting.ExportService().export(actor, offering, "pdf")
        finally:
            connections.close_all()

    monkeypatch.setattr(exporting, "render_faculty_pdf", slow_pdf)
    client.force_login(course["users"]["coordinator"])
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(render)
        try:
            assert started.wait(5)
            assert client.get("/healthz/").status_code == 200
            assert client.get(f"/courses/{offering}/").status_code == 200
            assert service.export(actor, offering, "docx") == word
            client.cookies["django_language"] = "en"
            busy = client.get(f"/courses/{offering}/export/xlsx/")
            assert busy.status_code == 429
            assert busy["Retry-After"] == "3"
            assert b"Another report is being prepared" in busy.content
            client.force_login(course["users"]["instructor"])
            assert client.get(f"/courses/{offering}/export/pdf/").status_code == 403
        finally:
            release.set()
        assert future.result(timeout=5) == b"%PDF-concurrency-test"
    # The denied request did not cache a failure or leave the rendering slot occupied.
    assert service.export(actor, offering, "xlsx").startswith(b"PK")


def test_failed_renderer_releases_capacity_for_next_export(course, monkeypatch):
    caches["reports"].clear()
    service = exporting.ExportService()
    args = (course["users"]["coordinator"].pk, course["offering"].pk, "docx")
    original = exporting.render_faculty_word

    def fail(data):
        raise RuntimeError("simulated rendering error")

    monkeypatch.setattr(exporting, "render_faculty_word", fail)
    with pytest.raises(RuntimeError, match="simulated rendering error"):
        service.export(*args)
    monkeypatch.setattr(exporting, "render_faculty_word", original)
    assert service.export(*args).startswith(b"PK")
