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

from brmangue_lua.model_states import CLASS_BEHAVIOR_STYLES
from brmangue_studio.localization import translate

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
MEASURES = {
    "mangrove": ("Mangue original ativo", "Active original mangrove"),
    "migration_suitable": ("Área apta para migração", "Area suitable for migration"),
    "water": ("Água", "Water"),
    "anthropized": ("Área antropizada", "Anthropized area"),
    "blocked": ("Área bloqueada", "Blocked area"),
    "bare": ("Solo descoberto", "Bare soil"),
    "flooded_bare": ("Solo descoberto inundado", "Flooded bare soil"),
    "flooded_anthropized": ("Área antropizada inundada", "Flooded anthropized area"),
    "flooded_blocked": ("Área bloqueada inundada", "Flooded blocked area"),
    "migrated_mangrove": ("Mangue migrado ativo", "Active migrated mangrove"),
    "flooded_mangrove": ("Mangue inundado (série histórica)", "Flooded mangrove (legacy series)"),
    "flooded_original_mangrove": ("Mangue original inundado", "Flooded original mangrove"),
    "flooded_migrated_mangrove": ("Mangue migrado inundado", "Flooded migrated mangrove"),
    "flooded_migration_suitable": ("Área apta para migração inundada", "Flooded area suitable for migration"),
    "mangrove_extent": ("Extensão de mangue ativo", "Active mangrove extent"),
    "annual_gain": ("Ganho bruto anual de mangue", "Annual gross mangrove gain"),
    "annual_loss": ("Perda bruta anual de mangue", "Annual gross mangrove loss"),
    "annual_net_change": ("Variação líquida anual de mangue", "Annual net mangrove change"),
}
LABELS.update({
    "min_elevation": ("Elevação relativa mínima (m)", "Minimum relative elevation (m)"),
    "max_elevation": ("Elevação relativa máxima (m)", "Maximum relative elevation (m)"),
    "step_elapsed_seconds": ("Tempo do passo (s)", "Step duration (s)"),
    "step_rss_bytes": ("Memória do processo no passo (bytes)", "Step process memory (bytes)"),
    "step_cells_per_second": ("Velocidade do passo (células/s)", "Step throughput (cells/s)"),
    "cell_area_km2": ("Área por célula (km²)", "Area per cell (km²)"),
})
STATE_NAMES = {
    name.casefold().replace(" ", "_"): name
    for name in (
        "Anthropized area", "Flooded Anthropized area", "Blocked area",
        "Flooded Blocked area", "Mangrove", "Flooded mangrove",
        "Suitable for migration", "Flooded Suitable for migration", "Water",
        "Migrated mangrove", "Flooded migrated mangrove", "Bare soil",
        "Flooded Bare soil", "Natural vegetation", "Flooded Natural vegetation",
    )
}
TEXT_COLUMNS = {
    "source_land_cover_class_pt_br", "source_land_cover_class_en", "source_role",
    "source_custom_class", "behavior_profile", "destination_model_state",
}
HEADER = PatternFill("solid", fgColor="174F48")


def _display_name(field: str, lang: int, state_names: dict[str, str]) -> str:
    if field in LABELS:
        return LABELS[field][lang]
    cells = ("células", "cells")[lang]
    measure = field.removesuffix("_km2")
    if measure in MEASURES:
        unit = "km²" if measure != field else cells
        return f"{MEASURES[measure][lang]} ({unit})"
    match = re.fullmatch(r"(flooded_)?class_(\d+)", field)
    if match:
        flooded, code = match.groups()
        if flooded:
            return (f"Classe {code} inundada ({cells})", f"Flooded class {code} ({cells})")[lang]
        return (f"Classe {code} ({cells})", f"Class {code} ({cells})")[lang]
    match = re.fullmatch(r"state_(\d+)_(.+)_(cells|km2)", field)
    if match:
        code, name, unit = match.groups()
        unit = "km²" if unit == "km2" else cells
        state = state_names.get(code) or STATE_NAMES.get(name)
        if state is None:
            state = name.replace("_", " ").capitalize()
        state = _state_label(state, lang)
        return f"{code} · {state} ({unit})"
    return field.replace("_km2", " (km²)").replace("_", " ").capitalize()


def _state_label(name: str, lang: int) -> str:
    if lang == 1:
        return name
    localized = translate(name, "pt-BR")
    if localized != name:
        return localized
    if name.startswith("Flooded "):
        return f"Área inundada: {name.removeprefix('Flooded ')}"
    if re.fullmatch(r"Class \d+", name):
        return name.replace("Class ", "Classe ", 1)
    return name


def _value(raw: str, field: str, lang: int) -> str | int | float | None:
    if raw == "":
        return None
    if field == "behavior_profile":
        return _state_label(CLASS_BEHAVIOR_STYLES.get(raw, (raw, ""))[0], lang)
    if field == "destination_model_state":
        return _state_label(raw, lang)
    if field == "source_role":
        if lang == 0 and raw.startswith("Custom class: "):
            return f"Classe personalizada: {raw.removeprefix('Custom class: ')}"
        return _state_label(raw, lang)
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


def _write_sheet(book: Workbook, path: Path, name: str, description: str, lang: int, index: int, state_names: dict[str, str]) -> None:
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
            label = _display_name(field, lang, state_names)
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
                value = _value(raw, field, lang)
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
            dimension = sheet.column_dimensions[get_column_letter(column)]
            dimension.width = width
            alternate_name = ("source_land_cover_class_en", "source_land_cover_class_pt_br")[lang]
            dimension.hidden = fields[column - 1] == alternate_name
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
    state_names = {}
    transitions = run_dir / "transition_by_land_cover_code.csv"
    if transitions.is_file():
        with transitions.open(encoding="utf-8-sig", newline="") as stream:
            state_names = {
                row["destination_model_code"]: row["destination_model_state"]
                for row in csv.DictReader(stream)
            }
    for number, (stem, pt, en, about_pt, about_en) in enumerate(REPORTS, start=1):
        csv_path = run_dir / (stem + ".csv")
        if not csv_path.is_file():
            continue
        name, description = (pt, about_pt) if lang == 0 else (en, about_en)
        _write_sheet(book, csv_path, name, description, lang, number, state_names)
        index.append((name, description))
        link, details = index[index.max_row]
        link.hyperlink = f"#'{name}'!A1"
        link.style = "Hyperlink"
        details.alignment = Alignment(wrap_text=True, vertical="center")
        index.row_dimensions[index.max_row].height = 32
    index.append((
        ("Legenda original", "Source legend")[lang],
        (
            "A coluna com o nome no outro idioma fica oculta. Os nomes fornecidos na legenda são preservados.",
            "The other language's class-name column is hidden. Names supplied in the source legend are preserved.",
        )[lang],
    ))
    index.cell(index.max_row, 2).alignment = Alignment(wrap_text=True, vertical="center")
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
