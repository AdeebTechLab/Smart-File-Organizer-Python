
import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
from datetime import datetime
import shutil
import textwrap

from core.organizer import FileOrganizer
from core.duplicate_handler import DuplicateHandler
from core.undo_manager import UndoManager
from database.history import HistoryDatabase
from ui.my_computer_window import MyComputerWindow

try:
    from config import FILE_CATEGORIES
except ImportError:
    from config import FILE_CATEGORIES


# ==================== THEME ====================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BG = "#071827"
SIDEBAR = "#0B2032"
PANEL = "#10283B"
PANEL_LIGHT = "#16354B"
WHITE = "#F3F7FB"
MUTED = "#91A8B9"

BLUE = "#2696D6"
GREEN = "#20B879"
ORANGE = "#E5A443"
RED = "#E05252"
PURPLE = "#9564D8"
TEAL = "#25B8B0"
NEON = "#22D3EE"
NEON_HOVER = "#164E63"
NEON_ACTIVE = "#164E75"
SIDEBAR_BUTTON = "#142B45"

CHART_COLORS = [
    "#2696D6",
    "#20B879",
    "#E5A443",
    "#9564D8",
    "#E05252",
    "#25B8B0",
    "#7895AC"
]


class SmartFileOrganizer(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("Smart File Organizer")
        self.geometry("1450x900")
        self.minsize(1150, 750)
        self.configure(fg_color=BG)

        self.selected_folder = None
        self.current_files = []

        try:
            self.database = HistoryDatabase()
            self.undo_manager = UndoManager()

            self.duplicate_handler = DuplicateHandler(
                database=self.database
            )

            self.organizer = FileOrganizer()

        except Exception as error:
            messagebox.showerror(
                "Initialization Error",
                f"Could not initialize the application:\n\n{error}"
            )
            raise

        self.create_interface()
        self.refresh_dashboard()

    # ==================== MAIN INTERFACE ====================

    def create_interface(self):

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.create_sidebar()

        self.main_area = ctk.CTkFrame(
            self,
            fg_color=BG,
            corner_radius=0
        )
        self.main_area.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=22,
            pady=18
        )

        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(3, weight=0)
        self.main_area.grid_rowconfigure(4, weight=1)

        self.create_header()
        self.create_folder_section()
        self.create_statistics()
        self.create_charts_section()
        self.create_activity_section()

    # ==================== SIDEBAR ====================

    def create_sidebar(self):

        self.sidebar = ctk.CTkFrame(
            self, width=245, corner_radius=0, fg_color="#081A2B",
            border_width=1, border_color="#123B55"
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        logo = ctk.CTkLabel(
            self.sidebar, text="✦ SMART\n   ORGANIZER",
            font=("Arial", 27, "bold"), text_color=NEON, justify="left"
        )
        logo.pack(anchor="w", padx=20, pady=(30, 12))

        ctk.CTkLabel(
            self.sidebar, text="LOCAL FILE MANAGEMENT",
            font=("Arial", 12, "bold"), text_color=MUTED
        ).pack(anchor="w", padx=23, pady=(0, 25))

        menu_items = [
            ("▦   Dashboard", self.show_dashboard),
            ("▣   My Computer", self.open_my_computer),
            ("▤   Organize Files", self.organize_files),
            ("⌕   Find Duplicates", self.find_duplicates),
            ("↶   Undo Last Move", self.undo_last_move),
            ("▥   Graphs & Analytics", self.show_graphs),
            ("⟳   Refresh Dashboard", self.refresh_dashboard)
        ]
        self.sidebar_buttons = {}
        for key, (text, command) in enumerate(menu_items):
            button = ctk.CTkButton(
                self.sidebar, text=text, anchor="w", height=50,
                font=("Arial", 16, "bold"), fg_color=SIDEBAR_BUTTON,
                hover_color=NEON_HOVER, text_color=WHITE,
                border_width=1, border_color=NEON, corner_radius=7,
                command=command
            )
            button.pack(fill="x", padx=10, pady=5)
            self.sidebar_buttons[text] = button
            button.bind("<Enter>", lambda event, b=button: self._sidebar_hover(b, True))
            button.bind("<Leave>", lambda event, b=button: self._sidebar_hover(b, False))

        ctk.CTkFrame(
            self.sidebar, height=2, fg_color="#17617B"
        ).pack(fill="x", padx=16, pady=17)

        ctk.CTkLabel(
            self.sidebar, text="HISTORY MANAGEMENT",
            font=("Arial", 12, "bold"), text_color=MUTED
        ).pack(anchor="w", padx=22, pady=(0, 10))

        clear_button = ctk.CTkButton(
            self.sidebar, text="✕   Clear All History", anchor="w",
            height=48, font=("Arial", 15, "bold"),
            fg_color="#632D42", hover_color="#913B58",
            text_color=WHITE, border_width=1, border_color="#F06B91",
            corner_radius=7, command=self.clear_all_history
        )
        clear_button.pack(fill="x", padx=10, pady=5)
        clear_button.bind("<Enter>", lambda event: clear_button.configure(border_width=2))
        clear_button.bind("<Leave>", lambda event: clear_button.configure(border_width=1))

        ctk.CTkFrame(self.sidebar, fg_color="transparent").pack(fill="both", expand=True)
        ctk.CTkLabel(
            self.sidebar, text="SMART FILE ORGANIZER\nLOCAL STORAGE VERSION\nVersion 2.1",
            font=("Arial", 11), text_color=MUTED, justify="center"
        ).pack(pady=22)
        self.active_sidebar_label = None
        self._set_active_sidebar("▦   Dashboard")

    def _sidebar_hover(self, button, entering):
        """Animate the sidebar fill and neon border over a few short steps."""
        active = button.cget("text") == self.active_sidebar_label
        target = "#205675" if entering else (NEON_ACTIVE if active else SIDEBAR_BUTTON)
        button.configure(border_width=2 if entering or active else 1)
        self._animate_sidebar_button(button, target, 0)

    def _animate_sidebar_button(self, button, target, step):
        if not button.winfo_exists():
            return
        start = getattr(button, "_hover_color", button.cget("fg_color"))
        if isinstance(start, tuple):
            start = start[-1]
        if not isinstance(start, str) or not start.startswith("#"):
            start = SIDEBAR_BUTTON
        def rgb(value):
            return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))
        a, b = rgb(start), rgb(target)
        ratio = min((step + 1) / 5, 1)
        color = "#" + "".join(f"{round(a[i] + (b[i] - a[i]) * ratio):02X}" for i in range(3))
        button.configure(fg_color=color)
        button._hover_color = color
        if step < 4:
            self.after(18, lambda: self._animate_sidebar_button(button, target, step + 1))

    def _set_active_sidebar(self, label):
        self.active_sidebar_label = label
        for text, button in getattr(self, "sidebar_buttons", {}).items():
            active = text == label
            button.configure(
                fg_color=NEON_ACTIVE if active else SIDEBAR_BUTTON,
                border_color=NEON,
                border_width=2 if active else 1
            )

    # ==================== HEADER ====================

    def create_header(self):

        header = ctk.CTkFrame(
            self.main_area,
            fg_color="transparent"
        )
        header.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 14)
        )

        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Dashboard",
            font=("Arial", 34, "bold"),
            text_color=WHITE
        ).grid(row=0, column=0, sticky="w")

        self.date_label = ctk.CTkLabel(
            header,
            text=datetime.now().strftime("%A, %d %B %Y"),
            font=("Arial", 14),
            text_color=MUTED
        )
        self.date_label.grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(
            header,
            text="Overview of your computer files and storage activity",
            font=("Arial", 15),
            text_color=MUTED
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

    # ==================== FOLDER SECTION ====================

    def create_folder_section(self):

        panel = ctk.CTkFrame(
            self.main_area,
            fg_color=PANEL,
            corner_radius=12
        )
        panel.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(0, 14)
        )

        panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            panel,
            text="SELECTED FOLDER",
            font=("Arial", 13, "bold"),
            text_color=MUTED
        ).grid(
            row=0,
            column=0,
            sticky="w",
            padx=16,
            pady=(12, 3)
        )

        self.folder_label = ctk.CTkLabel(
            panel,
            text="No folder selected",
            font=("Arial", 15),
            text_color=WHITE,
            anchor="w"
        )
        self.folder_label.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=16,
            pady=(0, 12)
        )

        ctk.CTkButton(
            panel,
            text="Choose Folder",
            width=155,
            height=42,
            font=("Arial", 14, "bold"),
            fg_color=BLUE,
            hover_color="#1976B5",
            command=self.select_folder
        ).grid(
            row=0,
            column=1,
            rowspan=2,
            padx=12
        )

        self.preview_var = ctk.BooleanVar(value=True)

        ctk.CTkCheckBox(
            panel,
            text="Preview Only",
            variable=self.preview_var,
            font=("Arial", 14, "bold"),
            text_color=WHITE,
            fg_color=BLUE,
            hover_color="#1976B5"
        ).grid(
            row=0,
            column=2,
            rowspan=2,
            padx=15
        )

    # ==================== STATISTICS CARDS ====================

    def create_statistics(self):

        self.stats_frame = ctk.CTkFrame(
            self.main_area,
            fg_color="transparent"
        )
        self.stats_frame.grid(
            row=2,
            column=0,
            sticky="ew",
            pady=(0, 14)
        )

        for column in range(5):
            self.stats_frame.grid_columnconfigure(
                column,
                weight=1,
                uniform="statistics"
            )

        self.stat_labels = {}

        stats = [
            ("files", "▣", "Files in Folder", "0", BLUE),
            ("operations", "✓", "File Operations", "0", GREEN),
            ("duplicates", "⧉", "Extra Duplicates", "0", PURPLE),
            ("disk", "◉", "Disk Used", "0%", ORANGE),
            ("space", "↗", "Wasted Space", "0 B", RED)
        ]

        for index, (key, symbol, title, value, color) in enumerate(stats):

            card = ctk.CTkFrame(
                self.stats_frame,
                fg_color=PANEL,
                corner_radius=12,
                border_width=1,
                border_color="#1B3A50"
            )
            card.grid(
                row=0,
                column=index,
                sticky="nsew",
                padx=4
            )

            ctk.CTkLabel(
                card,
                text=symbol,
                font=("Arial", 23, "bold"),
                text_color=WHITE,
                fg_color=color,
                corner_radius=8,
                width=40,
                height=40
            ).pack(
                anchor="w",
                padx=13,
                pady=(13, 9)
            )

            ctk.CTkLabel(
                card,
                text=title,
                font=("Arial", 14, "bold"),
                text_color=MUTED
            ).pack(anchor="w", padx=13)

            value_label = ctk.CTkLabel(
                card,
                text=value,
                font=("Arial", 30, "bold"),
                text_color=WHITE
            )
            value_label.pack(
                anchor="w",
                padx=13,
                pady=(3, 13)
            )

            self.stat_labels[key] = value_label

    # ==================== CHARTS SECTION ====================

    def create_charts_section(self):
        # Graphs are now a dedicated page inside the main application window.
        self.graph_page = None

    def show_graphs(self):
        self._set_active_sidebar("▥   Graphs & Analytics")
        if self.graph_page is None or not self.graph_page.winfo_exists():
            self._build_graph_page()
        for widget in self.main_area.winfo_children():
            widget.grid_remove()
        self.graph_page.grid(row=0, column=0, rowspan=5, sticky="nsew")
        self.refresh_dashboard()
        self.main_area.update_idletasks()
        self._redraw_charts_if_open()

    def _build_graph_page(self):
        self.graph_page = ctk.CTkFrame(self.main_area, fg_color=BG, corner_radius=0)
        self.graph_page.grid_columnconfigure(0, weight=1)
        self.graph_page.grid_rowconfigure(2, weight=1)

        heading = ctk.CTkFrame(self.graph_page, fg_color="transparent")
        heading.grid(row=0, column=0, sticky="ew", padx=2, pady=(0, 12))
        heading.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            heading, text="Charts & Analytics", font=("Arial", 30, "bold"),
            text_color=WHITE
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkButton(
            heading, text="Refresh Charts", width=140, height=38,
            font=("Arial", 14, "bold"), fg_color=BLUE,
            hover_color="#1976B5", command=self.refresh_charts_window
        ).grid(row=0, column=1, sticky="e")

        top = ctk.CTkFrame(self.graph_page, fg_color="transparent")
        top.grid(row=1, column=0, sticky="nsew", pady=(0, 12))
        top.grid_columnconfigure((0, 1), weight=1, uniform="chart_panels")
        top.grid_rowconfigure(0, weight=1)

        self.category_panel = ctk.CTkFrame(top, fg_color=PANEL, corner_radius=12)
        self.category_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        self.category_panel.grid_columnconfigure(0, weight=1)
        self.category_panel.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            self.category_panel, text="Files by Category",
            font=("Arial", 20, "bold"), text_color=WHITE
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(12, 5))

        category_content = ctk.CTkFrame(self.category_panel, fg_color="transparent")
        category_content.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        # Give the legend more room while keeping the doughnut large and centered.
        category_content.grid_columnconfigure(0, weight=4, uniform="category_content")
        category_content.grid_columnconfigure(1, weight=6, uniform="category_content")
        category_content.grid_rowconfigure(0, weight=1)
        self.category_canvas = tk.Canvas(
            category_content, bg=PANEL, highlightthickness=0, width=300, height=270
        )
        self.category_canvas.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        # A regular frame (not scrollable) keeps the legend free of a vertical scrollbar.
        self.category_legend = ctk.CTkFrame(category_content, fg_color="transparent")
        self.category_legend.grid(row=0, column=1, sticky="nsew", padx=(4, 2))
        self.category_legend.grid_columnconfigure((0, 1), weight=1, uniform="legend")

        self.storage_panel = ctk.CTkFrame(top, fg_color=PANEL, corner_radius=12)
        self.storage_panel.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        self.storage_panel.grid_columnconfigure(0, weight=1)
        self.storage_panel.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            self.storage_panel, text="Storage Overview",
            font=("Arial", 20, "bold"), text_color=WHITE
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(12, 5))
        storage_content = ctk.CTkFrame(self.storage_panel, fg_color="transparent")
        storage_content.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        storage_content.grid_columnconfigure(0, weight=3)
        storage_content.grid_columnconfigure(1, weight=2)
        storage_content.grid_rowconfigure(0, weight=1)
        self.storage_canvas = tk.Canvas(
            storage_content, bg=PANEL, highlightthickness=0, width=280, height=250
        )
        self.storage_canvas.grid(row=0, column=0, sticky="nsew")
        self.storage_legend = ctk.CTkFrame(storage_content, fg_color="transparent")
        self.storage_legend.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        bottom = ctk.CTkFrame(self.graph_page, fg_color=PANEL, corner_radius=12)
        bottom.grid(row=2, column=0, sticky="nsew")
        bottom.grid_columnconfigure(0, weight=1)
        bottom.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            bottom, text="File Type Overview", font=("Arial", 20, "bold"),
            text_color=WHITE
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(12, 4))
        chart_area = ctk.CTkFrame(bottom, fg_color="#0B2032", corner_radius=9)
        chart_area.grid(row=1, column=0, sticky="nsew", padx=12, pady=(4, 12))
        chart_area.grid_columnconfigure(0, weight=1)
        chart_area.grid_rowconfigure(0, weight=1)
        self.bar_canvas = tk.Canvas(
            chart_area, bg="#0B2032", height=360, highlightthickness=0
        )
        self.bar_canvas.grid(row=0, column=0, sticky="nsew")
        self.bar_scroll_x = ctk.CTkScrollbar(
            chart_area, orientation="horizontal", command=self.bar_canvas.xview
        )
        self.bar_scroll_x.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 5))
        self.bar_canvas.configure(xscrollcommand=self.bar_scroll_x.set)

    def open_charts_window(self):
        # Backwards-compatible method name: now navigates in the main window.
        self.show_graphs()

    def _redraw_charts_if_open(self):
        if self.graph_page is None or not self.graph_page.winfo_exists():
            return
        if not hasattr(self, "category_canvas"):
            return
        self.draw_category_chart()
        values = getattr(self, "_disk_chart_values", (0, 0, 0))
        self.draw_storage_chart(*values)
        self.draw_file_type_chart()

    def refresh_charts_window(self):
        if self.graph_page is None or not self.graph_page.winfo_exists():
            return
        self.refresh_dashboard()
        self._redraw_charts_if_open()

    # ==================== ACTIVITY SECTION ====================

    def create_activity_section(self):

        activity = ctk.CTkFrame(
            self.main_area,
            fg_color=PANEL,
            corner_radius=12
        )
        activity.grid(
            row=4,
            column=0,
            sticky="nsew"
        )

        activity.grid_columnconfigure(0, weight=1)
        activity.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(
            activity,
            fg_color="transparent"
        )
        header.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=18,
            pady=(14, 9)
        )

        ctk.CTkLabel(
            header,
            text="Recent File Activity",
            font=("Arial", 19, "bold"),
            text_color=WHITE
        ).pack(side="left")

        ctk.CTkLabel(
            header,
            text="Latest operations",
            font=("Arial", 13),
            text_color=MUTED
        ).pack(side="right")

        self.bar_panel = ctk.CTkFrame(
            activity,
            fg_color="#0B2032",
            corner_radius=9
        )
        self.bar_panel.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=14,
            pady=(0, 10)
        )

        ctk.CTkLabel(
            self.bar_panel,
            text="FILE TYPE OVERVIEW",
            font=("Arial", 13, "bold"),
            text_color=MUTED
        ).pack(anchor="w", padx=14, pady=(9, 0))

        self.bar_canvas = tk.Canvas(
            self.bar_panel,
            bg="#0B2032",
            height=125,
            highlightthickness=0
        )
        self.bar_canvas.pack(fill="x", padx=8, pady=4)

        # RECENT ACTIVITY TABLE

        self.table_frame = ctk.CTkFrame(
            activity,
            fg_color="transparent"
        )
        self.table_frame.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=14,
            pady=(0, 12)
        )

        self.table_frame.grid_columnconfigure(0, weight=3)
        self.table_frame.grid_columnconfigure(1, weight=2)
        self.table_frame.grid_columnconfigure(2, weight=1)
        self.table_frame.grid_columnconfigure(3, weight=2)

        headers = ["File Name", "Category", "Action", "Date"]

        for column, heading in enumerate(headers):
            ctk.CTkLabel(
                self.table_frame,
                text=heading,
                font=("Arial", 14, "bold"),
                text_color=MUTED,
                anchor="w"
            ).grid(
                row=0,
                column=column,
                sticky="ew",
                padx=8,
                pady=(5, 10)
            )

        self.activity_rows = ctk.CTkFrame(
            self.table_frame,
            fg_color="transparent"
        )
        self.activity_rows.grid(
            row=1,
            column=0,
            columnspan=4,
            sticky="nsew"
        )

        self.table_frame.grid_rowconfigure(1, weight=1)

    # ==================== FOLDER SELECTION ====================

    def select_folder(self):

        folder = filedialog.askdirectory(
            title="Select a folder to organize"
        )

        if folder:
            self.selected_folder = Path(folder)

            self.folder_label.configure(
                text=str(self.selected_folder),
                text_color=WHITE
            )

            self.scan_folder()

    def check_folder(self):

        if not self.selected_folder:
            messagebox.showwarning(
                "Select Folder",
                "Please select a folder first."
            )
            return False

        if not self.selected_folder.exists():
            messagebox.showerror(
                "Folder Not Found",
                "The selected folder no longer exists."
            )
            return False

        return True

    # ==================== FILE SCANNING ====================

    def get_folder_files(self):

        if not self.selected_folder or not self.selected_folder.exists():
            return []

        try:
            return [
                path for path in self.selected_folder.rglob("*")
                if path.is_file() and not path.is_symlink()
            ]
        except OSError:
            return []

    def get_file_category(self, file_path):

        extension = file_path.suffix.lower()

        for category, extensions in FILE_CATEGORIES.items():
            if extension in extensions:
                return category

        return "Other Files"

    def get_category_counts(self):

        counts = {
            category: 0 for category in FILE_CATEGORIES
        }

        for path in self.current_files:
            category = self.get_file_category(path)
            counts[category] = counts.get(category, 0) + 1

        return counts

    # ==================== SCAN FOLDER ====================

    def scan_folder(self):

        if not self.check_folder():
            return

        try:
            self.current_files = self.get_folder_files()

            folders = [
                path for path in self.selected_folder.rglob("*")
                if path.is_dir() and not path.is_symlink()
            ]

            report = (
                "FOLDER SCAN COMPLETED\n"
                + "=" * 45
                + f"\nFolder: {self.selected_folder}"
                + f"\nFiles found: {len(self.current_files)}"
                + f"\nSubfolders found: {len(folders)}"
                + "\n\nFILE LIST\n"
                + "-" * 45
            )

            for file_path in self.current_files[:200]:
                report += f"\n{file_path.name}"

            if len(self.current_files) > 200:
                report += "\n... Additional files omitted."

            self.write_output(report)
            self.refresh_dashboard()
            self.status_message("Folder scan completed.")

        except OSError as error:
            messagebox.showerror("Scan Error", str(error))

    # ==================== ORGANIZE FILES ====================

    def organize_files(self):

        if not self.check_folder():
            return

        dry_run = self.preview_var.get()

        if not dry_run:
            confirm = messagebox.askyesno(
                "Confirm Organization",
                "This will actually move files into category folders.\n\n"
                "You can use Undo Last Move to restore recorded movements.\n\n"
                "Do you want to continue?"
            )

            if not confirm:
                return

        try:
            organizer = FileOrganizer(dry_run=dry_run)

            results = organizer.organize_folder(
                self.selected_folder,
                include_subfolders=False
            )

            report = (
                "FILE ORGANIZATION REPORT\n"
                + "=" * 45
                + f"\nTotal files scanned: {results['total']}"
                + f"\nFiles processed: {len(results['moved'])}"
                + f"\nFiles skipped: {len(results['skipped'])}"
                + f"\nErrors: {len(results['errors'])}"
            )

            if dry_run:
                report += "\n\nPREVIEW ONLY: No files were moved."
            else:
                report += "\n\nFiles were actually moved."

            report += "\n\nPROPOSED / COMPLETED MOVEMENTS\n"
            report += "-" * 45

            for item in results["moved"]:
                report += f"\n{item['file']} -> {item['category']}"

            for item in results["skipped"]:
                report += (
                    f"\nSKIPPED: {item['file']} "
                    f"({item['reason']})"
                )

            if results["errors"]:
                report += "\n\nERRORS\n"

                for error in results["errors"]:
                    report += f"\n{error}"

            self.write_output(report)
            self.refresh_dashboard()
            self.status_message("Organization process completed.")

        except Exception as error:
            messagebox.showerror(
                "Organization Error",
                str(error)
            )

    # ==================== FIND DUPLICATES ====================

    def find_duplicates(self):

        if not self.check_folder():
            return

        try:
            groups = self.duplicate_handler.find_duplicates(
                self.selected_folder,
                include_subfolders=True
            )

            report = (
                "DUPLICATE FILE REPORT\n"
                + "=" * 45
                + f"\nDuplicate groups: {len(groups)}"
            )

            total_duplicates = 0
            total_wasted = 0

            for index, group in enumerate(groups, start=1):

                report += (
                    f"\n\nGROUP {index}"
                    f"\nFile size: "
                    f"{self.duplicate_handler.format_size(group['size'])}"
                    f"\nFiles found: {len(group['files'])}"
                )

                for path in group["files"]:
                    report += f"\n  {Path(path).name}"

                total_duplicates += group["duplicate_count"]
                total_wasted += group["wasted_space"]

            report += (
                "\n\n"
                + "-" * 45
                + f"\nExtra duplicate files: {total_duplicates}"
                + f"\nPotential wasted space: "
                f"{self.duplicate_handler.format_size(total_wasted)}"
                + "\n\nScan results saved to database."
            )

            if not groups:
                report += "\n\nNo duplicate files found."

            if self.duplicate_handler.errors:
                report += "\n\nERRORS\n"

                for error in self.duplicate_handler.errors:
                    report += f"\n{error}"

            self.write_output(report)
            self.refresh_dashboard()
            self.status_message("Duplicate scan completed.")

        except Exception as error:
            messagebox.showerror(
                "Duplicate Scan Error",
                str(error)
            )

    # ==================== UNDO ====================

    def undo_last_move(self):

        try:
            history = self.undo_manager.get_history()

            active_moves = [
                item for item in history
                if not item.get("undone", False)
            ]

            if not active_moves:
                messagebox.showinfo(
                    "Undo",
                    "There are no recorded movements to undo."
                )
                return

            confirm = messagebox.askyesno(
                "Confirm Undo",
                "Restore the most recently organized file?"
            )

            if not confirm:
                return

            result = self.undo_manager.undo_last_move()

            if result["success"]:
                messagebox.showinfo(
                    "Undo Successful",
                    result["message"]
                )
            else:
                messagebox.showwarning(
                    "Undo Failed",
                    result["message"]
                )

            self.write_output(
                "UNDO OPERATION\n"
                + "=" * 45
                + f"\n{result['message']}"
            )

            self.refresh_dashboard()

        except Exception as error:
            messagebox.showerror(
                "Undo Error",
                str(error)
            )

    # ==================== CLEAR ALL HISTORY ====================

    def clear_all_history(self):

        confirm = messagebox.askyesno(
            "Confirm Clear All History",
            "Are you sure you want to delete ALL history?\n\n"
            "This will delete:\n"
            "- File operation history\n"
            "- Duplicate scan history\n"
            "- Undo movement history\n\n"
            "WARNING: You will no longer be able to undo "
            "previous file movements.\n\n"
            "Your actual files and folders will NOT be deleted."
        )

        if not confirm:
            return

        try:
            self.database.clear_all_history()
            self.undo_manager.clear_history()

            self.refresh_dashboard()

            self.write_output(
                "ALL HISTORY CLEARED SUCCESSFULLY\n"
                + "=" * 45
                + "\nFile operation history: Cleared"
                + "\nDuplicate scan history: Cleared"
                + "\nUndo movement history: Cleared"
                + "\n\nExtra Duplicates: 0"
                + "\nPotential Wasted Space: 0 B"
                + "\n\nYour actual files were not changed."
            )

            messagebox.showinfo(
                "History Cleared",
                "All history has been deleted successfully!"
            )

            self.status_message("All history cleared.")

        except Exception as error:
            messagebox.showerror(
                "Clear History Error",
                f"Could not clear all history:\n\n{error}"
            )

    # ==================== DASHBOARD REFRESH ====================

    def refresh_dashboard(self):

        if not hasattr(self, "stat_labels"):
            return

        try:
            statistics = self.database.get_statistics()

            self.current_files = self.get_folder_files()

            self.stat_labels["files"].configure(
                text=str(len(self.current_files))
            )

            self.stat_labels["operations"].configure(
                text=str(statistics["total_operations"])
            )

            self.stat_labels["duplicates"].configure(
                text=str(statistics["total_duplicates"])
            )

            self.stat_labels["space"].configure(
                text=self.duplicate_handler.format_size(
                    statistics["total_wasted_space"]
                )
            )

            disk_percent = 0
            disk_used = 0
            disk_total = 0
            disk_free = 0

            if self.selected_folder and self.selected_folder.exists():
                try:
                    disk = shutil.disk_usage(self.selected_folder)

                    disk_total = disk.total
                    disk_used = disk.used
                    disk_free = disk.free

                    if disk_total:
                        disk_percent = (disk_used / disk_total) * 100

                except OSError:
                    pass

            self.stat_labels["disk"].configure(
                text=f"{disk_percent:.1f}%"
            )

            self._disk_chart_values = (disk_used, disk_free, disk_total)

            if self.graph_page is not None and self.graph_page.winfo_exists():
                self._redraw_charts_if_open()

            self.refresh_activity_table()

        except Exception as error:
            print(f"Dashboard refresh error: {error}")

    # ==================== CATEGORY DOUGHNUT CHART ====================

    def draw_category_chart(self):
        canvas = self.category_canvas
        canvas.delete("all")

        counts = self.get_category_counts()
        total = sum(counts.values())
        width = max(canvas.winfo_width(), 220)
        height = max(canvas.winfo_height(), 220)
        center_x = width / 2
        center_y = height / 2
        size = min(width, height) * 0.76
        x1 = center_x - size / 2
        y1 = center_y - size / 2
        x2 = center_x + size / 2
        y2 = center_y + size / 2

        if total == 0:
            canvas.create_oval(x1, y1, x2, y2, outline=PANEL_LIGHT, width=25)
        else:
            start = 90
            for index, (category, count) in enumerate(counts.items()):
                if count <= 0:
                    continue
                extent = (count / total) * 360
                canvas.create_arc(
                    x1, y1, x2, y2, start=start, extent=-extent,
                    style=tk.ARC,
                    outline=CHART_COLORS[index % len(CHART_COLORS)], width=25
                )
                start -= extent

        canvas.create_text(
            center_x, center_y - 10, text=str(total), fill=WHITE,
            font=("Arial", 31, "bold")
        )
        canvas.create_text(
            center_x, center_y + 22, text="Total Files", fill=MUTED,
            font=("Arial", 14, "bold")
        )

        for widget in self.category_legend.winfo_children():
            widget.destroy()

        visible_items = [(i, name, count) for i, (name, count) in enumerate(counts.items()) if count > 0]
        for visible_index, (color_index, category, count) in enumerate(visible_items):
            legend_row, legend_col = divmod(visible_index, 2)
            line = ctk.CTkFrame(self.category_legend, fg_color="transparent")
            line.grid(
                row=legend_row, column=legend_col, sticky="nsew",
                padx=(4, 9), pady=5
            )
            line.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(
                line, text="●",
                text_color=CHART_COLORS[color_index % len(CHART_COLORS)],
                font=("Arial", 15, "bold"), width=18
            ).grid(row=0, column=0, sticky="nw", padx=(0, 4))
            # Wrap longer category names rather than clipping or squeezing them.
            label_text = textwrap.fill(category, width=19, break_long_words=False)
            ctk.CTkLabel(
                line, text=label_text, text_color=WHITE,
                font=("Arial", 13, "bold"), anchor="w",
                justify="left", wraplength=175
            ).grid(row=0, column=1, sticky="ew")
            ctk.CTkLabel(
                line, text=str(count), text_color=MUTED,
                font=("Arial", 13, "bold"), width=28, anchor="e"
            ).grid(row=0, column=2, sticky="ne", padx=(5, 0))

        if not visible_items:
            ctk.CTkLabel(
                self.category_legend, text="No files to display",
                text_color=MUTED, font=("Arial", 14, "bold")
            ).grid(row=0, column=0, columnspan=2, sticky="w", padx=12, pady=20)

    # ==================== STORAGE DOUGHNUT CHART ====================

    def draw_storage_chart(self, used, free, total):

        canvas = self.storage_canvas
        canvas.delete("all")

        width = max(canvas.winfo_width(), 200)
        height = max(canvas.winfo_height(), 200)

        center_x = width / 2
        center_y = height / 2

        size = min(width, height) * 0.78

        x1 = center_x - size / 2
        y1 = center_y - size / 2
        x2 = center_x + size / 2
        y2 = center_y + size / 2

        if total > 0:

            used_extent = (used / total) * 360

            canvas.create_arc(
                x1, y1, x2, y2,
                start=90,
                extent=-used_extent,
                style=tk.ARC,
                outline=BLUE,
                width=24
            )

            canvas.create_arc(
                x1, y1, x2, y2,
                start=90 - used_extent,
                extent=-(360 - used_extent),
                style=tk.ARC,
                outline=GREEN,
                width=24
            )

        else:
            canvas.create_oval(
                x1, y1, x2, y2,
                outline=PANEL_LIGHT,
                width=24
            )

        percent = (used / total * 100) if total else 0

        canvas.create_text(
            center_x,
            center_y - 9,
            text=f"{percent:.1f}%",
            fill=WHITE,
            font=("Arial", 27, "bold")
        )

        canvas.create_text(
            center_x,
            center_y + 19,
            text="Used",
            fill=MUTED,
            font=("Arial", 12, "bold")
        )

        for widget in self.storage_legend.winfo_children():
            widget.destroy()

        items = [
            ("Used Space", used, BLUE),
            ("Free Space", free, GREEN),
            ("Total Space", total, WHITE)
        ]

        for label, value, color in items:

            line = ctk.CTkFrame(
                self.storage_legend,
                fg_color="transparent"
            )
            line.pack(fill="x", pady=8)

            ctk.CTkLabel(
                line,
                text="●",
                text_color=color,
                font=("Arial", 17, "bold")
            ).pack(side="left", padx=(0, 7))

            ctk.CTkLabel(
                line,
                text=label,
                text_color=WHITE,
                font=("Arial", 13, "bold")
            ).pack(side="left", fill="x", expand=True)

            ctk.CTkLabel(
                line,
                text=self.duplicate_handler.format_size(value),
                text_color=MUTED,
                font=("Arial", 11, "bold")
            ).pack(side="right")

        if not total:
            ctk.CTkLabel(
                self.storage_legend,
                text="Choose a folder to view disk space",
                text_color=MUTED,
                font=("Arial", 12),
                wraplength=160
            ).pack(anchor="w", pady=20)

    # ==================== FILE TYPE BAR CHART ====================

    def draw_file_type_chart(self):
        if not hasattr(self, "bar_canvas"):
            return

        canvas = self.bar_canvas
        canvas.delete("all")
        counts = self.get_category_counts()
        categories = list(counts.keys())
        values = list(counts.values())

        # Wider slots and a lower baseline make labels and bars easier to read.
        slot_width = 116
        left_margin = 48
        chart_width = max(900, left_margin * 2 + len(categories) * slot_width)
        chart_height = 360
        canvas.configure(scrollregion=(0, 0, chart_width, chart_height), height=chart_height)

        max_value = max(values) if values else 0
        if max_value == 0:
            canvas.create_text(
                chart_width / 2, 175,
                text="Scan a folder to display file categories",
                fill=MUTED, font=("Arial", 17, "bold")
            )
            return

        baseline = 258  # shifted slightly downward from the previous layout
        max_bar_height = 158
        bar_width = 54

        for index, (category, value) in enumerate(zip(categories, values)):
            x_center = left_margin + index * slot_width + slot_width / 2
            bar_height = (value / max_value) * max_bar_height
            canvas.create_line(
                x_center - 38, baseline, x_center + 38, baseline,
                fill="#315168", width=1
            )
            if value > 0:
                canvas.create_rectangle(
                    x_center - bar_width / 2, baseline - bar_height,
                    x_center + bar_width / 2, baseline,
                    fill=CHART_COLORS[index % len(CHART_COLORS)], outline=""
                )

            canvas.create_text(
                x_center, max(22, baseline - bar_height - 20),
                text=str(value), fill=WHITE, font=("Arial", 15, "bold")
            )

            label = category.replace(" and ", "\nand ")
            label = textwrap.fill(label, width=15, break_long_words=False)
            canvas.create_text(
                x_center, baseline + 48, text=label, fill=MUTED,
                font=("Arial", 12, "bold"), justify="center",
                width=slot_width - 8
            )

    # ==================== RECENT ACTIVITY TABLE ====================

    def refresh_activity_table(self):

        for widget in self.activity_rows.winfo_children():
            widget.destroy()

        try:
            records = self.database.get_file_history(limit=5)
        except Exception:
            records = []

        if not records:

            ctk.CTkLabel(
                self.activity_rows,
                text="No recent file activity. Organize files to see activity here.",
                font=("Arial", 13),
                text_color=MUTED
            ).grid(
                row=0,
                column=0,
                columnspan=4,
                sticky="w",
                padx=8,
                pady=14
            )
            return

        for row_index, record in enumerate(records):

            background = (
                "#0D2436" if row_index % 2 == 0 else PANEL
            )

            row = ctk.CTkFrame(
                self.activity_rows,
                fg_color=background,
                corner_radius=6
            )
            row.grid(
                row=row_index,
                column=0,
                columnspan=4,
                sticky="ew",
                pady=3
            )

            row.grid_columnconfigure(0, weight=3)
            row.grid_columnconfigure(1, weight=2)
            row.grid_columnconfigure(2, weight=1)
            row.grid_columnconfigure(3, weight=2)

            filename = record.get("file_name", "Unknown")
            category = record.get("category", "Unknown")
            action = record.get("operation", "move")
            date_value = record.get("operation_date", "")

            try:
                date_value = datetime.fromisoformat(
                    date_value
                ).strftime("%d %b %Y")
            except (ValueError, TypeError):
                date_value = str(date_value)[:10]

            values = [
                filename,
                category or "Unknown",
                action.title(),
                date_value
            ]

            for column, value in enumerate(values):

                ctk.CTkLabel(
                    row,
                    text=str(value),
                    font=("Arial", 13, "bold"),
                    text_color=WHITE,
                    anchor="w"
                ).grid(
                    row=0,
                    column=column,
                    sticky="ew",
                    padx=9,
                    pady=10
                )

    # ==================== OUTPUT ====================

    def write_output(self, text):
        # Reports are currently displayed through the dashboard
        # and activity table. This method keeps compatibility
        # with the existing action methods.
        self.last_report = text

    # ==================== MY COMPUTER ====================

    def open_my_computer(self):
        """Open the full local-drive scanner and organizer."""
        try:
            if hasattr(self, "computer_window") and self.computer_window.winfo_exists():
                self.computer_window.lift()
                self.computer_window.focus_force()
                return

            self.computer_window = MyComputerWindow(self)

        except Exception as error:
            messagebox.showerror(
                "My Computer Error",
                f"Could not open My Computer:\\n\\n{error}"
            )

    # ==================== DASHBOARD NAVIGATION ====================

    def show_dashboard(self):

        self._set_active_sidebar("▦   Dashboard")
        if self.graph_page is not None and self.graph_page.winfo_exists():
            self.graph_page.grid_remove()
        for widget in self.main_area.winfo_children():
            if widget is not self.graph_page:
                widget.grid()
        self.refresh_dashboard()

        self.write_output(
            "DASHBOARD\n"
            + "=" * 45
            + "\nYour Smart File Organizer is ready."
            + "\n\nChoose a folder to begin."
        )

    # ==================== STATUS ====================

    def status_message(self, message):
        self.title(f"Smart File Organizer - {message}")


# ==================== RUN APPLICATION ====================

if __name__ == "__main__":

    app = SmartFileOrganizer()
    app.mainloop()
