"""Desktop GUI Application for Incentive Bonus 2026 Calculator (Amata)."""

from __future__ import annotations

import copy
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Dict, List, Optional

import customtkinter as ctk

from calculator import (
    AMATA_COMPARISON,
    CATEGORIES,
    CATEGORY_LABELS,
    DEFAULT_PRESETS,
    KPI_WEIGHTS_2026,
    POSITION_LEVELS,
    BonusResult,
    DataStore,
    calculate_incentive_bonus,
    export_to_csv,
    export_to_excel,
    format_summary_text,
)

if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
else:
    APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "data"
FONT_FAMILY = "Tahoma"


class IncentiveBonusApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.title("โปรแกรมคำนวณ Bonus & Incentive 2026 (Amata)")
        self.geometry("1220x810")
        self.minsize(1080, 720)

        self.store = DataStore(DATA_DIR)
        self.presets: Dict[str, dict] = self.store.load_presets()
        self.employees: List[dict] = self.store.load_employees()
        self.current_result: Optional[BonusResult] = None
        self.editing_index: Optional[int] = None
        self._suppress_trace = False

        # Calculator Tab variables
        self.var_name = tk.StringVar(value="น.ส.ใจดี")
        self.var_dept = tk.StringVar(value="")
        self.var_salary = tk.StringVar(value="14000")
        self.var_position = tk.StringVar(value="Workers")
        self.var_grade = tk.StringVar(value="A")
        self.var_bonus_mult = tk.StringVar(value="3")
        self.var_inc_mult = tk.StringVar(value="2.5")
        self.var_allowance = tk.StringVar(value="6000")
        self.var_rates: Dict[str, tk.StringVar] = {
            cat: tk.StringVar(value="0.000") for cat in CATEGORIES
        }

        self.formula_labels: Dict[str, ctk.CTkLabel] = {}
        self.amount_labels: Dict[str, ctk.CTkLabel] = {}
        self.bar_widgets: Dict[str, ctk.CTkProgressBar] = {}
        self.bar_val_labels: Dict[str, ctk.CTkLabel] = {}

        # Preset editor variables
        self.preset_grade_var = tk.StringVar(value="A")
        self.preset_bonus_var = tk.StringVar(value="3")
        self.preset_inc_var = tk.StringVar(value="2.5")
        self.preset_lvl2_var = tk.StringVar(value="3000")
        self.preset_worker_var = tk.StringVar(value="6000")
        self.preset_rate_vars: Dict[str, tk.StringVar] = {
            cat: tk.StringVar(value="0.000") for cat in CATEGORIES
        }

        self._build_ui()
        self._bind_live_calculation()
        self.load_example(1)
        self._refresh_employee_table()
        self._load_preset_into_editor("A")

    # ------------------------------------------------------------------ UI Layout
    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_header()

        self.tabview = ctk.CTkTabview(self, corner_radius=12)
        self.tabview.grid(row=1, column=0, padx=16, pady=(4, 16), sticky="nsew")
        self.tabview._segmented_button.configure(font=(FONT_FAMILY, 13, "bold"))

        self.tab_calc = self.tabview.add("คำนวณโบนัส & Incentive")
        self.tab_list = self.tabview.add("รายชื่อพนักงาน")
        self.tab_kpi = self.tabview.add("ข้อมูล KPI & ตารางเกรด 2026")
        self.tab_presets = self.tabview.add("ตั้งค่าเกรดมาตรฐาน")

        self._build_calculator_tab()
        self._build_employee_list_tab()
        self._build_kpi_reference_tab()
        self._build_presets_tab()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, corner_radius=12, fg_color=("#1F4E78", "#162A3E"))
        header.grid(row=0, column=0, padx=16, pady=(14, 8), sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.grid(row=0, column=0, padx=18, pady=12, sticky="w")

        ctk.CTkLabel(
            title_box,
            text="โปรแกรมคำนวณ Bonus & Incentive 2026 (Amata)",
            font=(FONT_FAMILY, 20, "bold"),
            text_color="white",
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_box,
            text="สูตร Incentive: (ค่า Incentive - GRAD Incentive) × ฐานเงินเดือน | โบนัสประจำปี: GRAD Bonus × ฐานเงินเดือน + เงินเพิ่มตำแหน่ง",
            font=(FONT_FAMILY, 11),
            text_color="#D6E4F0",
        ).pack(anchor="w", pady=(2, 0))

        btn_box = ctk.CTkFrame(header, fg_color="transparent")
        btn_box.grid(row=0, column=1, padx=16, pady=12, sticky="e")

        ctk.CTkButton(
            btn_box,
            text="ตัวอย่าง 1 (เกรด A)",
            width=130,
            height=32,
            font=(FONT_FAMILY, 12, "bold"),
            fg_color="#2E8B57",
            hover_color="#246E45",
            command=lambda: self.load_example(1),
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            btn_box,
            text="ตัวอย่าง 2 (เกรด B)",
            width=130,
            height=32,
            font=(FONT_FAMILY, 12, "bold"),
            fg_color="#D97706",
            hover_color="#B45309",
            command=lambda: self.load_example(2),
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            btn_box,
            text="ล้างค่า",
            width=75,
            height=32,
            font=(FONT_FAMILY, 12),
            fg_color="#64748B",
            hover_color="#475569",
            command=self.reset_form,
        ).pack(side="left", padx=4)

        self.theme_switch = ctk.CTkSwitch(
            btn_box,
            text="โหมดมืด",
            font=(FONT_FAMILY, 11),
            text_color="white",
            command=self._toggle_theme,
        )
        self.theme_switch.pack(side="left", padx=(10, 0))

    # -------------------------------------------------------------- Tab 1: Calculator
    def _build_calculator_tab(self) -> None:
        self.tab_calc.grid_columnconfigure(0, weight=3)
        self.tab_calc.grid_columnconfigure(1, weight=2, minsize=410)
        self.tab_calc.grid_rowconfigure(1, weight=1)

        # Top-left: Employee Info Card
        info_card = ctk.CTkFrame(self.tab_calc, corner_radius=10)
        info_card.grid(row=0, column=0, padx=(8, 8), pady=(8, 8), sticky="ew")
        for col in range(4):
            info_card.grid_columnconfigure(col, weight=1)

        ctk.CTkLabel(
            info_card,
            text="ข้อมูลพนักงาน เกรดประเมิน และระดับตำแหน่ง",
            font=(FONT_FAMILY, 14, "bold"),
        ).grid(row=0, column=0, columnspan=4, padx=14, pady=(10, 6), sticky="w")

        # Row 1: Name, Dept, Position
        ctk.CTkLabel(info_card, text="ชื่อ-นามสกุล", font=(FONT_FAMILY, 12)).grid(
            row=1, column=0, columnspan=2, padx=14, pady=(2, 0), sticky="w"
        )
        ctk.CTkLabel(info_card, text="แผนก (ไม่บังคับ)", font=(FONT_FAMILY, 12)).grid(
            row=1, column=2, padx=10, pady=(2, 0), sticky="w"
        )
        ctk.CTkLabel(info_card, text="ระดับตำแหน่ง (เงินเพิ่ม)", font=(FONT_FAMILY, 12, "bold")).grid(
            row=1, column=3, padx=14, pady=(2, 0), sticky="w"
        )

        ctk.CTkEntry(
            info_card, textvariable=self.var_name, font=(FONT_FAMILY, 13), height=34
        ).grid(row=2, column=0, columnspan=2, padx=14, pady=(2, 8), sticky="ew")

        ctk.CTkEntry(
            info_card,
            textvariable=self.var_dept,
            placeholder_text="เช่น Production, QC",
            font=(FONT_FAMILY, 13),
            height=34,
        ).grid(row=2, column=2, padx=10, pady=(2, 8), sticky="ew")

        self.position_menu = ctk.CTkOptionMenu(
            info_card,
            variable=self.var_position,
            values=POSITION_LEVELS,
            font=(FONT_FAMILY, 12, "bold"),
            dropdown_font=(FONT_FAMILY, 12),
            height=34,
            command=lambda _v: self._on_grade_or_position_changed(),
        )
        self.position_menu.grid(row=2, column=3, padx=14, pady=(2, 8), sticky="ew")

        # Row 2: Salary, Grade, GRAD Bonus, GRAD Incentive, Allowance
        ctk.CTkLabel(info_card, text="ฐานเงินเดือน (บาท)", font=(FONT_FAMILY, 12, "bold")).grid(
            row=3, column=0, padx=14, pady=(2, 0), sticky="w"
        )
        ctk.CTkLabel(info_card, text="เกรดประเมิน (A-F)", font=(FONT_FAMILY, 12, "bold")).grid(
            row=3, column=1, padx=10, pady=(2, 0), sticky="w"
        )
        ctk.CTkLabel(info_card, text="GRAD Bonus / Incentive", font=(FONT_FAMILY, 12)).grid(
            row=3, column=2, padx=10, pady=(2, 0), sticky="w"
        )
        ctk.CTkLabel(info_card, text="เงินเพิ่มตำแหน่ง (บาท)", font=(FONT_FAMILY, 12)).grid(
            row=3, column=3, padx=14, pady=(2, 0), sticky="w"
        )

        ctk.CTkEntry(
            info_card, textvariable=self.var_salary, font=(FONT_FAMILY, 13, "bold"), height=34
        ).grid(row=4, column=0, padx=14, pady=(2, 12), sticky="ew")

        self.grade_menu = ctk.CTkOptionMenu(
            info_card,
            variable=self.var_grade,
            values=self._grade_options(),
            font=(FONT_FAMILY, 13, "bold"),
            dropdown_font=(FONT_FAMILY, 12),
            height=34,
            command=lambda _v: self._on_grade_or_position_changed(),
        )
        self.grade_menu.grid(row=4, column=1, padx=10, pady=(2, 12), sticky="ew")

        mult_box = ctk.CTkFrame(info_card, fg_color="transparent")
        mult_box.grid(row=4, column=2, padx=10, pady=(2, 12), sticky="ew")
        mult_box.grid_columnconfigure(0, weight=1)
        mult_box.grid_columnconfigure(1, weight=1)

        ctk.CTkEntry(
            mult_box,
            textvariable=self.var_bonus_mult,
            justify="center",
            font=(FONT_FAMILY, 13, "bold"),
            height=34,
        ).grid(row=0, column=0, padx=(0, 3), sticky="ew")

        ctk.CTkEntry(
            mult_box,
            textvariable=self.var_inc_mult,
            justify="center",
            font=(FONT_FAMILY, 13, "bold"),
            height=34,
        ).grid(row=0, column=1, padx=(3, 0), sticky="ew")

        ctk.CTkEntry(
            info_card,
            textvariable=self.var_allowance,
            justify="right",
            font=(FONT_FAMILY, 13, "bold"),
            height=34,
        ).grid(row=4, column=3, padx=14, pady=(2, 12), sticky="ew")

        # Bottom-left: 6-Category Rates Table
        table_card = ctk.CTkFrame(self.tab_calc, corner_radius=10)
        table_card.grid(row=1, column=0, padx=(8, 8), pady=(0, 8), sticky="nsew")
        table_card.grid_columnconfigure(0, weight=2)
        table_card.grid_columnconfigure(1, weight=1)
        table_card.grid_columnconfigure(2, weight=3)
        table_card.grid_columnconfigure(3, weight=2)

        ctk.CTkLabel(
            table_card,
            text="คำนวณค่า Incentive 6 หมวด: (ค่า Incentive - GRAD Incentive) × ฐานเงินเดือน",
            font=(FONT_FAMILY, 13, "bold"),
        ).grid(row=0, column=0, columnspan=4, padx=14, pady=(10, 6), sticky="w")

        headers = ["หมวดหมู่ KPI", "ค่า Incentive", "สูตรคำนวณ", "ยอดเงิน (บาท)"]
        for col_idx, text in enumerate(headers):
            anchor = "e" if col_idx == 3 else ("center" if col_idx == 1 else "w")
            ctk.CTkLabel(
                table_card,
                text=text,
                font=(FONT_FAMILY, 12, "bold"),
                text_color=("#1F4E78", "#93C5FD"),
            ).grid(row=1, column=col_idx, padx=12, pady=(4, 6), sticky="ew" if col_idx == 1 else anchor)

        for row_idx, cat in enumerate(CATEGORIES, start=2):
            ctk.CTkLabel(
                table_card,
                text=CATEGORY_LABELS[cat],
                font=(FONT_FAMILY, 12, "bold"),
            ).grid(row=row_idx, column=0, padx=12, pady=6, sticky="w")

            entry = ctk.CTkEntry(
                table_card,
                textvariable=self.var_rates[cat],
                width=95,
                height=32,
                justify="center",
                font=(FONT_FAMILY, 13, "bold"),
            )
            entry.grid(row=row_idx, column=1, padx=8, pady=6)

            f_lbl = ctk.CTkLabel(
                table_card,
                text="",
                font=(FONT_FAMILY, 11),
                text_color=("#475569", "#CBD5E1"),
            )
            f_lbl.grid(row=row_idx, column=2, padx=8, pady=6, sticky="w")
            self.formula_labels[cat] = f_lbl

            a_lbl = ctk.CTkLabel(
                table_card,
                text="0.00",
                font=(FONT_FAMILY, 13, "bold"),
                text_color=("#B91C1C", "#FCA5A5"),
            )
            a_lbl.grid(row=row_idx, column=3, padx=12, pady=6, sticky="e")
            self.amount_labels[cat] = a_lbl

        # Right Column: Summary Panel
        summary_card = ctk.CTkFrame(self.tab_calc, corner_radius=10)
        summary_card.grid(row=0, column=1, rowspan=2, padx=(4, 8), pady=8, sticky="nsew")
        summary_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            summary_card,
            text="สรุปยอดโบนัสและ Incentive",
            font=(FONT_FAMILY, 15, "bold"),
        ).grid(row=0, column=0, padx=16, pady=(14, 8), sticky="w")

        # Highlight Box: Incentive Bonus Total
        total_box = ctk.CTkFrame(
            summary_card,
            corner_radius=10,
            fg_color=("#FEF2F2", "#3B1D1D"),
            border_width=2,
            border_color=("#DC2626", "#EF4444"),
        )
        total_box.grid(row=1, column=0, padx=16, pady=(4, 10), sticky="ew")

        ctk.CTkLabel(
            total_box,
            text="Incentive Bonus Total",
            font=(FONT_FAMILY, 13, "bold"),
            text_color=("#991B1B", "#FCA5A5"),
        ).pack(pady=(8, 2))

        self.lbl_incentive_total = ctk.CTkLabel(
            total_box,
            text="0.00 บาท",
            font=(FONT_FAMILY, 26, "bold"),
            text_color=("#B91C1C", "#F87171"),
        )
        self.lbl_incentive_total.pack(pady=(0, 8))

        # Secondary totals: Annual Bonus + Position Allowance + Grand Total
        sec_box = ctk.CTkFrame(summary_card, corner_radius=8, fg_color=("#F1F5F9", "#1E293B"))
        sec_box.grid(row=2, column=0, padx=16, pady=(0, 10), sticky="ew")
        sec_box.grid_columnconfigure(0, weight=1)
        sec_box.grid_columnconfigure(1, weight=0)

        self.lbl_base_bonus_title = ctk.CTkLabel(
            sec_box, text="โบนัสประจำปี (3x):", font=(FONT_FAMILY, 12), anchor="w"
        )
        self.lbl_base_bonus_title.grid(row=0, column=0, padx=(12, 6), pady=(8, 3), sticky="ew")
        self.lbl_base_bonus = ctk.CTkLabel(
            sec_box, text="0.00 บาท", font=(FONT_FAMILY, 12, "bold"), anchor="e"
        )
        self.lbl_base_bonus.grid(row=0, column=1, padx=(6, 12), pady=(8, 3), sticky="e")

        self.lbl_allowance_title = ctk.CTkLabel(
            sec_box, text="เงินเพิ่ม (Workers):", font=(FONT_FAMILY, 12), anchor="w"
        )
        self.lbl_allowance_title.grid(row=1, column=0, padx=(12, 6), pady=3, sticky="ew")
        self.lbl_allowance_val = ctk.CTkLabel(
            sec_box, text="0.00 บาท", font=(FONT_FAMILY, 12, "bold"), anchor="e"
        )
        self.lbl_allowance_val.grid(row=1, column=1, padx=(6, 12), pady=3, sticky="e")

        ctk.CTkLabel(
            sec_box,
            text="รวมรับทั้งหมด:",
            font=(FONT_FAMILY, 13, "bold"),
            anchor="w",
        ).grid(row=2, column=0, padx=(12, 6), pady=(6, 10), sticky="ew")
        self.lbl_grand_total = ctk.CTkLabel(
            sec_box,
            text="0.00 บาท",
            font=(FONT_FAMILY, 15, "bold"),
            text_color=("#047857", "#34D399"),
            anchor="e",
        )
        self.lbl_grand_total.grid(row=2, column=1, padx=(6, 12), pady=(6, 10), sticky="e")

        # Visual Breakdown Bars
        bars_frame = ctk.CTkFrame(summary_card, fg_color="transparent")
        bars_frame.grid(row=3, column=0, padx=16, pady=(4, 10), sticky="ew")
        bars_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            bars_frame,
            text="สัดส่วน Incentive Bonus แยกตามหมวด",
            font=(FONT_FAMILY, 12, "bold"),
        ).grid(row=0, column=0, columnspan=3, pady=(0, 6), sticky="w")

        for idx, cat in enumerate(CATEGORIES, start=1):
            ctk.CTkLabel(bars_frame, text=cat, width=68, anchor="w", font=(FONT_FAMILY, 11, "bold")).grid(
                row=idx, column=0, pady=3, sticky="w"
            )
            bar = ctk.CTkProgressBar(bars_frame, height=11)
            bar.set(0)
            bar.grid(row=idx, column=1, padx=8, pady=3, sticky="ew")
            self.bar_widgets[cat] = bar

            val_lbl = ctk.CTkLabel(bars_frame, text="0%", width=46, anchor="e", font=(FONT_FAMILY, 11))
            val_lbl.grid(row=idx, column=2, pady=3, sticky="e")
            self.bar_val_labels[cat] = val_lbl

        # Status
        self.lbl_status = ctk.CTkLabel(
            summary_card,
            text="",
            font=(FONT_FAMILY, 11),
            text_color=("#0369A1", "#38BDF8"),
        )
        self.lbl_status.grid(row=4, column=0, padx=16, pady=(2, 4), sticky="w")

        # Action Buttons
        actions = ctk.CTkFrame(summary_card, fg_color="transparent")
        actions.grid(row=5, column=0, padx=16, pady=(4, 14), sticky="ew")
        actions.grid_columnconfigure(0, weight=1)
        actions.grid_columnconfigure(1, weight=1)

        self.btn_save = ctk.CTkButton(
            actions,
            text="บันทึกลงรายชื่อ",
            height=40,
            font=(FONT_FAMILY, 13, "bold"),
            fg_color="#1D4ED8",
            hover_color="#1E40AF",
            command=self.save_to_employee_list,
        )
        self.btn_save.grid(row=0, column=0, padx=(0, 6), sticky="ew")

        ctk.CTkButton(
            actions,
            text="คัดลอกสรุปข้อความ",
            height=40,
            font=(FONT_FAMILY, 13, "bold"),
            fg_color="#0F766E",
            hover_color="#115E59",
            command=self.copy_summary,
        ).grid(row=0, column=1, padx=(6, 0), sticky="ew")

    # ----------------------------------------------------------- Tab 2: Employee List
    def _build_employee_list_tab(self) -> None:
        self.tab_list.grid_columnconfigure(0, weight=1)
        self.tab_list.grid_rowconfigure(1, weight=1)

        top_bar = ctk.CTkFrame(self.tab_list, fg_color="transparent")
        top_bar.grid(row=0, column=0, padx=8, pady=(8, 6), sticky="ew")

        ctk.CTkLabel(
            top_bar,
            text="รายชื่อพนักงานที่บันทึกไว้",
            font=(FONT_FAMILY, 15, "bold"),
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            top_bar,
            text="ส่งออก Excel (.xlsx)",
            width=150,
            height=34,
            font=(FONT_FAMILY, 12, "bold"),
            fg_color="#15803D",
            hover_color="#166534",
            command=self.export_excel_dialog,
        ).pack(side="right", padx=4)

        ctk.CTkButton(
            top_bar,
            text="ส่งออก CSV (.csv)",
            width=135,
            height=34,
            font=(FONT_FAMILY, 12, "bold"),
            fg_color="#0369A1",
            hover_color="#075985",
            command=self.export_csv_dialog,
        ).pack(side="right", padx=4)

        ctk.CTkButton(
            top_bar,
            text="โหลดกลับมาแก้ไข",
            width=135,
            height=34,
            font=(FONT_FAMILY, 12),
            command=self.load_selected_employee,
        ).pack(side="right", padx=4)

        ctk.CTkButton(
            top_bar,
            text="ลบรายการที่เลือก",
            width=125,
            height=34,
            font=(FONT_FAMILY, 12),
            fg_color="#DC2626",
            hover_color="#B91C1C",
            command=self.delete_selected_employee,
        ).pack(side="right", padx=4)

        tree_frame = ctk.CTkFrame(self.tab_list, corner_radius=8)
        tree_frame.grid(row=1, column=0, padx=8, pady=4, sticky="nsew")
        tree_frame.grid_columnconfigure(0, weight=1)
        tree_frame.grid_rowconfigure(0, weight=1)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Bonus.Treeview",
            font=(FONT_FAMILY, 10),
            rowheight=28,
            background="#FFFFFF",
            fieldbackground="#FFFFFF",
        )
        style.configure(
            "Bonus.Treeview.Heading",
            font=(FONT_FAMILY, 10, "bold"),
            background="#1F4E78",
            foreground="white",
        )

        columns = (
            "no",
            "name",
            "pos",
            "salary",
            "grade",
            "pd",
            "qc",
            "fc",
            "dl",
            "turnover",
            "discount",
            "incentive",
            "bonus",
            "allow",
            "grand",
        )
        self.tree = ttk.Treeview(
            tree_frame, columns=columns, show="headings", style="Bonus.Treeview"
        )

        col_specs = [
            ("no", "#", 36, "center"),
            ("name", "ชื่อ-นามสกุล", 125, "w"),
            ("pos", "ตำแหน่ง", 82, "center"),
            ("salary", "เงินเดือน", 80, "e"),
            ("grade", "เกรด", 46, "center"),
            ("pd", "PD", 65, "e"),
            ("qc", "QC", 60, "e"),
            ("fc", "FC", 65, "e"),
            ("dl", "DL", 65, "e"),
            ("turnover", "Turnover", 68, "e"),
            ("discount", "Discount", 68, "e"),
            ("incentive", "Incentive รวม", 92, "e"),
            ("bonus", "โบนัสประจำปี", 92, "e"),
            ("allow", "เงินเพิ่ม", 72, "e"),
            ("grand", "รวมรับทั้งหมด", 98, "e"),
        ]
        for col_id, heading, width, anchor in col_specs:
            self.tree.heading(col_id, text=heading)
            self.tree.column(col_id, width=width, anchor=anchor)

        yscroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        xscroll = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew", padx=(6, 0), pady=(6, 0))
        yscroll.grid(row=0, column=1, sticky="ns", pady=(6, 0))
        xscroll.grid(row=1, column=0, sticky="ew", padx=(6, 0))

        self.tree.bind("<Double-1>", lambda _e: self.load_selected_employee())

        footer = ctk.CTkFrame(self.tab_list, corner_radius=8, fg_color=("#F1F5F9", "#1E293B"))
        footer.grid(row=2, column=0, padx=8, pady=(6, 8), sticky="ew")

        self.lbl_list_summary = ctk.CTkLabel(
            footer,
            text="จำนวนพนักงาน: 0 คน | รวม Incentive: 0.00 บาท | รวมรับทั้งหมด: 0.00 บาท",
            font=(FONT_FAMILY, 13, "bold"),
        )
        self.lbl_list_summary.pack(padx=14, pady=10, anchor="e")

    # ------------------------------------------------------- Tab 3: KPI & Grade Reference
    def _build_kpi_reference_tab(self) -> None:
        scroll = ctk.CTkScrollableFrame(self.tab_kpi, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=6, pady=6)
        scroll.grid_columnconfigure(0, weight=1)

        # Card 1: KPI Weights 2023-2026
        kpi_card = ctk.CTkFrame(scroll, corner_radius=10)
        kpi_card.grid(row=0, column=0, padx=6, pady=(4, 10), sticky="ew")
        for c in range(6):
            kpi_card.grid_columnconfigure(c, weight=3 if c == 0 else (2 if c == 5 else 1))

        ctk.CTkLabel(
            kpi_card,
            text="น้ำหนักตัวชี้วัด Incentives (2023 - 2026) และค่าเฉลี่ยปี 2026",
            font=(FONT_FAMILY, 14, "bold"),
        ).grid(row=0, column=0, columnspan=6, padx=14, pady=(10, 6), sticky="w")

        kpi_headers = ["Incentives", "2023", "2024", "2025", "2026", "Average (2026)"]
        for c, h in enumerate(kpi_headers):
            bg = "#B45309" if c == 4 else "#1F4E78"
            lbl = ctk.CTkLabel(
                kpi_card,
                text=h,
                font=(FONT_FAMILY, 12, "bold"),
                fg_color=bg,
                text_color="white",
                corner_radius=4,
                height=28,
            )
            lbl.grid(row=1, column=c, padx=3, pady=3, sticky="ew")

        for r_idx, row in enumerate(KPI_WEIGHTS_2026, start=2):
            for c_idx, val in enumerate(row):
                anchor = "w" if c_idx == 0 else "center"
                fg = ("#FEF3C7", "#78350F") if c_idx == 4 else "transparent"
                ctk.CTkLabel(
                    kpi_card,
                    text=val,
                    font=(FONT_FAMILY, 11, "bold" if c_idx in {4, 5} else "normal"),
                    anchor=anchor,
                    fg_color=fg,
                    corner_radius=4,
                    height=26,
                ).grid(row=r_idx, column=c_idx, padx=4, pady=2, sticky="ew")

        # Card 2: Amata Y2025 vs Y2026
        amata_card = ctk.CTkFrame(scroll, corner_radius=10)
        amata_card.grid(row=1, column=0, padx=6, pady=(0, 10), sticky="ew")
        for c in range(4):
            amata_card.grid_columnconfigure(c, weight=3 if c == 0 else 1)

        ctk.CTkLabel(
            amata_card,
            text="เปรียบเทียบผลงาน Amata: Y2025 (Oct.24 - Sep.25) vs Y2026 (Oct.25 - Sep.26)",
            font=(FONT_FAMILY, 14, "bold"),
        ).grid(row=0, column=0, columnspan=4, padx=14, pady=(10, 6), sticky="w")

        for c, h in enumerate(["Amata KPI", "Y2025", "Y2026", "Diff"]):
            ctk.CTkLabel(
                amata_card,
                text=h,
                font=(FONT_FAMILY, 12, "bold"),
                fg_color="#1F4E78",
                text_color="white",
                corner_radius=4,
                height=28,
            ).grid(row=1, column=c, padx=3, pady=3, sticky="ew")

        for r_idx, row in enumerate(AMATA_COMPARISON, start=2):
            for c_idx, val in enumerate(row):
                anchor = "w" if c_idx == 0 else "center"
                txt_col = ("#B91C1C", "#FCA5A5") if ("case" in val or "Month" in val) else None
                ctk.CTkLabel(
                    amata_card,
                    text=val,
                    font=(FONT_FAMILY, 11, "bold" if c_idx > 0 else "normal"),
                    anchor=anchor,
                    text_color=txt_col,
                    height=25,
                ).grid(row=r_idx, column=c_idx, padx=6, pady=2, sticky="ew")

        # Card 3: GRAD Bonus & GRAD Incentive Table
        grade_card = ctk.CTkFrame(scroll, corner_radius=10)
        grade_card.grid(row=2, column=0, padx=6, pady=(0, 10), sticky="ew")
        for c in range(7):
            grade_card.grid_columnconfigure(c, weight=2 if c == 0 else 1)

        ctk.CTkLabel(
            grade_card,
            text="ตารางเปรียบเทียบ GRAD Bonus, เงินเพิ่มตามตำแหน่ง และ GRAD Incentive",
            font=(FONT_FAMILY, 14, "bold"),
        ).grid(row=0, column=0, columnspan=7, padx=14, pady=(10, 6), sticky="w")

        grades = ["A", "B", "C", "D", "E", "F"]
        for c, h in enumerate(["รายการ"] + grades):
            ctk.CTkLabel(
                grade_card,
                text=h,
                font=(FONT_FAMILY, 12, "bold"),
                fg_color="#1F4E78",
                text_color="white",
                corner_radius=4,
                height=28,
            ).grid(row=1, column=c, padx=3, pady=3, sticky="ew")

        ref_rows = [
            ("GRAD Bonus (เท่า)", ["3", "2.5", "2", "1", "-", "-"]),
            ("Level 2 Up (เงินเพิ่ม)", ["+3,000", "+3,000", "+3,000", "+3,000", "+3,000", "-"]),
            ("Workers (เงินเพิ่ม)", ["+6,000", "+6,000", "+6,000", "+6,000", "+6,000", "-"]),
            ("GRAD Incentive (เท่า)", ["2.5", "2", "1", "0.5", "-", "-"]),
        ]
        for r_idx, (label, vals) in enumerate(ref_rows, start=2):
            ctk.CTkLabel(grade_card, text=label, font=(FONT_FAMILY, 11, "bold"), anchor="w").grid(
                row=r_idx, column=0, padx=8, pady=4, sticky="ew"
            )
            for c_idx, v in enumerate(vals, start=1):
                ctk.CTkLabel(grade_card, text=v, font=(FONT_FAMILY, 12, "bold" if r_idx in {2, 5} else "normal")).grid(
                    row=r_idx, column=c_idx, padx=4, pady=4
                )

    # ----------------------------------------------------------- Tab 4: Grade Presets
    def _build_presets_tab(self) -> None:
        self.tab_presets.grid_columnconfigure(0, weight=1)

        card = ctk.CTkFrame(self.tab_presets, corner_radius=10)
        card.grid(row=0, column=0, padx=24, pady=12, sticky="n")

        ctk.CTkLabel(
            card,
            text="ตั้งค่าเกรดมาตรฐาน (GRAD Bonus / GRAD Incentive / เงินเพิ่ม / ค่า 6 หมวด)",
            font=(FONT_FAMILY, 14, "bold"),
        ).grid(row=0, column=0, columnspan=4, padx=20, pady=(14, 10), sticky="w")

        ctk.CTkLabel(card, text="เลือกเกรด:", font=(FONT_FAMILY, 12, "bold")).grid(
            row=1, column=0, padx=16, pady=6, sticky="w"
        )
        self.preset_selector = ctk.CTkOptionMenu(
            card,
            variable=self.preset_grade_var,
            values=list(self.presets.keys()),
            width=130,
            font=(FONT_FAMILY, 13, "bold"),
            command=self._load_preset_into_editor,
        )
        self.preset_selector.grid(row=1, column=1, padx=8, pady=6, sticky="w")

        ctk.CTkButton(
            card,
            text="+ เพิ่มเกรดใหม่",
            width=120,
            font=(FONT_FAMILY, 12),
            command=self._add_new_grade_dialog,
        ).grid(row=1, column=2, columnspan=2, padx=16, pady=6, sticky="e")

        # Multipliers & Allowances
        fields_row2 = [
            ("GRAD Bonus (เท่า):", self.preset_bonus_var, 0),
            ("GRAD Incentive (เท่า):", self.preset_inc_var, 2),
        ]
        for lbl_text, var, col in fields_row2:
            ctk.CTkLabel(card, text=lbl_text, font=(FONT_FAMILY, 12)).grid(
                row=2, column=col, padx=16, pady=6, sticky="w"
            )
            ctk.CTkEntry(card, textvariable=var, width=110, justify="center", font=(FONT_FAMILY, 13, "bold")).grid(
                row=2, column=col + 1, padx=8, pady=6, sticky="w"
            )

        fields_row3 = [
            ("Workers เงินเพิ่ม (บาท):", self.preset_worker_var, 0),
            ("Level 2 Up เงินเพิ่ม (บาท):", self.preset_lvl2_var, 2),
        ]
        for lbl_text, var, col in fields_row3:
            ctk.CTkLabel(card, text=lbl_text, font=(FONT_FAMILY, 12)).grid(
                row=3, column=col, padx=16, pady=6, sticky="w"
            )
            ctk.CTkEntry(card, textvariable=var, width=110, justify="center", font=(FONT_FAMILY, 13)).grid(
                row=3, column=col + 1, padx=8, pady=6, sticky="w"
            )

        # 6 category rates (2 columns x 3 rows)
        for idx, cat in enumerate(CATEGORIES):
            r = 4 + (idx // 2)
            c = (idx % 2) * 2
            ctk.CTkLabel(card, text=f"ค่า Incentive {cat}:", font=(FONT_FAMILY, 12)).grid(
                row=r, column=c, padx=16, pady=6, sticky="w"
            )
            ctk.CTkEntry(
                card,
                textvariable=self.preset_rate_vars[cat],
                width=110,
                justify="center",
                font=(FONT_FAMILY, 13),
            ).grid(row=r, column=c + 1, padx=8, pady=6, sticky="w")

        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.grid(row=8, column=0, columnspan=4, padx=20, pady=(14, 16), sticky="ew")

        ctk.CTkButton(
            btn_row,
            text="บันทึกค่าเกรดนี้",
            width=160,
            height=36,
            font=(FONT_FAMILY, 13, "bold"),
            fg_color="#1D4ED8",
            hover_color="#1E40AF",
            command=self._save_preset_from_editor,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_row,
            text="คืนค่าเริ่มต้น (ตามรูป Excel ทั้ง 4 ไฟล์)",
            width=250,
            height=36,
            font=(FONT_FAMILY, 12),
            fg_color="#64748B",
            hover_color="#475569",
            command=self._reset_default_presets,
        ).pack(side="left")

    # ------------------------------------------------------------------ Logic & Events
    def _grade_options(self) -> List[str]:
        return list(self.presets.keys()) + ["กำหนดเอง"]

    def _toggle_theme(self) -> None:
        mode = "dark" if self.theme_switch.get() == 1 else "light"
        ctk.set_appearance_mode(mode)

    def _bind_live_calculation(self) -> None:
        for var in [
            self.var_salary,
            self.var_bonus_mult,
            self.var_inc_mult,
            self.var_allowance,
            *self.var_rates.values(),
        ]:
            var.trace_add("write", lambda *_: self.recalculate())

    def _on_grade_or_position_changed(self) -> None:
        grade_key = self.var_grade.get()
        pos_key = self.var_position.get()

        if grade_key in self.presets:
            preset = self.presets[grade_key]
            allowances = preset.get("allowances", {})
            allowance = allowances.get(pos_key, 0.0)

            self._suppress_trace = True
            self.var_bonus_mult.set(f"{preset['bonus_multiplier']:g}")
            self.var_inc_mult.set(f"{preset['incentive_multiplier']:g}")
            self.var_allowance.set(f"{allowance:g}")
            for cat in CATEGORIES:
                self.var_rates[cat].set(f"{preset['rates'][cat]:.3f}")
            self._suppress_trace = False
            self.recalculate()

    def load_example(self, example_num: int) -> None:
        grade_key = "A" if example_num == 1 else "B"
        self.editing_index = None
        self.btn_save.configure(text="บันทึกลงรายชื่อ")

        self._suppress_trace = True
        self.var_name.set("น.ส.ใจดี")
        self.var_dept.set("")
        self.var_salary.set("14000")
        self.var_position.set("Workers")
        self.var_grade.set(grade_key if grade_key in self.presets else "กำหนดเอง")
        self._suppress_trace = False

        self._on_grade_or_position_changed()
        self.lbl_status.configure(
            text=f"โหลดตัวอย่าง {example_num}: น.ส.ใจดี เกรด {grade_key} (ฐานเงินเดือน 14,000)"
        )
        self.tabview.set("คำนวณโบนัส & Incentive")

    def reset_form(self) -> None:
        self.editing_index = None
        self.btn_save.configure(text="บันทึกลงรายชื่อ")
        self._suppress_trace = True
        self.var_name.set("")
        self.var_dept.set("")
        self.var_salary.set("0")
        self.var_position.set("Workers")
        self.var_grade.set("A" if "A" in self.presets else "กำหนดเอง")
        self._suppress_trace = False
        self._on_grade_or_position_changed()
        self.lbl_status.configure(text="ล้างข้อมูลฟอร์มแล้ว")

    @staticmethod
    def _parse_float(text: str, default: float = 0.0) -> float:
        cleaned = text.replace(",", "").strip()
        if not cleaned:
            return default
        try:
            return float(cleaned)
        except ValueError:
            return default

    def recalculate(self) -> None:
        if self._suppress_trace:
            return

        salary = self._parse_float(self.var_salary.get(), 0.0)
        bonus_mult = self._parse_float(self.var_bonus_mult.get(), 0.0)
        inc_mult = self._parse_float(self.var_inc_mult.get(), 0.0)
        allowance = self._parse_float(self.var_allowance.get(), 0.0)
        rates = {cat: self._parse_float(self.var_rates[cat].get(), inc_mult) for cat in CATEGORIES}

        result = calculate_incentive_bonus(
            salary=salary,
            bonus_multiplier=bonus_mult,
            incentive_multiplier=inc_mult,
            rates=rates,
            position_allowance=allowance,
            employee_name=self.var_name.get(),
            department=self.var_dept.get(),
            position_level=self.var_position.get(),
            grade=self.var_grade.get(),
        )
        self.current_result = result

        for cat in CATEGORIES:
            b = result.breakdowns[cat]
            self.formula_labels[cat].configure(
                text=f"({b.rate:.3f} - {b.incentive_grade_val:g}) × {salary:,.0f}"
            )
            self.amount_labels[cat].configure(text=f"{b.amount:,.2f}")

            ratio = (b.amount / result.incentive_total) if result.incentive_total > 0 else 0.0
            self.bar_widgets[cat].set(max(0.0, min(1.0, ratio)))
            self.bar_val_labels[cat].configure(text=f"{ratio * 100:.1f}%")

        self.lbl_incentive_total.configure(text=f"{result.incentive_total:,.2f} บาท")
        self.lbl_base_bonus_title.configure(
            text=f"โบนัสประจำปี ({result.bonus_multiplier:g}x):"
        )
        self.lbl_base_bonus.configure(text=f"{result.base_bonus:,.2f} บาท")
        self.lbl_allowance_title.configure(
            text=f"เงินเพิ่ม ({result.position_level}):"
        )
        self.lbl_allowance_val.configure(text=f"{result.position_allowance:,.2f} บาท")
        self.lbl_grand_total.configure(text=f"{result.grand_total:,.2f} บาท")

    def save_to_employee_list(self) -> None:
        self.recalculate()
        if not self.current_result:
            return
        if not self.current_result.employee_name:
            messagebox.showwarning("ข้อมูลไม่ครบ", "กรุณาระบุชื่อ-นามสกุลพนักงานก่อนบันทึก")
            return

        record = self.current_result.to_record()
        if self.editing_index is not None and 0 <= self.editing_index < len(self.employees):
            self.employees[self.editing_index] = record
            msg = f"อัปเดตข้อมูลของ {record['employee_name']} เรียบร้อย"
            self.editing_index = None
            self.btn_save.configure(text="บันทึกลงรายชื่อ")
        else:
            self.employees.append(record)
            msg = f"บันทึก {record['employee_name']} ลงรายชื่อเรียบร้อย"

        self.store.save_employees(self.employees)
        self._refresh_employee_table()
        self.lbl_status.configure(text=msg)

    def copy_summary(self) -> None:
        self.recalculate()
        if not self.current_result:
            return
        summary = format_summary_text(self.current_result)
        self.clipboard_clear()
        self.clipboard_append(summary)
        self.lbl_status.configure(text="คัดลอกข้อความสรุปไปยังคลิปบอร์ดแล้ว")

    # ----------------------------------------------------------- Employee List Actions
    def _refresh_employee_table(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

        total_incentive = 0.0
        total_grand = 0.0
        for idx, rec in enumerate(self.employees, start=1):
            amounts = rec.get("amounts", {})
            inc = float(rec.get("incentive_total", 0))
            base_b = float(rec.get("base_bonus", 0))
            allow = float(rec.get("position_allowance", 0))
            grand = float(rec.get("grand_total", base_b + allow + inc))
            total_incentive += inc
            total_grand += grand

            self.tree.insert(
                "",
                "end",
                iid=str(idx - 1),
                values=(
                    idx,
                    rec.get("employee_name", ""),
                    rec.get("position_level", "Workers"),
                    f"{float(rec.get('salary', 0)):,.0f}",
                    rec.get("grade", ""),
                    f"{float(amounts.get('PD', 0)):,.0f}",
                    f"{float(amounts.get('QC', 0)):,.0f}",
                    f"{float(amounts.get('FC', 0)):,.0f}",
                    f"{float(amounts.get('DL', 0)):,.0f}",
                    f"{float(amounts.get('Turnover', 0)):,.0f}",
                    f"{float(amounts.get('Discount', 0)):,.0f}",
                    f"{inc:,.2f}",
                    f"{base_b:,.2f}",
                    f"{allow:,.0f}",
                    f"{grand:,.2f}",
                ),
            )

        self.lbl_list_summary.configure(
            text=(
                f"จำนวนพนักงาน: {len(self.employees)} คน  |  "
                f"รวม Incentive Bonus: {total_incentive:,.2f} บาท  |  "
                f"รวมรับทั้งหมด: {total_grand:,.2f} บาท"
            )
        )

    def load_selected_employee(self) -> None:
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("เลือกรายการ", "กรุณาเลือกรายชื่อพนักงานที่ต้องการแก้ไข")
            return
        idx = int(selected[0])
        rec = self.employees[idx]
        self.editing_index = idx
        self.btn_save.configure(text="บันทึกการแก้ไข")

        self._suppress_trace = True
        self.var_name.set(rec.get("employee_name", ""))
        self.var_dept.set(rec.get("department", ""))
        self.var_salary.set(f"{float(rec.get('salary', 0)):g}")
        pos = rec.get("position_level", "Workers")
        self.var_position.set(pos if pos in POSITION_LEVELS else "Workers")
        grade = rec.get("grade", "กำหนดเอง")
        self.var_grade.set(grade if grade in self._grade_options() else "กำหนดเอง")
        self.var_bonus_mult.set(f"{float(rec.get('bonus_multiplier', 0)):g}")
        self.var_inc_mult.set(
            f"{float(rec.get('incentive_multiplier', rec.get('base_multiplier', 0))):g}"
        )
        self.var_allowance.set(f"{float(rec.get('position_allowance', 0)):g}")
        rates = rec.get("rates", {})
        for cat in CATEGORIES:
            self.var_rates[cat].set(f"{float(rates.get(cat, 0)):.3f}")
        self._suppress_trace = False

        self.tabview.set("คำนวณโบนัส & Incentive")
        self.lbl_status.configure(text=f"กำลังแก้ไขข้อมูลของ {rec.get('employee_name', '')}")
        self.recalculate()

    def delete_selected_employee(self) -> None:
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("เลือกรายการ", "กรุณาเลือกรายชื่อพนักงานที่ต้องการลบ")
            return
        indices = sorted([int(i) for i in selected], reverse=True)
        if not messagebox.askyesno(
            "ยืนยันการลบ", f"ต้องการลบข้อมูลที่เลือกจำนวน {len(indices)} รายการหรือไม่?"
        ):
            return
        for idx in indices:
            del self.employees[idx]
        self.store.save_employees(self.employees)
        self._refresh_employee_table()

    def export_excel_dialog(self) -> None:
        if not self.employees:
            messagebox.showinfo("ไม่มีข้อมูล", "ยังไม่มีรายชื่อพนักงานสำหรับส่งออก")
            return
        file_path = filedialog.asksaveasfilename(
            title="บันทึกไฟล์ Excel",
            defaultextension=".xlsx",
            initialfile="Bonus_Incentive_2026.xlsx",
            filetypes=[("Excel Workbook", "*.xlsx")],
        )
        if not file_path:
            return
        try:
            export_to_excel(self.employees, Path(file_path))
            messagebox.showinfo("ส่งออกสำเร็จ", f"บันทึกไฟล์ Excel เรียบร้อยแล้ว:\n{file_path}")
        except Exception as exc:
            messagebox.showerror("เกิดข้อผิดพลาด", f"ไม่สามารถส่งออก Excel ได้:\n{exc}")

    def export_csv_dialog(self) -> None:
        if not self.employees:
            messagebox.showinfo("ไม่มีข้อมูล", "ยังไม่มีรายชื่อพนักงานสำหรับส่งออก")
            return
        file_path = filedialog.asksaveasfilename(
            title="บันทึกไฟล์ CSV",
            defaultextension=".csv",
            initialfile="Bonus_Incentive_2026.csv",
            filetypes=[("CSV File", "*.csv")],
        )
        if not file_path:
            return
        try:
            export_to_csv(self.employees, Path(file_path))
            messagebox.showinfo("ส่งออกสำเร็จ", f"บันทึกไฟล์ CSV เรียบร้อยแล้ว:\n{file_path}")
        except Exception as exc:
            messagebox.showerror("เกิดข้อผิดพลาด", f"ไม่สามารถส่งออก CSV ได้:\n{exc}")

    # -------------------------------------------------------------- Presets Actions
    def _refresh_grade_menus(self) -> None:
        self.grade_menu.configure(values=self._grade_options())
        self.preset_selector.configure(values=list(self.presets.keys()))

    def _load_preset_into_editor(self, grade_key: str) -> None:
        if grade_key not in self.presets:
            return
        p = self.presets[grade_key]
        self.preset_grade_var.set(grade_key)
        self.preset_bonus_var.set(f"{p['bonus_multiplier']:g}")
        self.preset_inc_var.set(f"{p['incentive_multiplier']:g}")
        allowances = p.get("allowances", {})
        self.preset_worker_var.set(f"{allowances.get('Workers', 0):g}")
        self.preset_lvl2_var.set(f"{allowances.get('Level 2 Up', 0):g}")
        for cat in CATEGORIES:
            self.preset_rate_vars[cat].set(f"{p['rates'][cat]:.3f}")

    def _save_preset_from_editor(self) -> None:
        grade_key = self.preset_grade_var.get()
        b_mult = self._parse_float(self.preset_bonus_var.get(), 0.0)
        i_mult = self._parse_float(self.preset_inc_var.get(), 0.0)
        w_allow = self._parse_float(self.preset_worker_var.get(), 0.0)
        l2_allow = self._parse_float(self.preset_lvl2_var.get(), 0.0)
        rates = {cat: self._parse_float(self.preset_rate_vars[cat].get(), i_mult) for cat in CATEGORIES}

        self.presets[grade_key] = {
            "name": f"เกรด {grade_key}",
            "bonus_multiplier": b_mult,
            "incentive_multiplier": i_mult,
            "has_incentive": any(abs(v - i_mult) > 1e-6 for v in rates.values()),
            "allowances": {"Level 2 Up": l2_allow, "Workers": w_allow, "ไม่มีเงินเพิ่ม": 0.0},
            "rates": rates,
        }
        self.store.save_presets(self.presets)
        self._refresh_grade_menus()
        self._on_grade_or_position_changed()
        messagebox.showinfo("บันทึกสำเร็จ", f"บันทึกค่ามาตรฐานของเกรด {grade_key} เรียบร้อยแล้ว")

    def _add_new_grade_dialog(self) -> None:
        dialog = ctk.CTkInputDialog(
            text="ระบุชื่อเกรดใหม่ (เช่น S, A+):",
            title="เพิ่มเกรดใหม่",
        )
        grade_key = dialog.get_input()
        if not grade_key:
            return
        grade_key = grade_key.strip().upper()
        if not grade_key:
            return
        if grade_key not in self.presets:
            self.presets[grade_key] = {
                "name": f"เกรด {grade_key}",
                "bonus_multiplier": 3.5,
                "incentive_multiplier": 3.0,
                "has_incentive": True,
                "allowances": {"Level 2 Up": 3000.0, "Workers": 6000.0, "ไม่มีเงินเพิ่ม": 0.0},
                "rates": {cat: 3.000 for cat in CATEGORIES},
            }
            self.store.save_presets(self.presets)
            self._refresh_grade_menus()
        self._load_preset_into_editor(grade_key)

    def _reset_default_presets(self) -> None:
        if not messagebox.askyesno(
            "ยืนยัน", "ต้องการคืนค่ามาตรฐานของเกรด A-F กลับเป็นค่าตามรูป Excel หรือไม่?"
        ):
            return
        self.presets = copy.deepcopy(DEFAULT_PRESETS)
        self.store.save_presets(self.presets)
        self._refresh_grade_menus()
        self._load_preset_into_editor("A")
        self._on_grade_or_position_changed()


def main() -> None:
    app = IncentiveBonusApp()
    app.mainloop()


if __name__ == "__main__":
    main()
