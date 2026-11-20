"""Assemble the faculty workbook from native, dynamically sized worksheets."""

from copy import deepcopy
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.workbook.properties import CalcProperties

from .faculty_template_overview import OverviewLayout, write_overview
from .faculty_template_section import SectionLayout, build_section


def render_template(data: dict) -> bytes:
    """Export the native faculty design with dynamic question/student ranges."""
    template = load_workbook(Path(__file__).parent / "templates" / "faculty.xlsx")
    source = template["Sec 1"]
    images = [(image._data(), deepcopy(image.anchor)) for image in source._images]
    workbook = Workbook()
    workbook.loaded_theme = template.loaded_theme
    overview = workbook.active
    overview.title = "Average for All"
    overview.sheet_view.rightToLeft = True
    overview.sheet_view.showGridLines = False
    overview.sheet_view.topLeftCell = "A1"
    overview.sheet_view.zoomScale = 62
    snapshot = data["snapshot"]
    sections = [
        build_section(
            SectionLayout(
                workbook.create_sheet(f"Sec {index}"),
                source,
                snapshot,
                group,
                data.get("report_names", {}),
                images,
            )
        )
        for index, group in enumerate(snapshot.groups, 1)
    ]
    write_overview(OverviewLayout(overview, template["Average for All"], snapshot, sections))
    workbook.active = 1 if sections else 0
    workbook.calculation = CalcProperties(calcId=0, fullCalcOnLoad=True, forceFullCalc=True)
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()
