"""Readable Excel companion to the raw CSV files of one simulation."""

from __future__ import annotations

import csv
import math
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

REPORTS = (
    ("simulation_data", "Resumo anual", "Annual summary",
     "Área e contagem de células por estado e ano, com os indicadores da simulação.",
     "Area and cell counts by state and year, with simulation indicators."),
    ("trajectory", "Trajetória", "Trajectory",
     "Evolução anual dos estados e da superfície relativa.",
     "Annual evolution of states and relative surface."),
    ("sea_level_forcing", "Nível do mar", "Sea level",
     "Elevação acumulada desde o ano inicial e incremento de cada passo, em milímetros.",
     "Rise since the initial year and the increment applied at each step, in millimetres."),
    ("transition_by_land_cover_code", "Transições", "Transitions",
     "Cobertura original do raster cruzada com o estado ao final da simulação.",
     "Original raster land cover cross-tabulated with the final simulation state."),
    ("migration_by_source_class", "Origem da migração", "Migration sources",
     "Mangue migrado ativo e inundado ao final da simulação, por classe original.",
     "Active and flooded migrated mangrove at the end of the simulation, by source class."),
    ("resource_samples", "Desempenho", "Performance",
     "Amostras de tempo, memória, CPU e disco durante a execução.",
     "Time, memory, CPU, and disk samples recorded during execution."),
)

LABELS = {
    "calendar_year": ("Ano", "Year"),
    "year": ("Passo anual", "Annual step"),
    "model_step": ("Passo anual", "Annual step"),
    "valid_cells": ("Células válidas", "Valid cells"),
    "valid_cells_km2": ("Área válida (km²)", "Valid area (km²)"),
    "sea_level_change_mm": ("Nível do mar acumulado (mm)", "Cumulative sea level (mm)"),
    "sea_level_increment_mm": ("Incremento do nível do mar (mm)", "Sea-level increment (mm)"),
    "source_land_cover_code": ("Código original do raster", "Original raster code"),
    "source_land_cover_class_pt_br": ("Nome da classe (português)", "Class name (Portuguese)"),
    "source_land_cover_class_en": ("Nome da classe (inglês)", "Class name (English)"),
    "source_role": ("Função da classe original", "Source class role"),
    "source_custom_class": ("Classe personalizada", "Custom class"),
    "behavior_profile": ("Perfil de comportamento", "Behavior profile"),
    "destination_model_state": ("Estado final", "Final state"),
    "destination_model_code": ("Código do estado final", "Final state code"),
    "cells": ("Células", "Cells"),
    "area_km2": ("Área (km²)", "Area (km²)"),
    "active_migrated_mangrove_cells": ("Mangue migrado ativo (células)", "Active migrated mangrove (cells)"),
    "flooded_migrated_mangrove_cells": ("Mangue migrado inundado (células)", "Flooded migrated mangrove (cells)"),
    "total_cells_with_migrated_mangrove_origin": ("Total migrado (células)", "Total migrated (cells)"),
    "share_of_migrated_origin_cells_pct": ("Participação na migração (%)", "Share of migration (%)"),
    "elapsed_seconds": ("Tempo decorrido (s)", "Elapsed time (s)"),
    "rss_bytes": ("Memória do processo (bytes)", "Process memory (bytes)"),
    "system_memory_available_bytes": ("Memória disponível (bytes)", "Available memory (bytes)"),
    "system_memory_used_bytes": ("Memória em uso (bytes)", "Memory in use (bytes)"),
    "system_memory_percent": ("Memória em uso (%)", "Memory in use (%)"),
    "cpu_percent": ("Uso de CPU (%)", "CPU usage (%)"),
    "disk_free_bytes": ("Espaço livre em disco (bytes)", "Free disk space (bytes)"),
}
TEXT_COLUMNS = {
    "source_land_cover_class_pt_br", "source_land_cover_class_en", "source_role",
    "source_custom_class", "behavior_profile", "destination_model_state",
}
HEADER = PatternFill("solid", fgColor="174F48")


def _display_name(field: str, lang: int) -> str:
    if field in LABELS:
        return LABELS[field][lang]
    match = re.fullmatch(r"state_(\d+)_(.+)_(cells|km2)", field)
    if match:
        code, name, unit = match.groups()
        unit = "km²" if unit == "km2" else ("células" if lang == 0 else "cells")
        return f"{code} · {name.replace('_', ' ').capitalize()} ({unit})"
    return field.replace("_km2", " (km²)").replace("_", " ").capitalize()


def _value(raw: str, field: str) -> str | int | float | None:
    if raw == "":
        return None
    if field in TEXT_COLUMNS:
        return raw
    if re.fullmatch(r"[+-]?\d+", raw):
        number = int(raw)
        return number if abs(number) < 10**15 else raw
    try:
        number = float(raw)
    except ValueError:
        return raw
    return number if math.isfinite(number) else raw


def _write_sheet(book: Workbook, path: Path, name: str, description: str, lang: int, index: int) -> None:
    sheet = book.create_sheet(name)
    sheet.sheet_view.showGridLines = False
    sheet.sheet_properties.tabColor = "218478"
    sheet["A1"] = name
    sheet["A1"].font = Font(name="Calibri", size=16, bold=True, color="174F48")
    sheet["A2"] = description
    sheet["A2"].font = Font(name="Calibri", size=10, italic=True, color="52635F")
    sheet.row_dimensions[1].height = 25
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream)
        fields = next(rows, [])
        if not fields:
            return
        headers = []
        for field in fields:
            label = _display_name(field, lang)
            headers.append(label if label not in headers else f"{label} [{field}]")
        sheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(fields))
        sheet["A2"].alignment = Alignment(wrap_text=True, vertical="center")
        sheet.row_dimensions[2].height = 30
        sheet.append([])  # row 3 separates the description from the table
        sheet.append(headers)
        for cell in sheet[4]:
            cell.fill = HEADER
            cell.font = Font(name="Calibri", color="FFFFFF", bold=True)
            cell.alignment = Alignment(wrap_text=True, vertical="center")
        sheet.row_dimensions[4].height = 38
        widths = [min(37, max(15, len(label) + 4)) for label in headers]
        for row_number, row in enumerate(rows, start=5):
            if row_number > 1_048_576:
                raise ValueError(f"{path.name} exceeds the Excel row limit. The complete CSV remains available.")
            for column, (raw, field) in enumerate(zip(row, fields), start=1):
                value = _value(raw, field)
                if value is None:
                    continue
                cell = sheet.cell(row_number, column, value)
                if isinstance(value, str):
                    cell.data_type = "s"
                    cell.alignment = Alignment(wrap_text=True, vertical="center")
                    widths[column - 1] = min(42, max(widths[column - 1], len(value) + 3))
                    if len(value) > 36:
                        sheet.row_dimensions[row_number].height = max(
                            sheet.row_dimensions[row_number].height or 16,
                            min(72, 15 * (1 + len(value) // 36)),
                        )
                elif isinstance(value, int):
                    cell.number_format = "0" if "year" in field or "code" in field or field == "model_step" else "#,##0"
                else:
                    cell.number_format = "#,##0.00##"
        for column, width in enumerate(widths, start=1):
            sheet.column_dimensions[get_column_letter(column)].width = width
        sheet.freeze_panes = "B5"
        if sheet.max_row > 4:
            table = Table(displayName=f"Report{index}", ref=f"A4:{get_column_letter(len(fields))}{sheet.max_row}")
            table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium4", showRowStripes=True)
            sheet.add_table(table)


def export_results_workbook(run_dir: Path, language_code: str = "en") -> Path:
    """Build the workbook atomically so an incomplete file is never opened."""
    lang = 0 if language_code == "pt-BR" else 1
    book = Workbook()
    index = book.active
    index.title = ("Guia", "Guide")[lang]
    index.sheet_view.showGridLines = False
    index.column_dimensions["A"].width = 27
    index.column_dimensions["B"].width = 77
    index["A1"] = ("Resultados da simulação", "Simulation results")[lang]
    index["A1"].font = Font(name="Calibri", size=17, bold=True, color="174F48")
    index.row_dimensions[1].height = 28
    index.append(("Planilha", "Conteúdo") if lang == 0 else ("Worksheet", "Contents"))
    for cell in index[2]:
        cell.fill = HEADER
        cell.font = Font(name="Calibri", color="FFFFFF", bold=True)
    for number, (stem, pt, en, about_pt, about_en) in enumerate(REPORTS, start=1):
        csv_path = run_dir / (stem + ".csv")
        if not csv_path.is_file():
            continue
        name, description = (pt, about_pt) if lang == 0 else (en, about_en)
        _write_sheet(book, csv_path, name, description, lang, number)
        index.append((name, description))
        link, details = index[index.max_row]
        link.hyperlink = f"#'{name}'!A1"
        link.style = "Hyperlink"
        details.alignment = Alignment(wrap_text=True, vertical="center")
        index.row_dimensions[index.max_row].height = 32
    output = run_dir / "simulation_results.xlsx"
    with NamedTemporaryFile(prefix=".results-", suffix=".xlsx", dir=run_dir, delete=False) as item:
        temporary = Path(item.name)
    try:
        book.save(temporary)
        temporary.replace(output)
    finally:
        book.close()
        temporary.unlink(missing_ok=True)
    return output
