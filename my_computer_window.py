import os
import shutil
import threading
import ctypes
import queue
from ctypes import wintypes
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox

import customtkinter as ctk

from config import FILE_CATEGORIES
from core.undo_manager import UndoManager
from database.history import HistoryDatabase


# Deliberately conservative exclusions. These directories contain Windows,
# installed-program, recovery, recycle-bin, or per-user application data.
EXCLUDED_DIRECTORY_NAMES = {
    "windows",
    "program files",
    "program files (x86)",
    "programdata",
    "$recycle.bin",
    "system volume information",
    "recovery",
    "perflogs",
    "msocache",
    "windowsapps",
    "$winreagent",
    "config.msi",
    "documents and settings",
    "appdata",
}

MAX_DISPLAY_ROWS = 1500


def get_local_drives():
    """Detect mounted Windows drives using the Windows logical-drive API."""
    if os.name != "nt":
        return [str(Path.home().anchor or "/")]

    drives = []
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.GetLogicalDrives.restype = wintypes.DWORD
        kernel32.GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
        kernel32.GetDriveTypeW.restype = wintypes.UINT

        drive_mask = kernel32.GetLogicalDrives()
        if not drive_mask:
            return []

        # Fixed, removable, network/mapped, and RAM-disk drives.
        supported_types = {2, 3, 4, 6}
        for index in range(26):
            if drive_mask & (1 << index):
                drive = f"{chr(65 + index)}:\\"
                drive_type = kernel32.GetDriveTypeW(drive)
                if drive_type in supported_types and os.path.isdir(drive):
                    drives.append(drive)
    except (AttributeError, OSError, TypeError):
        return []

    return drives


def is_hidden_or_system(path, stat_result=None):
    """Skip hidden/system entries rather than attempting to move them."""
    try:
        if path.name.startswith("."):
            return True
        if stat_result is None:
            stat_result = path.stat(follow_symlinks=False)
        attrs = getattr(stat_result, "st_file_attributes", 0)
        hidden = getattr(stat_result, "FILE_ATTRIBUTE_HIDDEN", 0x2)
        system = getattr(stat_result, "FILE_ATTRIBUTE_SYSTEM", 0x4)
        return bool(attrs & (hidden | system))
    except OSError:
        return True


def is_excluded_directory(path, drive_root):
    """Check every path component below a drive root against exclusions."""
    try:
        relative = path.relative_to(Path(drive_root))
    except ValueError:
        return True
    for part in relative.parts:
        if part.casefold() in EXCLUDED_DIRECTORY_NAMES:
            return True
    return False


class MyComputerWindow(ctk.CTkToplevel):
    """Browse local drives, scan eligible user files, preview, then organize."""

    def __init__(self, master):
        super().__init__(master)
        self.master_app = master
        self.title("My Computer - Smart File Organizer")
        self.geometry("1180x760")
        self.minsize(900, 600)
        self.configure(fg_color="#071827")

        self.database = HistoryDatabase()
        self.undo_manager = UndoManager()
        self.drives = get_local_drives()
        self.scan_results = []
        self.scan_errors = []
        self.cancel_event = threading.Event()
        self.scan_running = False
        self.scan_queue = queue.Queue()
        self.scan_poll_id = None

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._close)

    def _build_ui(self):
        bg, panel, white, muted, blue = "#071827", "#10283B", "#F3F7FB", "#91A8B9", "#2696D6"

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=22, pady=(18, 10))
        ctk.CTkLabel(
            header, text="MY COMPUTER", font=("Arial", 30, "bold"),
            text_color=white
        ).pack(anchor="w")
        ctk.CTkLabel(
            header,
            text="Scan available local drives, preview eligible files, and organize safely.",
            font=("Arial", 15), text_color=muted
        ).pack(anchor="w", pady=(3, 0))

        drive_panel = ctk.CTkFrame(self, fg_color=panel, corner_radius=12)
        drive_panel.pack(fill="x", padx=22, pady=8)
        ctk.CTkLabel(
            drive_panel, text="AVAILABLE COMPUTER DRIVES",
            font=("Arial", 17, "bold"), text_color=white
        ).pack(anchor="w", padx=16, pady=(13, 5))

        self.drive_vars = {}
        drive_row = ctk.CTkFrame(drive_panel, fg_color="transparent")
        drive_row.pack(fill="x", padx=12, pady=(0, 12))
        self.drive_row = drive_row
        if not self.drives:
            ctk.CTkLabel(
                drive_row, text="No local drives were detected.",
                text_color=muted, font=("Arial", 14)
            ).pack(anchor="w", padx=5, pady=8)
        for drive in self.drives:
            var = tk.BooleanVar(value=True)
            self.drive_vars[drive] = var
            ctk.CTkCheckBox(
                drive_row, text=drive, variable=var,
                font=("Arial", 15, "bold"), text_color=white,
                fg_color=blue, hover_color="#1976B5"
            ).pack(side="left", padx=10, pady=8)

        safety = ctk.CTkFrame(self, fg_color="#132F27", corner_radius=10)
        safety.pack(fill="x", padx=22, pady=(2, 8))
        ctk.CTkLabel(
            safety,
            text=("SAFETY: Windows, Program Files, ProgramData, AppData, "
                  "Recycle Bin, Recovery, hidden/system items and symbolic links are excluded. "
                  "Files are never deleted or overwritten."),
            font=("Arial", 13), text_color="#BCE8D0",
            wraplength=1050, justify="left"
        ).pack(anchor="w", padx=14, pady=10)

        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.pack(fill="x", padx=22, pady=7)
        self.scan_button = ctk.CTkButton(
            controls, text="Scan Selected Drives", height=43,
            font=("Arial", 15, "bold"), fg_color=blue,
            command=self.start_scan
        )
        self.scan_button.pack(side="left", padx=(0, 9))
        self.organize_button = ctk.CTkButton(
            controls, text="Organize Previewed Files", height=43,
            font=("Arial", 15, "bold"), fg_color="#16865B",
            hover_color="#116B49", command=self.organize_preview,
            state="disabled"
        )
        self.organize_button.pack(side="left", padx=9)
        ctk.CTkButton(
            controls, text="Cancel Scan", height=43,
            font=("Arial", 14, "bold"), fg_color="#754044",
            hover_color="#963C45", command=self.cancel_scan
        ).pack(side="left", padx=9)

        self.status_label = ctk.CTkLabel(
            self, text="Select drives and click Scan Selected Drives.",
            font=("Arial", 14), text_color=muted, anchor="w"
        )
        self.status_label.pack(fill="x", padx=24, pady=(3, 5))

        self.progress_bar = ctk.CTkProgressBar(
            self, mode="indeterminate", height=10,
            progress_color=blue, fg_color="#1B3A50"
        )
        self.progress_bar.pack(fill="x", padx=24, pady=(0, 10))
        self.progress_bar.set(0)

        table_wrap = ctk.CTkFrame(self, fg_color=panel, corner_radius=12)
        table_wrap.pack(fill="both", expand=True, padx=22, pady=(0, 18))
        ctk.CTkLabel(
            table_wrap, text="SCAN PREVIEW",
            font=("Arial", 18, "bold"), text_color=white
        ).pack(anchor="w", padx=15, pady=(12, 7))

        table_area = tk.Frame(table_wrap, bg=panel)
        table_area.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        columns = ("name", "category", "size", "location")
        self.tree = ttk.Treeview(table_area, columns=columns, show="headings")
        headings = {
            "name": ("File Name", 220),
            "category": ("Category", 140),
            "size": ("Size", 100),
            "location": ("Current Location", 560)
        }
        for key, (label, width) in headings.items():
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, minwidth=90, anchor="w")
        yscroll = ttk.Scrollbar(table_area, orient="vertical", command=self.tree.yview)
        xscroll = ttk.Scrollbar(table_area, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        table_area.grid_rowconfigure(0, weight=1)
        table_area.grid_columnconfigure(0, weight=1)

        style = ttk.Style()
        try:
            style.theme_use("clam")
            style.configure(
                "Treeview", background="#0B2032", foreground=white,
                fieldbackground="#0B2032", rowheight=29, font=("Arial", 11)
            )
            style.configure(
                "Treeview.Heading", background="#16354B",
                foreground=white, font=("Arial", 11, "bold")
            )
        except tk.TclError:
            pass

    def _selected_drives(self):
        return [drive for drive, var in self.drive_vars.items() if var.get()]

    def start_scan(self):
        if self.scan_running:
            return

        # Refresh the drive list each time, so newly connected drives appear.
        detected_drives = get_local_drives()
        if detected_drives:
            current = set(self.drive_vars)
            for drive in detected_drives:
                if drive not in current:
                    var = tk.BooleanVar(value=True)
                    self.drive_vars[drive] = var
                    ctk.CTkCheckBox(
                        self.drive_row, text=drive, variable=var,
                        font=("Arial", 15, "bold"), text_color="#F3F7FB",
                        fg_color="#2696D6", hover_color="#1976B5"
                    ).pack(side="left", padx=10, pady=8)

        selected = self._selected_drives()
        if not selected:
            messagebox.showwarning(
                "Choose Drives", "No available drives were detected. "
                "Connect a drive or refresh the window and try again.", parent=self
            )
            return

        self.cancel_event.clear()
        self.scan_running = True
        self.scan_results = []
        self.scan_errors = []
        while not self.scan_queue.empty():
            try:
                self.scan_queue.get_nowait()
            except queue.Empty:
                break

        self.organize_button.configure(state="disabled")
        self.scan_button.configure(state="disabled")
        for item in self.tree.get_children():
            self.tree.delete(item)

        self.status_label.configure(
            text=f"Starting scan of {len(selected)} drive(s)... Please wait."
        )
        self.progress_bar.start()
        self.scan_poll_id = self.after(100, self._poll_scan_updates)
        threading.Thread(
            target=self._scan_worker, args=(selected,), daemon=True
        ).start()

    def cancel_scan(self):
        if self.scan_running:
            self.cancel_event.set()
            self.status_label.configure(
                text="Cancellation requested... finishing the current folder."
            )

    def _scan_worker(self, drives):
        """Scan drives off the UI thread; communicate only through a queue."""
        found = []
        errors = []
        visited = 0
        checked_entries = 0

        for drive in drives:
            if self.cancel_event.is_set():
                break

            drive_root = Path(drive)
            if not drive_root.is_dir():
                errors.append(f"Drive unavailable: {drive}")
                continue

            stack = [drive_root]
            while stack and not self.cancel_event.is_set():
                directory = stack.pop()
                visited += 1

                try:
                    if is_excluded_directory(directory, drive):
                        continue

                    # Never reject the drive root itself for system attributes.
                    if directory != drive_root and is_hidden_or_system(directory):
                        continue

                    with os.scandir(str(directory)) as entries:
                        for entry in entries:
                            if self.cancel_event.is_set():
                                break
                            checked_entries += 1
                            try:
                                if entry.is_symlink():
                                    continue

                                path = Path(entry.path)
                                stat_result = entry.stat(follow_symlinks=False)
                                attributes = getattr(stat_result, "st_file_attributes", 0)
                                reparse_point = bool(attributes & 0x400)

                                # Avoid junctions/mount-point links as well as symlinks.
                                if reparse_point:
                                    continue

                                if entry.is_dir(follow_symlinks=False):
                                    if (not is_hidden_or_system(path, stat_result)
                                            and not is_excluded_directory(path, drive)):
                                        stack.append(path)

                                elif entry.is_file(follow_symlinks=False):
                                    if is_hidden_or_system(path, stat_result):
                                        continue

                                    extension = path.suffix.lower()
                                    category = next(
                                        (name for name, extensions in FILE_CATEGORIES.items()
                                         if extension in extensions),
                                        "Other Files"
                                    )
                                    found.append({
                                        "path": path,
                                        "name": path.name,
                                        "category": category,
                                        "size": stat_result.st_size
                                    })

                            except (PermissionError, OSError) as exc:
                                if len(errors) < 5000:
                                    errors.append(f"{entry.path}: {exc}")

                except (PermissionError, OSError) as exc:
                    if len(errors) < 5000:
                        errors.append(f"{directory}: {exc}")

                if visited % 10 == 0:
                    self.scan_queue.put((
                        "progress",
                        f"Scanning {drive}  |  {len(found):,} files found  |  "
                        f"{visited:,} folders checked"
                    ))

        cancelled = self.cancel_event.is_set()
        self.scan_queue.put(("done", found, errors, cancelled))

    def _poll_scan_updates(self):
        """Apply worker updates on Tk's main thread."""
        if not self.winfo_exists():
            return

        finished = False
        try:
            while True:
                message = self.scan_queue.get_nowait()
                if message[0] == "progress":
                    self.status_label.configure(text=message[1])
                elif message[0] == "done":
                    _, found, errors, cancelled = message
                    self._scan_finished(found, errors, cancelled)
                    finished = True
                    break
        except queue.Empty:
            pass

        if not finished and self.scan_running:
            self.scan_poll_id = self.after(120, self._poll_scan_updates)

    def _scan_finished(self, found, errors, cancelled):
        self.scan_running = False
        self.progress_bar.stop()
        self.progress_bar.set(0)
        self.scan_results = found
        self.scan_errors = errors
        self.scan_button.configure(state="normal")
        for item in self.tree.get_children():
            self.tree.delete(item)
        for record in found[:MAX_DISPLAY_ROWS]:
            self.tree.insert(
                "", "end",
                values=(record["name"], record["category"],
                        self._format_size(record["size"]), str(record["path"]))
            )
        if found:
            self.organize_button.configure(state="normal")
        else:
            self.organize_button.configure(state="disabled")
        message = f"Scan {'cancelled' if cancelled else 'completed'}: {len(found):,} eligible files found."
        if len(found) > MAX_DISPLAY_ROWS:
            message += f" Showing first {MAX_DISPLAY_ROWS:,} in the preview table."
        message += f" Access errors: {len(errors):,}."
        self.status_label.configure(text=message)
        if errors:
            messagebox.showinfo(
                "Scan Completed With Skipped Locations",
                f"{message}\n\nSome protected or inaccessible locations were skipped. This is normal.",
                parent=self
            )

    @staticmethod
    def _format_size(size):
        value = float(size)
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if value < 1024:
                return f"{value:.2f} {unit}"
            value /= 1024
        return f"{value:.2f} PB"

    def _unique_destination(self, destination):
        if not destination.exists():
            return destination
        counter = 1
        while True:
            candidate = destination.with_name(
                f"{destination.stem}_{counter}{destination.suffix}"
            )
            if not candidate.exists():
                return candidate
            counter += 1

    def organize_preview(self):
        if not self.scan_results:
            messagebox.showinfo("No Preview", "Scan drives first.", parent=self)
            return
        eligible = []
        skipped = 0
        for record in self.scan_results:
            source = record["path"]
            try:
                if not source.exists() or not source.is_file() or source.is_symlink():
                    skipped += 1
                    continue
                drive = source.anchor
                if is_excluded_directory(source.parent, drive):
                    skipped += 1
                    continue
                if is_hidden_or_system(source):
                    skipped += 1
                    continue
                target_folder = source.parent / record["category"]
                if source.parent.name.casefold() == record["category"].casefold():
                    skipped += 1
                    continue
                eligible.append(record)
            except OSError:
                skipped += 1

        if not eligible:
            messagebox.showinfo("Nothing to Organize", "No eligible files remain to organize.", parent=self)
            return

        preview_lines = [
            f"{r['name']}  →  {r['category']}"
            for r in eligible[:12]
        ]
        extra = len(eligible) - len(preview_lines)
        preview_text = "\n".join(preview_lines)
        if extra > 0:
            preview_text += f"\n...and {extra:,} more files."
        confirm = messagebox.askyesno(
            "Confirm Computer Organization",
            f"Ready to organize {len(eligible):,} files across the selected drives.\n"
            f"Skipped during safety checks: {skipped:,}.\n\n"
            f"Preview of proposed changes:\n{preview_text}\n\n"
            "Files will be moved into category folders beside their current locations.\n"
            "No files will be deleted. Existing files will not be overwritten.\n"
            "Continue?",
            parent=self
        )
        if not confirm:
            return

        moved = 0
        errors = []
        self.organize_button.configure(state="disabled")
        for record in eligible:
            source = record["path"]
            try:
                if not source.exists() or source.is_symlink():
                    skipped += 1
                    continue
                destination_folder = source.parent / record["category"]
                destination = self._unique_destination(destination_folder / source.name)
                destination_folder.mkdir(parents=True, exist_ok=True)
                shutil.move(str(source), str(destination))
                self.undo_manager.record_move(source, destination)
                self.database.add_file_operation(
                    file_name=source.name,
                    original_path=source,
                    destination_path=destination,
                    category=record["category"],
                    operation="move",
                    status="completed"
                )
                moved += 1
            except Exception as exc:
                errors.append(f"{source}: {exc}")

        self.status_label.configure(
            text=f"Organization finished: {moved:,} moved, {skipped:,} skipped, {len(errors):,} errors."
        )
        self.master_app.refresh_dashboard()
        if hasattr(self.master_app, "status_message"):
            self.master_app.status_message("Computer organization completed")
        summary = f"Files moved: {moved:,}\nSkipped: {skipped:,}\nErrors: {len(errors):,}"
        if errors:
            summary += "\n\nFirst errors:\n" + "\n".join(errors[:8])
        messagebox.showinfo("Organization Complete", summary, parent=self)
        self.scan_results = []
        self.organize_button.configure(state="disabled")

    def _close(self):
        if self.scan_running:
            self.cancel_event.set()
        if self.scan_poll_id is not None:
            try:
                self.after_cancel(self.scan_poll_id)
            except tk.TclError:
                pass
        try:
            self.progress_bar.stop()
        except (AttributeError, tk.TclError):
            pass
        self.destroy()
