
import hashlib
from pathlib import Path
from collections import defaultdict

from database.history import HistoryDatabase


class DuplicateHandler:
    """Detects duplicate files and saves scan results to SQLite."""

    def __init__(self, database=None):
        self.duplicate_groups = []
        self.errors = []
        self.database = database or HistoryDatabase()

    def calculate_hash(self, file_path, chunk_size=1024 * 1024):
        """Calculate a file's SHA-256 hash efficiently."""

        sha256 = hashlib.sha256()

        try:
            with open(file_path, "rb") as file:
                while True:
                    chunk = file.read(chunk_size)

                    if not chunk:
                        break

                    sha256.update(chunk)

            return sha256.hexdigest()

        except OSError as error:
            self.errors.append(f"{file_path}: {error}")
            return None

    def find_duplicates(self, folder_path, include_subfolders=True):
        """Find duplicate files and save results to SQLite."""

        self.duplicate_groups = []
        self.errors = []

        folder = Path(folder_path).expanduser().resolve()

        if not folder.exists() or not folder.is_dir():
            self.errors.append(f"Folder does not exist: {folder}")
            return self.duplicate_groups

        try:
            if include_subfolders:
                files = [
                    path for path in folder.rglob("*")
                    if path.is_file() and not path.is_symlink()
                ]
            else:
                files = [
                    path for path in folder.iterdir()
                    if path.is_file() and not path.is_symlink()
                ]

        except OSError as error:
            self.errors.append(str(error))
            return self.duplicate_groups

        # Group files by size before calculating hashes.
        size_groups = defaultdict(list)

        for file_path in files:
            try:
                size_groups[file_path.stat().st_size].append(file_path)

            except OSError as error:
                self.errors.append(f"{file_path}: {error}")

        # Compare hashes only for files with matching sizes.
        for size, same_size_files in size_groups.items():

            if len(same_size_files) < 2:
                continue

            hash_groups = defaultdict(list)

            for file_path in same_size_files:
                file_hash = self.calculate_hash(file_path)

                if file_hash:
                    hash_groups[file_hash].append(file_path)

            for file_hash, matching_files in hash_groups.items():

                if len(matching_files) > 1:

                    group = {
                        "hash": file_hash,
                        "size": size,
                        "files": [
                            str(path) for path in matching_files
                        ],
                        "duplicate_count": len(matching_files) - 1,
                        "wasted_space": size * (
                            len(matching_files) - 1
                        )
                    }

                    self.duplicate_groups.append(group)

                    # Save each duplicate group to SQLite.
                    try:
                        self.database.add_duplicate_scan(
                            file_hash=file_hash,
                            file_paths=group["files"],
                            duplicate_count=group["duplicate_count"],
                            wasted_space=group["wasted_space"]
                        )

                    except Exception as error:
                        self.errors.append(
                            f"Database save failed: {error}"
                        )

        return self.duplicate_groups

    def format_size(self, size):
        """Convert bytes into a readable size."""

        units = ["B", "KB", "MB", "GB", "TB"]
        size = float(size)

        for unit in units:

            if size < 1024:
                return f"{size:.2f} {unit}"

            size /= 1024

        return f"{size:.2f} PB"

    def print_report(self):
        """Display duplicate detection results."""

        print("\n" + "=" * 55)
        print("             DUPLICATE FILE REPORT")
        print("=" * 55)

        if not self.duplicate_groups:
            print("No duplicate files found.")

        total_duplicates = 0
        total_wasted_space = 0

        for index, group in enumerate(
            self.duplicate_groups, start=1
        ):

            print(f"\nDuplicate Group {index}")
            print("-" * 40)

            print(
                f"File size: {self.format_size(group['size'])}"
            )

            print(f"Files found: {len(group['files'])}")

            for file_path in group["files"]:
                print(f"  {file_path}")

            total_duplicates += group["duplicate_count"]
            total_wasted_space += group["wasted_space"]

        print("\n" + "-" * 55)

        print(f"Duplicate groups: {len(self.duplicate_groups)}")
        print(f"Extra duplicate files: {total_duplicates}")

        print(
            f"Potential wasted space: "
            f"{self.format_size(total_wasted_space)}"
        )

        if self.errors:
            print(f"\nErrors: {len(self.errors)}")

            for error in self.errors:
                print(f"  {error}")

        print("=" * 55)


if __name__ == "__main__":

    handler = DuplicateHandler()

    folder_path = input(
        "Enter the folder path to check for duplicates: "
    ).strip().strip('"')

    handler.find_duplicates(folder_path)
    handler.print_report()

    # Show saved duplicate scan history.
    print("\nDATABASE HISTORY")
    print("-" * 40)

    history = handler.database.get_duplicate_history(limit=5)

    print(f"Saved duplicate records: {len(history)}")

    for record in history:
        print(
            f"Duplicates: {record['duplicate_count']} | "
            f"Wasted space: "
            f"{handler.format_size(record['wasted_space'])}"
        )
