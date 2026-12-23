
import customtkinter as ctk
from database.history import HistoryDatabase


BG = "#071827"
PANEL = "#10283B"
WHITE = "#F3F7FB"
MUTED = "#91A8B9"
BLUE = "#2696D6"
GREEN = "#20B879"
ORANGE = "#E5A443"


class HistoryWindow(ctk.CTkToplevel):
    """Displays saved file operations and duplicate scan history."""

    def __init__(self, parent):
        super().__init__(parent)

        self.database = HistoryDatabase()

        self.title("Smart File Organizer - History")
        self.geometry("1000x700")
        self.minsize(800, 550)
        self.configure(fg_color=BG)

        self.create_interface()
        self.refresh_history()

        self.transient(parent)

    def create_interface(self):

        # Header
        header = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        header.pack(fill="x", padx=25, pady=(25, 10))

        ctk.CTkLabel(
            header,
            text="Activity & History",
            font=("Arial", 28, "bold"),
            text_color=WHITE
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Review your previous file operations and duplicate scans.",
            font=("Arial", 14),
            text_color=MUTED
        ).pack(anchor="w", pady=5)

        # Statistics
        self.stats_frame = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        self.stats_frame.pack(fill="x", padx=20, pady=10)

        self.stats_frame.grid_columnconfigure(
            (0, 1, 2), weight=1
        )

        self.operation_label = self.create_stat_card(
            self.stats_frame,
            0,
            "File Operations",
            "0",
            GREEN
        )

        self.duplicate_label = self.create_stat_card(
            self.stats_frame,
            1,
            "Extra Duplicates",
            "0",
            ORANGE
        )

        self.space_label = self.create_stat_card(
            self.stats_frame,
            2,
            "Potential Wasted Space",
            "0 B",
            BLUE
        )

        # Tabs
        self.tabs = ctk.CTkTabview(
            self,
            fg_color=PANEL,
            segmented_button_fg_color="#16354B",
            segmented_button_selected_color=BLUE,
            segmented_button_selected_hover_color="#1976B5",
            segmented_button_unselected_color="#16354B",
            text_color=WHITE
        )
        self.tabs.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=15
        )

        self.tabs.add("File Operations")
        self.tabs.add("Duplicate History")

        # File operations tab
        self.file_output = ctk.CTkTextbox(
            self.tabs.tab("File Operations"),
            font=("Consolas", 12),
            fg_color="#091D2D",
            text_color=WHITE,
            wrap="word"
        )
        self.file_output.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        # Duplicate history tab
        self.duplicate_output = ctk.CTkTextbox(
            self.tabs.tab("Duplicate History"),
            font=("Consolas", 12),
            fg_color="#091D2D",
            text_color=WHITE,
            wrap="word"
        )
        self.duplicate_output.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        # Bottom buttons
        bottom = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        bottom.pack(fill="x", padx=25, pady=(0, 20))

        ctk.CTkButton(
            bottom,
            text="Refresh History",
            width=150,
            height=40,
            fg_color=BLUE,
            hover_color="#1976B5",
            font=("Arial", 13, "bold"),
            command=self.refresh_history
        ).pack(side="left")

        ctk.CTkButton(
            bottom,
            text="Close",
            width=110,
            height=40,
            fg_color="#34495E",
            hover_color="#435D75",
            font=("Arial", 13, "bold"),
            command=self.destroy
        ).pack(side="right")

    def create_stat_card(self, parent, column, title, value, color):

        card = ctk.CTkFrame(
            parent,
            fg_color=PANEL,
            corner_radius=12
        )
        card.grid(
            row=0,
            column=column,
            sticky="ew",
            padx=5
        )

        ctk.CTkLabel(
            card,
            text=title,
            font=("Arial", 12),
            text_color=MUTED
        ).pack(anchor="w", padx=15, pady=(12, 5))

        value_label = ctk.CTkLabel(
            card,
            text=value,
            font=("Arial", 22, "bold"),
            text_color=color
        )
        value_label.pack(anchor="w", padx=15, pady=(0, 12))

        return value_label

    def format_size(self, size):

        units = ["B", "KB", "MB", "GB", "TB"]
        size = float(size)

        for unit in units:
            if size < 1024:
                return f"{size:.2f} {unit}"
            size /= 1024

        return f"{size:.2f} PB"

    def refresh_history(self):

        try:
            statistics = self.database.get_statistics()

            file_history = self.database.get_file_history(
                limit=100
            )

            duplicate_history = self.database.get_duplicate_history(
                limit=100
            )

            self.operation_label.configure(
                text=str(statistics["total_operations"])
            )

            self.duplicate_label.configure(
                text=str(statistics["total_duplicates"])
            )

            self.space_label.configure(
                text=self.format_size(
                    statistics["total_wasted_space"]
                )
            )

            self.display_file_history(file_history)
            self.display_duplicate_history(duplicate_history)

        except Exception as error:
            self.file_output.configure(state="normal")
            self.file_output.delete("1.0", "end")
            self.file_output.insert(
                "end",
                f"Could not load history:\n{error}"
            )
            self.file_output.configure(state="disabled")

    def display_file_history(self, records):

        self.file_output.configure(state="normal")
        self.file_output.delete("1.0", "end")

        self.file_output.insert(
            "end",
            "FILE OPERATION HISTORY\n"
            + "=" * 65
            + "\n"
        )

        if not records:
            self.file_output.insert(
                "end",
                "\nNo file operations have been recorded yet.\n"
            )

        for index, record in enumerate(records, start=1):

            self.file_output.insert(
                "end",
                f"\nOperation #{index}\n"
                + "-" * 65
                + f"\nFile: {record['file_name']}"
                + f"\nOperation: {record['operation']}"
                + f"\nCategory: {record.get('category') or 'N/A'}"
                + f"\nStatus: {record['status']}"
                + f"\nDate: {record['operation_date']}"
                + f"\nFrom: {record['original_path']}"
                + f"\nTo: {record['destination_path']}"
                + "\n"
            )

        self.file_output.configure(state="disabled")

    def display_duplicate_history(self, records):

        self.duplicate_output.configure(state="normal")
        self.duplicate_output.delete("1.0", "end")

        self.duplicate_output.insert(
            "end",
            "DUPLICATE SCAN HISTORY\n"
            + "=" * 65
            + "\n"
        )

        if not records:
            self.duplicate_output.insert(
                "end",
                "\nNo duplicate scans have been recorded yet.\n"
            )

        for index, record in enumerate(records, start=1):

            self.duplicate_output.insert(
                "end",
                f"\nDuplicate Scan #{index}\n"
                + "-" * 65
                + f"\nDuplicate count: {record['duplicate_count']}"
                + f"\nPotential wasted space: "
                f"{self.format_size(record['wasted_space'])}"
                + f"\nScan date: {record['scan_date']}"
                + f"\nSHA-256: {record['file_hash']}"
                + "\nFiles:\n"
                + record["file_paths"]
                + "\n"
            )

        self.duplicate_output.configure(state="disabled")


if __name__ == "__main__":

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    root = ctk.CTk()
    root.withdraw()

    window = HistoryWindow(root)

    window.protocol(
        "WM_DELETE_WINDOW",
        lambda: (window.destroy(), root.destroy())
    )

    root.mainloop()
