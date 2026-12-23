SMART FILE ORGANIZER - MY COMPUTER FEATURE
===========================================

WHAT WAS ADDED
--------------
- A new "My Computer" button in the left sidebar.
- Detection of mounted local fixed/removable drives.
- Multi-drive selection (all detected drives selected by default).
- Recursive scan of selected drives.
- Preview list showing file name, category, size, and current path.
- A separate confirmation before any file is moved.
- File moves are recorded in the existing SQLite history and Undo JSON history.

SAFETY
------
The scanner excludes Windows, Program Files, Program Files (x86), ProgramData,
AppData, Recycle Bin, System Volume Information, Recovery, WindowsApps,
and other system/recovery directories.
It skips hidden/system entries, symbolic links, inaccessible locations, and
does not delete files or overwrite existing files. Name conflicts receive a
numbered filename such as report_1.pdf.

HOW TO RUN
----------
1. Extract this ZIP.
2. Open the extracted "Smart File Organizer" folder in VS Code.
3. Activate your existing Python virtual environment if needed.
4. Run: python main.py
5. Click "My Computer" in the left sidebar.
6. Keep all drives selected (or choose specific drives), then click
   "Scan Selected Drives".
7. Review the scan results and click "Organize Previewed Files".
8. Read the confirmation carefully before approving the moves.

IMPORTANT
---------
Scanning all drives can take a long time and may report access errors for
protected or locked locations. Those locations are skipped.
The preview table displays up to 1,500 rows for responsiveness, while the
organizer processes all eligible files found in the scan.
The feature moves each eligible file into a category folder beside its
current location (for example, Downloads\Documents\report.pdf).
Undo Last Move uses the application's existing one-file-at-a-time Undo feature.

The updated ZIP intentionally excludes the old venv folder. Keep using your
existing virtual environment and installed dependencies.
