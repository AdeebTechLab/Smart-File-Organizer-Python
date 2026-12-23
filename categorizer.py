
from pathlib import Path
from collections import defaultdict

from config import FILE_CATEGORIES


class FileCategorizer:
    """
    Categorizes scanned files using their extensions.
    Creates organized category groups and statistics.
    """

    def __init__(self):
        self.categories = FILE_CATEGORIES

    # ==========================================
    # IDENTIFY FILE CATEGORY
    # ==========================================

    def get_category(self, file_path):

        extension = Path(file_path).suffix.lower()

        for category, extensions in self.categories.items():

            if extension in extensions:
                return category

        return "Other Files"

    # ==========================================
    # CATEGORIZE SCANNED FILES
    # ==========================================

    def categorize_files(self, scanned_files):

        categorized = defaultdict(list)

        for file_info in scanned_files:

            file_path = file_info.get("path", "")

            if not file_path:
                continue

            category = self.get_category(file_path)

            # Keep original file information
            updated_info = file_info.copy()

            updated_info["category"] = category

            categorized[category].append(updated_info)

        # Include empty categories too
        result = {
            category: categorized.get(category, [])
            for category in self.categories
        }

        return result

    # ==========================================
    # GENERATE CATEGORY STATISTICS
    # ==========================================

    def get_statistics(self, categorized_files):

        statistics = {}

        total_files = 0
        total_size = 0

        for category, files in categorized_files.items():

            file_count = len(files)

            category_size = sum(
                file.get("size", 0)
                for file in files
            )

            statistics[category] = {
                "count": file_count,
                "size": category_size
            }

            total_files += file_count
            total_size += category_size

        return {
            "total_files": total_files,
            "total_size": total_size,
            "categories": statistics
        }

    # ==========================================
    # FORMAT FILE SIZE
    # ==========================================

    @staticmethod
    def format_size(size):

        size = float(size)

        units = ["B", "KB", "MB", "GB", "TB"]

        for unit in units:

            if size < 1024 or unit == "TB":
                return f"{size:.2f} {unit}"

            size /= 1024

    # ==========================================
    # PRINT CATEGORY REPORT
    # ==========================================

    def print_report(self, categorized_files):

        statistics = self.get_statistics(
            categorized_files
        )

        print("\n" + "=" * 55)
        print("          FILE CATEGORIZATION REPORT")
        print("=" * 55)

        print(
            f"\nTotal Files: {statistics['total_files']}"
        )

        print(
            "Total Size: "
            + self.format_size(statistics["total_size"])
        )

        print("\nCATEGORY DETAILS")
        print("-" * 55)

        for category, details in statistics["categories"].items():

            print(
                f"{category:<18} "
                f"{details['count']:>5} files   "
                f"{self.format_size(details['size'])}"
            )

        print("\nCATEGORIZED FILES")
        print("-" * 55)

        for category, files in categorized_files.items():

            if files:

                print(f"\n[{category}]")

                for file in files:

                    print(
                        f"  {file['name']} "
                        f"({self.format_size(file.get('size', 0))})"
                    )

        print("\n" + "=" * 55)


# ==========================================
# TESTING
# ==========================================

if __name__ == "__main__":

    from core.file_scanner import FileScanner

    scanner = FileScanner()
    categorizer = FileCategorizer()

    folder_path = input(
        "\nEnter folder path to categorize: "
    ).strip().strip('"')

    scan_result = scanner.scan_folder(
        folder_path,
        include_subfolders=False
    )

    if scan_result["success"]:

        categorized_files = categorizer.categorize_files(
            scan_result["files"]
        )

        categorizer.print_report(categorized_files)

        print(
            f"\nScanner errors: {len(scan_result['errors'])}"
        )

    else:

        print("\nFolder scanning failed.")

        for error in scan_result["errors"]:
            print(error)
