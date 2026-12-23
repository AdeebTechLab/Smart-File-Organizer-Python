
import shutil
from pathlib import Path

from config import FILE_CATEGORIES, ORGANIZATION_SETTINGS
from database.history import HistoryDatabase
from core.undo_manager import UndoManager


class FileOrganizer:
    """Organizes files and integrates database history and undo."""

    def __init__(self, dry_run=None):
        self.dry_run = (
            ORGANIZATION_SETTINGS.get("dry_run", True)
            if dry_run is None else dry_run
        )

        self.database = HistoryDatabase()
        self.undo_manager = UndoManager()

        self.results = self.reset_results()

    def reset_results(self):
        return {
            "moved": [],
            "skipped": [],
            "errors": [],
            "total": 0
        }

    def get_category(self, file_path):
        extension = Path(file_path).suffix.lower()

        for category, extensions in FILE_CATEGORIES.items():
            if extension in extensions:
                return category

        return "Other Files"

    def get_unique_path(self, destination):
        """Generate a unique destination without overwriting."""

        if not destination.exists():
            return destination

        if not ORGANIZATION_SETTINGS.get("handle_duplicates", True):
            return None

        counter = 1

        while True:
            new_path = (
                destination.parent /
                f"{destination.stem}_{counter}{destination.suffix}"
            )

            if not new_path.exists():
                return new_path

            counter += 1

    def organize_folder(self, folder_path, include_subfolders=False):
        folder = Path(folder_path).expanduser().resolve()

        self.results = self.reset_results()

        if not folder.exists() or not folder.is_dir():
            self.results["errors"].append(
                f"Folder does not exist: {folder}"
            )
            return self.results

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

            self.results["total"] = len(files)

            for source in files:

                try:
                    category = self.get_category(source)
                    destination_folder = folder / category

                    if source.parent == destination_folder:
                        self.results["skipped"].append({
                            "file": source.name,
                            "reason": "Already organized"
                        })
                        continue

                    destination = destination_folder / source.name

                    unique_destination = self.get_unique_path(
                        destination
                    )

                    if unique_destination is None:
                        self.results["skipped"].append({
                            "file": source.name,
                            "reason": "Duplicate file exists"
                        })
                        continue

                    if self.dry_run:
                        self.results["moved"].append({
                            "file": source.name,
                            "category": category,
                            "original_path": str(source),
                            "destination": str(unique_destination),
                            "dry_run": True
                        })
                        continue

                    destination_folder.mkdir(
                        parents=True,
                        exist_ok=True
                    )

                    shutil.move(
                        str(source),
                        str(unique_destination)
                    )

                    item = {
                        "file": source.name,
                        "category": category,
                        "original_path": str(source),
                        "destination": str(unique_destination),
                        "dry_run": False
                    }

                    self.results["moved"].append(item)

                    # Save the successful movement in undo history.
                    try:
                        self.undo_manager.record_move(
                            source,
                            unique_destination
                        )
                    except Exception as error:
                        self.results["errors"].append(
                            f"Undo history warning for {source.name}: {error}"
                        )

                    # Save the successful movement in SQLite.
                    try:
                        self.database.add_file_operation(
                            file_name=source.name,
                            original_path=source,
                            destination_path=unique_destination,
                            category=category,
                            operation="move",
                            status="completed"
                        )
                    except Exception as error:
                        self.results["errors"].append(
                            f"Database warning for {source.name}: {error}"
                        )

                except Exception as error:
                    self.results["errors"].append(
                        f"{source.name}: {error}"
                    )

        except Exception as error:
            self.results["errors"].append(str(error))

        return self.results

    def print_report(self):
        print("\n" + "=" * 50)
        print("       SMART FILE ORGANIZER REPORT")
        print("=" * 50)

        print(f"Total files scanned: {self.results['total']}")
        print(f"Files processed: {len(self.results['moved'])}")
        print(f"Files skipped: {len(self.results['skipped'])}")
        print(f"Errors: {len(self.results['errors'])}")

        if self.dry_run:
            print("\nDRY RUN: No files were actually moved.")

        if self.results["moved"]:
            print("\nOrganized files:")

            for item in self.results["moved"]:
                print(
                    f"  {item['file']} -> {item['category']}"
                )

        if self.results["skipped"]:
            print("\nSkipped files:")

            for item in self.results["skipped"]:
                print(
                    f"  {item['file']}: {item['reason']}"
                )

        if self.results["errors"]:
            print("\nErrors and warnings:")

            for error in self.results["errors"]:
                print(f"  {error}")

        print("=" * 50)


if __name__ == "__main__":

    organizer = FileOrganizer()

    folder_path = input(
        "Enter the folder path you want to organize: "
    ).strip().strip('"')

    organizer.organize_folder(folder_path)
    organizer.print_report()
