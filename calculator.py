"""Core calculation logic, presets, KPI data, persistence, and export for Incentive Bonus 2026."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List

CATEGORIES = ["PD", "QC", "FC", "DL", "Turnover", "Discount"]

CATEGORY_LABELS = {
    "PD": "PD (Productivity - 40%)",
    "QC": "QC (Quality - 10%)",
    "FC": "FC (Factory Cost - 15%)",
    "DL": "DL (Delivery - 15%)",
    "Turnover": "Turnover (10%)",
    "Discount": "Discount (10%)",
}

POSITION_LEVELS = ["Workers", "Level 2 Up", "ไม่มีเงินเพิ่ม"]

# Exact data from S__107282436.jpg, S__107282438.jpg, and S__107282435_0.jpg
DEFAULT_PRESETS: Dict[str, dict] = {
    "A": {
        "name": "เกรด A",
        "bonus_multiplier": 3.0,
        "incentive_multiplier": 2.5,
        "has_incentive": True,
        "allowances": {"Level 2 Up": 3000.0, "Workers": 6000.0, "ไม่มีเงินเพิ่ม": 0.0},
        "rates": {
            "PD": 3.200,
            "QC": 2.550,
            "FC": 2.725,
            "DL": 2.725,
            "Turnover": 2.650,
            "Discount": 2.650,
        },
    },
    "B": {
        "name": "เกรด B",
        "bonus_multiplier": 2.5,
        "incentive_multiplier": 2.0,
        "has_incentive": True,
        "allowances": {"Level 2 Up": 3000.0, "Workers": 6000.0, "ไม่มีเงินเพิ่ม": 0.0},
        "rates": {
            "PD": 2.560,
            "QC": 2.040,
            "FC": 2.180,
            "DL": 2.180,
            "Turnover": 2.120,
            "Discount": 2.120,
        },
    },
    "C": {
        "name": "เกรด C",
        "bonus_multiplier": 2.0,
        "incentive_multiplier": 1.0,
        "has_incentive": True,
        "allowances": {"Level 2 Up": 3000.0, "Workers": 6000.0, "ไม่มีเงินเพิ่ม": 0.0},
        "rates": {
            "PD": 1.920,
            "QC": 1.530,
            "FC": 1.635,
            "DL": 1.635,
            "Turnover": 1.590,
            "Discount": 1.590,
        },
    },
    "D": {
        "name": "เกรด D",
        "bonus_multiplier": 1.0,
        "incentive_multiplier": 0.5,
        "has_incentive": False,
        "allowances": {"Level 2 Up": 3000.0, "Workers": 6000.0, "ไม่มีเงินเพิ่ม": 0.0},
        "rates": {cat: 0.500 for cat in CATEGORIES},
    },
    "E": {
        "name": "เกรด E",
        "bonus_multiplier": 0.0,
        "incentive_multiplier": 0.0,
        "has_incentive": False,
        "allowances": {"Level 2 Up": 3000.0, "Workers": 6000.0, "ไม่มีเงินเพิ่ม": 0.0},
        "rates": {cat: 0.000 for cat in CATEGORIES},
    },
    "F": {
        "name": "เกรด F",
        "bonus_multiplier": 0.0,
        "incentive_multiplier": 0.0,
        "has_incentive": False,
        "allowances": {"Level 2 Up": 0.0, "Workers": 0.0, "ไม่มีเงินเพิ่ม": 0.0},
        "rates": {cat: 0.000 for cat in CATEGORIES},
    },
}

# Exact KPI & Amata performance data from S__107282437.jpg
KPI_WEIGHTS_2026 = [
    ("Profit and Loss", "60%", "40%", "-", "-", "-"),
    ("Quality (Customer claim)", "20%", "20%", "20%", "10%", "0 Case"),
    ("Productivity", "20%", "40%", "40%", "40%", "527 Baht/man/min"),
    ("Factory running cost ≤ 1,500,000/Month", "-", "-", "20%", "15%", "1,084,181 Baht/Month"),
    ("Delivery on time/Month 100%", "-", "-", "20%", "15%", "100% Month"),
    ("Control employee turnover to ≤ 5%", "-", "-", "-", "10%", "0.39% Month"),
    ("Discount on purchasing spare parts ≥ 3%", "-", "-", "-", "10%", "4.59% Month"),
]

AMATA_COMPARISON = [
    ("1. Yearly Productivity data", "411 Baht/man/min", "527 Baht/man/min", "+28.22%"),
    ("2. Yearly Quality data", "4 case", "0 case", "-4 case"),
    ("3. Factory Running Cost < 1,500,000 Baht/Month", "12 Month", "12 Month", "-"),
    ("4. Delivery on time/Month 100%", "12 Month", "12 Month", "-"),
    ("5. Control employee turnover to ≤ 5%/Month", "-", "12 Month", "-"),
    ("6. Discount on purchasing spare parts ≥ 3%/Month", "-", "12 Month", "-"),
]


@dataclass
class CategoryBreakdown:
    category: str
    rate: float
    incentive_grade_val: float
    diff: float
    amount: float


@dataclass
class BonusResult:
    employee_name: str
    department: str
    position_level: str
    salary: float
    grade: str
    bonus_multiplier: float
    incentive_multiplier: float
    position_allowance: float
    rates: Dict[str, float]
    breakdowns: Dict[str, CategoryBreakdown] = field(default_factory=dict)
    incentive_total: float = 0.0
    base_bonus: float = 0.0
    bonus_with_allowance: float = 0.0
    grand_total: float = 0.0
    updated_at: str = ""

    def to_record(self) -> dict:
        return {
            "employee_name": self.employee_name,
            "department": self.department,
            "position_level": self.position_level,
            "salary": self.salary,
            "grade": self.grade,
            "bonus_multiplier": self.bonus_multiplier,
            "incentive_multiplier": self.incentive_multiplier,
            "position_allowance": self.position_allowance,
            "rates": dict(self.rates),
            "amounts": {cat: self.breakdowns[cat].amount for cat in CATEGORIES},
            "incentive_total": self.incentive_total,
            "base_bonus": self.base_bonus,
            "bonus_with_allowance": self.bonus_with_allowance,
            "grand_total": self.grand_total,
            "updated_at": self.updated_at,
        }


def calculate_incentive_bonus(
    salary: float,
    bonus_multiplier: float,
    incentive_multiplier: float,
    rates: Dict[str, float],
    position_allowance: float = 0.0,
    employee_name: str = "",
    department: str = "",
    position_level: str = "Workers",
    grade: str = "A",
) -> BonusResult:
    """Calculate Bonus and Incentive using the exact formulas from 11.Bonus Incentive 2026:
    - Each Incentive category: (rate - GRAD Incentive) * salary
    - Incentive Bonus Total: sum of all 6 categories
    - Annual Bonus (GRAD Bonus): bonus_multiplier * salary
    - Position Allowance: +6,000 (Workers) or +3,000 (Level 2 Up) for grades A-E; 0 for F
    - Grand Total: Annual Bonus + Position Allowance + Incentive Bonus Total
    """
    breakdowns: Dict[str, CategoryBreakdown] = {}
    incentive_total = 0.0

    for cat in CATEGORIES:
        rate = float(rates.get(cat, incentive_multiplier))
        diff = round(rate - incentive_multiplier, 6)
        amount = round(diff * salary, 2)
        breakdowns[cat] = CategoryBreakdown(
            category=cat,
            rate=rate,
            incentive_grade_val=incentive_multiplier,
            diff=diff,
            amount=amount,
        )
        incentive_total += amount

    incentive_total = round(incentive_total, 2)
    base_bonus = round(bonus_multiplier * salary, 2)
    allowance = round(float(position_allowance), 2)
    bonus_with_allowance = round(base_bonus + allowance, 2)
    grand_total = round(bonus_with_allowance + incentive_total, 2)

    return BonusResult(
        employee_name=employee_name.strip(),
        department=department.strip(),
        position_level=position_level,
        salary=round(float(salary), 2),
        grade=grade,
        bonus_multiplier=float(bonus_multiplier),
        incentive_multiplier=float(incentive_multiplier),
        position_allowance=allowance,
        rates={cat: float(rates.get(cat, incentive_multiplier)) for cat in CATEGORIES},
        breakdowns=breakdowns,
        incentive_total=incentive_total,
        base_bonus=base_bonus,
        bonus_with_allowance=bonus_with_allowance,
        grand_total=grand_total,
        updated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )


def format_summary_text(result: BonusResult) -> str:
    """Format a readable Thai summary matching the Excel presentation layout."""
    lines = [
        f"ชื่อพนักงาน: {result.employee_name or '-'} | ตำแหน่ง: {result.position_level}",
    ]
    if result.department:
        lines.append(f"แผนก: {result.department}")

    lines.extend(
        [
            f"ฐานเงินเดือน: {result.salary:,.2f} บาท | เกรดประเมิน: {result.grade}",
            f"GRAD Bonus: {result.bonus_multiplier:g} เท่า | GRAD Incentive: {result.incentive_multiplier:g} เท่า | เงินเพิ่ม: +{result.position_allowance:,.0f} บาท",
            "-" * 54,
        ]
    )
    for cat in CATEGORIES:
        b = result.breakdowns[cat]
        lines.append(
            f"{cat:<10} = ({b.rate:.3f} - {b.incentive_grade_val:g}) x {result.salary:,.0f} = {b.amount:,.2f} บาท"
        )
    lines.extend(
        [
            "-" * 54,
            f"Incentive Bonus Total              : {result.incentive_total:,.2f} บาท",
            f"โบนัสประจำปี ({result.bonus_multiplier:g}x เงินเดือน)      : {result.base_bonus:,.2f} บาท",
            f"เงินเพิ่มตามตำแหน่ง ({result.position_level}) : {result.position_allowance:,.2f} บาท",
            f"รวมรับทั้งหมด                       : {result.grand_total:,.2f} บาท",
        ]
    )
    return "\n".join(lines)


class DataStore:
    """Simple JSON persistence for presets and employee bonus records."""

    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.presets_path = self.data_dir / "presets_v2.json"
        self.employees_path = self.data_dir / "employees.json"

    def load_presets(self) -> Dict[str, dict]:
        if self.presets_path.exists():
            try:
                data = json.loads(self.presets_path.read_text(encoding="utf-8"))
                if isinstance(data, dict) and data:
                    return data
            except (json.JSONDecodeError, OSError):
                pass
        return json.loads(json.dumps(DEFAULT_PRESETS))

    def save_presets(self, presets: Dict[str, dict]) -> None:
        self.presets_path.write_text(
            json.dumps(presets, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def load_employees(self) -> List[dict]:
        if self.employees_path.exists():
            try:
                data = json.loads(self.employees_path.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    return data
            except (json.JSONDecodeError, OSError):
                pass
        return []

    def save_employees(self, employees: List[dict]) -> None:
        self.employees_path.write_text(
            json.dumps(employees, ensure_ascii=False, indent=2), encoding="utf-8"
        )


def export_to_csv(records: List[dict], file_path: Path) -> None:
    """Export employee bonus records to UTF-8 BOM CSV (Excel-friendly Thai text)."""
    headers = [
        "ลำดับ",
        "ชื่อ-นามสกุล",
        "แผนก",
        "ตำแหน่ง",
        "ฐานเงินเดือน",
        "เกรด",
        "GRAD Bonus",
        "GRAD Incentive",
        *CATEGORIES,
        "Incentive Bonus Total",
        "โบนัสประจำปี",
        "เงินเพิ่มตำแหน่ง",
        "รวมรับทั้งหมด",
        "วันที่บันทึก",
    ]
    with file_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for idx, rec in enumerate(records, start=1):
            amounts = rec.get("amounts", {})
            writer.writerow(
                [
                    idx,
                    rec.get("employee_name", ""),
                    rec.get("department", ""),
                    rec.get("position_level", "Workers"),
                    rec.get("salary", 0),
                    rec.get("grade", ""),
                    rec.get("bonus_multiplier", 0),
                    rec.get("incentive_multiplier", rec.get("base_multiplier", 0)),
                    *[amounts.get(cat, 0) for cat in CATEGORIES],
                    rec.get("incentive_total", 0),
                    rec.get("base_bonus", 0),
                    rec.get("position_allowance", 0),
                    rec.get("grand_total", 0),
                    rec.get("updated_at", ""),
                ]
            )


def export_to_excel(records: List[dict], file_path: Path) -> None:
    """Export employee bonus records to a formatted Excel (.xlsx) workbook."""
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Incentive Bonus 2026"

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(name="Tahoma", size=11, bold=True, color="FFFFFF")
    body_font = Font(name="Tahoma", size=10)
    total_font = Font(name="Tahoma", size=11, bold=True, color="9C0006")
    total_fill = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
    thin_side = Side(style="thin", color="D9D9D9")
    border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    headers = [
        "ลำดับ",
        "ชื่อ-นามสกุล",
        "แผนก",
        "ตำแหน่ง",
        "ฐานเงินเดือน",
        "เกรด",
        "GRAD Bonus",
        "GRAD Incentive",
        *CATEGORIES,
        "Incentive Bonus Total",
        "โบนัสประจำปี",
        "เงินเพิ่มตำแหน่ง",
        "รวมรับทั้งหมด",
        "วันที่บันทึก",
    ]

    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border
    ws.row_dimensions[1].height = 26

    money_cols = {5, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18}
    center_cols = {1, 4, 6, 7, 8}
    for idx, rec in enumerate(records, start=1):
        amounts = rec.get("amounts", {})
        row_values = [
            idx,
            rec.get("employee_name", ""),
            rec.get("department", ""),
            rec.get("position_level", "Workers"),
            rec.get("salary", 0),
            rec.get("grade", ""),
            rec.get("bonus_multiplier", 0),
            rec.get("incentive_multiplier", rec.get("base_multiplier", 0)),
            *[amounts.get(cat, 0) for cat in CATEGORIES],
            rec.get("incentive_total", 0),
            rec.get("base_bonus", 0),
            rec.get("position_allowance", 0),
            rec.get("grand_total", 0),
            rec.get("updated_at", ""),
        ]
        ws.append(row_values)
        row_num = idx + 1
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_num, column=col_idx)
            cell.font = body_font
            cell.border = border
            if col_idx in money_cols:
                cell.number_format = "#,##0.00"
                cell.alignment = Alignment(horizontal="right")
            elif col_idx in center_cols:
                cell.alignment = Alignment(horizontal="center")

    if records:
        total_row = len(records) + 2
        ws.cell(row=total_row, column=2, value="รวมทั้งหมด (Grand Total)")
        for col_idx in money_cols:
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            cell = ws.cell(
                row=total_row,
                column=col_idx,
                value=f"=SUM({col_letter}2:{col_letter}{total_row - 1})",
            )
            cell.number_format = "#,##0.00"
            cell.alignment = Alignment(horizontal="right")
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=total_row, column=col_idx)
            cell.font = total_font
            cell.fill = total_fill
            cell.border = border

    col_widths = [8, 22, 16, 13, 14, 9, 13, 15, 12, 12, 12, 12, 12, 12, 20, 15, 15, 16, 20]
    for col_idx, width in enumerate(col_widths, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = width

    wb.save(file_path)
