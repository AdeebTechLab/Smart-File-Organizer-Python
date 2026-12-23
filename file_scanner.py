
import os
from pathlib import Path
from datetime import datetime

from config import FILE_CATEGORIES


class FileScanner:
    """
    Scans computer folders and identifies files
    according to their extensions.
    """

    def __init__(self):
        self.categories = FILE_CATEGORIES

    # ==========================================
    # IDENTIFY FILE CATEGORY
    # ==========================================

    def identify_category(self, file_path):
        extension = Path(file_path).suffix.lower()

        for category, extensions in self.categories.items():
            if extension in extensions:
                return category

        return "Other Files"

    # ==========================================
    # SCAN SELECTED FOLDER
    # ==========================================

    def scan_folder(self, folder_path, include_subfolders=False):

        folder = Path(folder_path)

        result = {
            "folder": str(folder.resolve()),
            "files": [],
            "total_files": 0,
            "category_counts": {
                category: 0
                for category in self.categories
            },
            "errors": [],
            "success": False
        }

        # Check whether folder exists
        if not folder.exists():
            result["errors"].append(
                f"Folder does not exist: {folder}"
            )
            return result

        if not folder.is_dir():
            result["errors"].append(
                f"Selected path is not a folder: {folder}"
            )
            return result

        # ======================================
        # SCAN FILES
        # ======================================

        def process_directory(directory):

            try:
                with os.scandir(directory) as entries:

                    for entry in entries:

                        try:
                            # Avoid following symbolic links
                            if entry.is_symlink():
                                continue

                            if entry.is_file(
                                follow_symlinks=False
                            ):
                                file_path = Path(entry.path)

                                category = self.identify_category(
                                    file_path
                                )

                                file_info = entry.stat(
                                    follow_symlinks=False
                                )

                                file_data = {
                                    "name": entry.name,
                                    "path": str(file_path),
                                    "extension": file_path.suffix.lower(),
                                    "category": category,
                                    "size": file_info.st_size,
                                    "modified": datetime.fromtimestamp(
                                        file_info.st_mtime
                                    ).strftime("%Y-%m-%d %H:%M:%S")
                                }

                                result["files"].append(file_data)

                                result["category_counts"][category] += 1

                            elif (
                                entry.is_dir(
                                    follow_symlinks=False
                                )
                                and include_subfolders
                            ):
                                process_directory(entry.path)

                        except (PermissionError, OSError) as error:
                            result["errors"].append(
                                f"Cannot access {entry.path}: {error}"
                            )

            except (PermissionError, OSError) as error:
                result["errors"].append(
                    f"Cannot scan {directory}: {error}"
                )

        process_directory(folder)

        # ======================================
        # SCAN SUMMARY
        # ======================================

        result["total_files"] = len(result["files"])

        result["success"] = True

        return result

    # ==========================================
    # DISPLAY SCAN REPORT
    # ==========================================

    def print_report(self, result):

        print("\n" + "=" * 50)
        print("       SMART FILE ORGANIZER - SCAN REPORT")
        print("=" * 50)

        print(f"\nSelected Folder: {result['folder']}")

        print(f"\nTotal Files Found: {result['total_files']}")

        print("\nCATEGORY BREAKDOWN")
        print("-" * 35)

        for category, count in result["category_counts"].items():
            print(f"{category}: {count}")

        print("\nFILES DETECTED")
        print("-" * 35)

        for file in result["files"]:
            print(
                f"{file['name']}  ->  {file['category']}"
            )

        print("\nSCAN ERRORS")
        print("-" * 35)

        if result["errors"]:
            for error in result["errors"]:
                print(error)
        else:
            print("No errors found.")

        print("\n" + "=" * 50)


# ==========================================
# TESTING
# ==========================================

if __name__ == "__main__":

    scanner = FileScanner()

    selected_folder = input(
        "\nEnter folder path to scan: "
    ).strip().strip('"')

    scan_result = scanner.scan_folder(
        selected_folder,
        include_subfolders=False
    )

    scanner.print_report(scan_result)
